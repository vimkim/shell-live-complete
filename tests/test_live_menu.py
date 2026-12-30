"""PTY tests for live-filtering completion menus in Zsh and Bash (ble.sh + readline)."""

from __future__ import annotations

import fcntl
import os
from pathlib import Path
import pty
import re
import select
import shutil
import struct
import subprocess
import tempfile
import termios
import time
import unittest


REPO = Path(__file__).resolve().parents[1]
PREINIT_BASH = REPO / "bash/preinit.bash"
INIT_BASH = REPO / "bash/init.bash"
INIT_ZSH = REPO / "zsh/init.zsh"

_ANSI_RE = re.compile(r"\x1b\[[0-9;?>]*[a-zA-Z]|\x1b\][^\x07]*\x07|\x1b\([A-Z0-9]")


def _find_blesh() -> Path | None:
    for candidate in (
        os.environ.get("SHELL_LIVE_COMPLETE_BLESH", ""),
        str(Path.home() / ".local/share/blesh/ble.sh"),
        "/usr/share/blesh/ble.sh",
        "/usr/local/share/blesh/ble.sh",
    ):
        if candidate and Path(candidate).is_file():
            return Path(candidate)
    return None


BLESH_PATH = _find_blesh()
BLESH_CACHE = Path.home() / ".cache/blesh"


def read_until(master: int, marker: bytes, timeout: float = 10.0) -> bytes:
    """Read from PTY master until `marker` appears, answering DSR and DA2 probes."""
    output = b""
    dsr_answered = 0
    da2_answered = 0
    deadline = time.monotonic() + timeout
    while marker not in output and time.monotonic() < deadline:
        remaining = max(0.05, deadline - time.monotonic())
        if select.select([master], [], [], min(0.05, remaining))[0]:
            try:
                chunk = os.read(master, 65536)
            except OSError:
                break
            if not chunk:
                break
            output += chunk
            dsr_count = output.count(b"\x1b[6n")
            while dsr_answered < dsr_count:
                os.write(master, b"\x1b[5;1R")
                dsr_answered += 1
            da2_count = output.count(b"\x1b[>c")
            while da2_answered < da2_count:
                os.write(master, b"\x1b[>0;10;1c")
                da2_answered += 1
    return output


def _drain(master: int, duration: float = 0.25) -> bytes:
    out = b""
    dsr_answered = 0
    da2_answered = 0
    deadline = time.monotonic() + duration
    while time.monotonic() < deadline:
        if select.select([master], [], [], 0.05)[0]:
            try:
                chunk = os.read(master, 65536)
            except OSError:
                break
            if not chunk:
                break
            out += chunk
            dsr_count = out.count(b"\x1b[6n")
            while dsr_answered < dsr_count:
                os.write(master, b"\x1b[5;1R")
                dsr_answered += 1
            da2_count = out.count(b"\x1b[>c")
            while da2_answered < da2_count:
                os.write(master, b"\x1b[>0;10;1c")
                da2_answered += 1
    return out


def _spawn_pty(
    argv: list[str],
    env: dict[str, str],
    cwd: Path,
    cleanup_target: unittest.TestCase,
) -> int:
    master, slave = pty.openpty()
    cleanup_target.addCleanup(os.close, master)
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 100, 0, 0))

    def setup_ctty() -> None:
        os.setsid()
        fcntl.ioctl(slave, termios.TIOCSCTTY, 0)

    proc = subprocess.Popen(
        argv,
        stdin=slave,
        stdout=slave,
        stderr=slave,
        cwd=cwd,
        env=env,
        preexec_fn=setup_ctty,
    )
    os.close(slave)
    cleanup_target.addCleanup(proc.wait, timeout=5)
    cleanup_target.addCleanup(proc.kill)
    return master


@unittest.skipUnless(
    shutil.which("zsh") and shutil.which("carapace"),
    "requires zsh and carapace",
)
class ZshInitPtyTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.home = self.root / "home"
        self.home.mkdir()
        (self.home / ".zshrc").write_text(
            f'bindkey -e\n'
            f'PROMPT="ZREADY> "\n'
            f'autoload -Uz compinit\n'
            f'compinit -u -C -d "$ZDOTDIR/.zcompdump"\n'
            f'source "{INIT_ZSH}"\n'
        )

    def test_zsh_live_filter_group_order_and_tab_navigation(self) -> None:
        env = {
            **os.environ,
            "HOME": str(self.home),
            "ZDOTDIR": str(self.home),
            "TERM": "xterm-256color",
        }
        master = _spawn_pty([shutil.which("zsh") or "zsh", "--no-globalrcs", "-i"], env, REPO, self)
        startup = read_until(master, b"ZREADY> ", timeout=8.0)
        self.assertIn(b"ZREADY> ", startup, startup.decode(errors="replace"))

        def capture_zsh_line() -> str:
            os.write(master, b"\x01printf '%s=[%s]_%s\\n' 'ZLINE' '\x05' 'ZDONE'\r")
            line_out = _ANSI_RE.sub("", read_until(master, b"_ZDONE\r\n", timeout=6.0).decode(errors="replace"))
            m = re.search(r"ZLINE=\[([^\r\n]*)\]_ZDONE", line_out)
            self.assertIsNotNone(m, line_out)
            assert m is not None
            read_until(master, b"ZREADY> ", timeout=5.0)
            return m.group(1)

        # 1) `git b<Tab>` opens interactive menu with Carapace descriptions; typing `ra` narrows to `branch`.
        os.write(master, b"git b\t")
        menu_raw = read_until(master, b"interactive:", timeout=8.0) + _drain(master, 0.3)
        menu_out = _ANSI_RE.sub("", menu_raw.decode(errors="replace"))
        self.assertIn("interactive:", menu_out, menu_out)
        self.assertIn("List, create, or delete branches", menu_out, menu_out)

        os.write(master, b"ra")
        filtered = _ANSI_RE.sub("", read_until(master, b"git bra", timeout=6.0).decode(errors="replace"))
        after_filter = filtered.split("git br", 1)[1]
        self.assertIn("branch", after_filter, filtered)
        self.assertNotIn("blame", after_filter, filtered)

        os.write(master, b"\r")
        _drain(master, 0.3)
        self.assertEqual(capture_zsh_line(), "git branch ")

        # 2) `git checko<Tab>` prioritizes `main commands` (`checkout`) ahead of `checkout-index`.
        os.write(master, b"git checko\t")
        checko_raw = read_until(master, b"interactive:", timeout=8.0) + _drain(master, 0.3)
        checko_out = _ANSI_RE.sub("", checko_raw.decode(errors="replace"))
        self.assertLess(
            checko_out.index("Completing main commands"),
            checko_out.index("Completing low-level manipulator commands"),
            checko_out,
        )
        os.write(master, b"\r")
        _drain(master, 0.3)
        self.assertEqual(capture_zsh_line(), "git checkout ")

        # 3) Tab moves down to `checkout-index`, Shift-Tab moves back up to `checkout`.
        os.write(master, b"git checko\t")
        read_until(master, b"interactive:", timeout=8.0)
        _drain(master, 0.25)
        os.write(master, b"\t")
        _drain(master, 0.25)
        os.write(master, b"\r")
        _drain(master, 0.3)
        self.assertEqual(capture_zsh_line(), "git checkout-index ")

        os.write(master, b"git checko\t")
        read_until(master, b"interactive:", timeout=8.0)
        _drain(master, 0.25)
        os.write(master, b"\t")
        _drain(master, 0.25)
        os.write(master, b"\x1b[Z")
        _drain(master, 0.25)
        os.write(master, b"\r")
        _drain(master, 0.3)
        self.assertEqual(capture_zsh_line(), "git checkout ")

    def test_zsh_init_skips_complist_when_fzf_tab_complete_defined(self) -> None:
        (self.home / ".zshrc").write_text(
            f'bindkey -e\n'
            f'PROMPT="ZREADY> "\n'
            f'autoload -Uz compinit\n'
            f'compinit -u -C -d "$ZDOTDIR/.zcompdump"\n'
            f'fzf-tab-complete() {{ :; }}\n'
            f'source "{INIT_ZSH}"\n'
        )
        env = {
            **os.environ,
            "HOME": str(self.home),
            "ZDOTDIR": str(self.home),
            "TERM": "xterm-256color",
        }
        master = _spawn_pty([shutil.which("zsh") or "zsh", "--no-globalrcs", "-i"], env, REPO, self)
        read_until(master, b"ZREADY> ", timeout=8.0)
        os.write(
            master,
            b'print -r -- "MENU_OPT=$([[ -o menu_complete ]] && echo on || echo off)"; '
            b'zstyle -L ":completion:*" menu; '
            b'printf "FT_SKIP_%s\\n" "OK"\r',
        )
        out = _ANSI_RE.sub("", read_until(master, b"FT_SKIP_OK", timeout=6.0).decode(errors="replace"))
        self.assertIn("FT_SKIP_OK", out, out)
        self.assertIn("MENU_OPT=off", out, out)
        self.assertNotIn("menu select interactive", out, out)


@unittest.skipUnless(
    shutil.which("bash") and shutil.which("carapace"),
    "requires bash and carapace",
)
class BashInitPtyTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.home = self.root / "home"
        self.home.mkdir()
        (self.home / ".cache").mkdir()
        if BLESH_CACHE.is_dir():
            shutil.copytree(BLESH_CACHE, self.home / ".cache/blesh")

        self.work = self.root / "repo"
        self.work.mkdir()
        subprocess.run(["git", "init", "-b", "main"], cwd=self.work, check=True, stdout=subprocess.DEVNULL)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=self.work, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=self.work, check=True)
        (self.work / "README.md").write_text("hi\n")
        subprocess.run(["git", "add", "README.md"], cwd=self.work, check=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=self.work, check=True, stdout=subprocess.DEVNULL)
        (self.work / "build_debug").mkdir()
        (self.work / "build_release").mkdir()
        (self.work / "build_notes.txt").write_text("notes\n")
        (self.work / "sub dir").mkdir()
        (self.work / "sub dir" / "nested_file.txt").write_text("nested\n")

    def _spawn_bash_with_rc(self, prompt: str, body: str, timeout: float = 10.0) -> int:
        bashrc = self.home / ".bashrc"
        bashrc.write_text(f'PS1="{prompt}"\n{body}')
        env = {
            **os.environ,
            "HOME": str(self.home),
            "TERM": "xterm-256color",
        }
        master = _spawn_pty(
            [shutil.which("bash") or "bash", "--noprofile", "--rcfile", str(bashrc), "-i"],
            env,
            self.work,
            self,
        )
        read_until(master, prompt.encode(), timeout=timeout)
        _drain(master, 0.25)
        return master

    @unittest.skipUnless(BLESH_PATH is not None, "requires ble.sh")
    def test_bash_blesh_live_menu_filter_and_alias_expansion(self) -> None:
        assert BLESH_PATH is not None
        master = self._spawn_bash_with_rc(
            "BREADY> ",
            (
                f'export SHELL_LIVE_COMPLETE_BLESH="{BLESH_PATH}"\n'
                f'source "{PREINIT_BASH}"\n'
                f'alias gco="git checkout"\n'
                f'source "{INIT_BASH}"\n'
            ),
        )

        os.write(master, b'bleopt highlight_syntax complete_menu_filter; complete -p git; printf "BC_%s\\n" "OK"\r')
        probe = _ANSI_RE.sub("", read_until(master, b"BC_OK", timeout=8.0).decode(errors="replace"))
        self.assertIn("bleopt highlight_syntax=", probe, probe)
        self.assertIn("bleopt complete_menu_filter=1", probe, probe)
        self.assertIn("_carapace_completer_ble", probe, probe)
        _drain(master, 0.25)

        os.write(master, b"git b")
        _drain(master, 0.2)
        os.write(master, b"\t")
        menu_out = _ANSI_RE.sub("", read_until(master, b"List, create, or delete branches", timeout=8.0).decode(errors="replace"))
        self.assertIn("List, create, or delete branches", menu_out, menu_out)

        os.write(master, b"ra")
        filtered = _ANSI_RE.sub("", read_until(master, b"bra", timeout=6.0).decode(errors="replace"))
        self.assertIn("branch", filtered, filtered)

        os.write(master, b"\t")
        completed = _ANSI_RE.sub("", read_until(master, b"branch ", timeout=6.0).decode(errors="replace"))
        self.assertIn("branch ", completed, completed)
        os.write(master, b"\x03")
        _drain(master, 0.3)

        os.write(master, b"gco ")
        _drain(master, 0.2)
        os.write(master, b"\t")
        alias_out = _ANSI_RE.sub("", read_until(master, b"init", timeout=8.0).decode(errors="replace"))
        self.assertIn("main", alias_out, alias_out)

    @unittest.skipUnless(BLESH_PATH is not None, "requires ble.sh")
    def test_bash_blesh_path_qualified_command_and_file_fallback(self) -> None:
        assert BLESH_PATH is not None
        master = self._spawn_bash_with_rc(
            "BREADY> ",
            (
                f'export SHELL_LIVE_COMPLETE_BLESH="{BLESH_PATH}"\n'
                f'source "{PREINIT_BASH}"\n'
                f'source "{INIT_BASH}"\n'
            ),
        )

        for cmd, expected in (
            (b"/bin/rm -rf build_", ("build_debug/", "build_notes.txt", "build_release/")),
            (b"echo hi && /bin/rm -rf build_", ("build_debug/", "build_notes.txt", "build_release/")),
            (b"bash foo.sh build_", ("build_debug", "build_notes.txt", "build_release")),
            (b"rm -rf -- build_", ("build_debug", "build_notes.txt", "build_release")),
        ):
            with self.subTest(cmd=cmd.decode()):
                os.write(master, cmd)
                _drain(master, 0.2)
                os.write(master, b"\t")
                raw = read_until(master, b"build_release", timeout=8.0) + _drain(master, 0.25)
                out = _ANSI_RE.sub("", raw.decode(errors="replace"))
                for token in expected:
                    self.assertIn(token, out, out)
                os.write(master, b"\x03")
                _drain(master, 0.25)

    def test_bash_readline_mode_lists_carapace_on_first_tab(self) -> None:
        master = self._spawn_bash_with_rc(
            "RREADY> ",
            (
                f'export SHELL_LIVE_COMPLETE_MODE=readline\n'
                f'source "{PREINIT_BASH}"\n'
                f'source "{INIT_BASH}"\n'
            ),
            timeout=8.0,
        )

        os.write(master, b"git che")
        read_until(master, b"git che", timeout=5.0)
        os.write(master, b"\t")
        first_tab = _ANSI_RE.sub("", read_until(master, b"git che", timeout=8.0).decode(errors="replace"))
        self.assertIn("checkout", first_tab, first_tab)
        self.assertIn("check-attr", first_tab, first_tab)

    def test_bash_readline_path_qualified_command_and_file_fallback(self) -> None:
        master = self._spawn_bash_with_rc(
            "RREADY> ",
            (
                f'export SHELL_LIVE_COMPLETE_MODE=readline\n'
                f'source "{PREINIT_BASH}"\n'
                f'source "{INIT_BASH}"\n'
            ),
            timeout=8.0,
        )

        for cmd in (b"/bin/rm -rf build_", b"bash foo.sh build_"):
            with self.subTest(cmd=cmd.decode()):
                os.write(master, cmd)
                read_until(master, cmd, timeout=5.0)
                os.write(master, b"\t")
                raw = read_until(master, b"build_release/", timeout=8.0) + _drain(master, 0.2)
                out = _ANSI_RE.sub("", raw.decode(errors="replace"))
                for token in ("build_debug/", "build_notes.txt", "build_release/"):
                    self.assertIn(token, out, out)
                os.write(master, b"\x03")
                _drain(master, 0.2)

        os.write(master, b"bash foo.sh sub")
        read_until(master, b"bash foo.sh sub", timeout=5.0)
        os.write(master, b"\t")
        escaped_out = _ANSI_RE.sub("", read_until(master, b"\\ dir/", timeout=8.0).decode(errors="replace"))
        self.assertIn("\\ dir/", escaped_out, escaped_out)


if __name__ == "__main__":
    unittest.main()
