"""Unit and PTY tests for carapace-fzf-complete and Bash fzf mode (MIT)."""

from __future__ import annotations

import fcntl
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
import os
from pathlib import Path
import pty
import re
import select
import shutil
import struct
import subprocess
import sys
import tempfile
import termios
import time
import unittest


REPO = Path(__file__).resolve().parents[1]
HELPER = REPO / "bin/carapace-fzf-complete"
PREINIT_BASH = REPO / "bash/preinit.bash"
INIT_BASH = REPO / "bash/init.bash"

_ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]|\x1b\][^\x07]*\x07")


def _load_helper():
    loader = SourceFileLoader("carapace_fzf_complete", str(HELPER))
    spec = spec_from_loader(loader.name, loader)
    assert spec is not None
    module = module_from_spec(spec)
    sys.modules[spec.name] = module
    loader.exec_module(module)
    return module


cfc = _load_helper()


def read_until(
    master: int,
    marker: bytes,
    timeout: float = 8.0,
    answer_dsr: bool = True,
) -> bytes:
    """Read from PTY master until `marker` appears, answering cursor-pos DSR probes."""
    output = b""
    dsr_answered = 0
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
            if answer_dsr:
                count = output.count(b"\x1b[6n")
                while dsr_answered < count:
                    os.write(master, b"\x1b[5;1R")
                    dsr_answered += 1
    return output


class CarapaceFzfCompleteUnitTests(unittest.TestCase):
    def test_extract_active_segment_and_tokenize(self) -> None:
        seg, offset = cfc.extract_active_segment("echo hi | git b")
        self.assertEqual(seg, " git b")
        self.assertEqual(offset, 9)
        tokens = cfc.tokenize_segment(seg, base_offset=offset)
        self.assertEqual([t.text for t in tokens], ["git", "b"])
        self.assertEqual((tokens[1].start, tokens[1].end), (14, 15))

        seg2, offset2 = cfc.extract_active_segment('echo "a|b" && FOO=1 git ')
        tokens2 = cfc.strip_leading_env_assignments(
            cfc.tokenize_segment(seg2, base_offset=offset2)
        )
        self.assertEqual([t.text for t in tokens2], ["git", ""])
        self.assertEqual((tokens2[1].start, tokens2[1].end), (24, 24))

        seg3, offset3 = cfc.extract_active_segment('git commit -m "wip')
        tokens3 = cfc.tokenize_segment(seg3, base_offset=offset3)
        self.assertEqual([t.text for t in tokens3], ["git", "commit", "-m", "wip"])

    def test_expand_command_aliases_and_cycle_guard(self) -> None:
        aliases = {"gco": "git checkout", "a": "b", "b": "a"}
        self.assertEqual(cfc.expand_command_aliases(["gco", "ma"], aliases), ["git", "checkout", "ma"])
        self.assertEqual(cfc.expand_command_aliases(["a", "arg"], aliases), ["a", "arg"])

    def test_escape_bash_word(self) -> None:
        self.assertEqual(cfc.escape_bash_word("checkout"), "checkout")
        self.assertEqual(cfc.escape_bash_word("hello world.txt"), r"hello\ world.txt")
        self.assertEqual(cfc.escape_bash_word("sub dir/"), r"sub\ dir/")
        self.assertEqual(cfc.escape_bash_word("~/my dir/"), r"~/my\ dir/")
        self.assertEqual(cfc.escape_bash_word("stash@{0}"), r"stash@\{0\}")
        self.assertEqual(cfc.escape_bash_word("--pretty=format:"), "--pretty=format:")

    def test_style_and_format_fzf_lines_collapses_multiline_descriptions(self) -> None:
        values = [
            {
                "value": "--pretty=email",
                "display": "email",
                "description": "line1\nline2\tline3",
                "style": "blue bold",
            },
            {
                "value": "--pretty=full",
                "display": "full",
                "description": "",
                "style": "",
            },
        ]
        lines = cfc.format_fzf_lines(values)
        self.assertEqual(len(lines), 2)
        self.assertIn("\x1b[34;1memail\x1b[0m", lines[0])
        self.assertIn("line1 line2 line3", lines[0])
        self.assertNotIn("\n", lines[0])

    def test_apply_replacement_nospace_and_midline(self) -> None:
        line = "ls sub  --all"
        cur = cfc.Token(start=3, end=6, text="sub", raw="sub")
        point, new_line = cfc.apply_replacement(line, cur, "sub dir/", "/")
        self.assertEqual(new_line, r"ls sub\ dir/  --all")
        self.assertEqual(point, 12)

        cur2 = cfc.Token(start=4, end=6, text="co", raw="co")
        point2, new_line2 = cfc.apply_replacement("git co --all", cur2, "commit", "")
        self.assertEqual(new_line2, "git commit --all")
        self.assertEqual(point2, 10)

        cur3 = cfc.Token(start=4, end=6, text="co", raw="co")
        point3, new_line3 = cfc.apply_replacement("git co", cur3, "commit", "*")
        self.assertEqual(new_line3, "git commit")
        self.assertEqual(point3, 10)

    def test_complete_line_fallback_and_messages_behavior(self) -> None:
        ctx = cfc.ParsedContext(carapace_cmds={"git", "just", "rm"}, aliases={"gco": "git checkout"})
        self.assertEqual(cfc.complete_line("gi", 2, ctx)[0], cfc.FALLBACK_EXIT_CODE)
        self.assertEqual(cfc.complete_line("git $HO", 7, ctx)[0], cfc.FALLBACK_EXIT_CODE)
        self.assertEqual(cfc.complete_line("wt ", 3, ctx)[0], cfc.FALLBACK_EXIT_CODE)

        queried: list[tuple[str, list[str]]] = []

        def fake_rm_query(cmd: str, argv: list[str]) -> dict:
            queried.append((cmd, argv))
            return {"values": [{"value": "build_debug/"}], "messages": [], "nospace": "/"}

        rm_code, rm_rep = cfc.complete_line(
            "/bin/rm -rf build_",
            18,
            ctx,
            querier=fake_rm_query,
        )
        self.assertEqual(rm_code, 0)
        self.assertEqual(rm_rep, (24, "/bin/rm -rf build_debug/"))
        self.assertEqual(queried, [("rm", ["rm", "-rf", "build_"])])

        code, rep = cfc.complete_line(
            "git zzz",
            7,
            ctx,
            querier=lambda _c, _a: {"values": [], "messages": []},
        )
        self.assertEqual((code, rep), (cfc.FALLBACK_EXIT_CODE, None))
        code2, rep2 = cfc.complete_line(
            "just ",
            5,
            ctx,
            querier=lambda _c, _a: {"values": [], "messages": ["error: no justfile found"]},
        )
        self.assertEqual((code2, rep2), (0, None))


@unittest.skipUnless(
    shutil.which("bash") and shutil.which("carapace") and shutil.which("fzf"),
    "requires bash, carapace, and fzf",
)
class BashFzfModePtyTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.home = self.root / "home"
        self.home.mkdir()
        self.bashrc = self.home / ".bashrc"
        self.bashrc.write_text(
            f'PS1="BREADY> "\n'
            f'export SHELL_LIVE_COMPLETE_MODE=fzf\n'
            f'export SHELL_LIVE_COMPLETE_FZF_BASH_COMPLETION=/nonexistent\n'
            f'source "{PREINIT_BASH}"\n'
            f'alias gco="git checkout"\n'
            f'source "{INIT_BASH}"\n'
        )

        self.work = self.root / "repo"
        self.work.mkdir()
        (self.work / "alpha_dir").mkdir()
        (self.work / "beta_dir").mkdir()
        subprocess.run(["git", "init", "-b", "main"], cwd=self.work, check=True, stdout=subprocess.DEVNULL)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=self.work, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=self.work, check=True)
        (self.work / "README.md").write_text("hi\n")
        subprocess.run(["git", "add", "README.md"], cwd=self.work, check=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=self.work, check=True, stdout=subprocess.DEVNULL)

    def _spawn_bash(self) -> int:
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 100, 0, 0))

        def setup_ctty() -> None:
            os.setsid()
            fcntl.ioctl(slave, termios.TIOCSCTTY, 0)

        env = {
            **os.environ,
            "HOME": str(self.home),
            "TERM": "xterm-256color",
        }
        proc = subprocess.Popen(
            [shutil.which("bash") or "bash", "--noprofile", "--rcfile", str(self.bashrc), "-i"],
            stdin=slave,
            stdout=slave,
            stderr=slave,
            cwd=self.work,
            env=env,
            preexec_fn=setup_ctty,
        )
        os.close(slave)
        self.addCleanup(proc.wait, timeout=5)
        self.addCleanup(proc.kill)
        read_until(master, b"\x1b[?2004h", timeout=8.0)
        return master

    def _capture_line(self, master: int) -> str:
        os.write(master, b"\x01printf '%s=[%s]_%s\\n' 'GOT_LINE' '\x05' 'CAPDONE'\r")
        out = read_until(master, b"_CAPDONE\r\n", timeout=5.0).decode(errors="replace")
        clean = _ANSI_RE.sub("", out)
        m = re.search(r"GOT_LINE=\[([^\r\n]*)\]_CAPDONE", clean)
        self.assertIsNotNone(m, clean)
        assert m is not None
        read_until(master, b"\x1b[?2004h", timeout=5.0)
        return m.group(1)

    def test_carapace_fzf_descriptions_alias_cancel_and_mit_fallback(self) -> None:
        master = self._spawn_bash()

        # 1) `git b<Tab>` opens fzf with Carapace descriptions; selecting `branch` inserts `git branch `.
        os.write(master, b"git b")
        read_until(master, b"git b", timeout=5.0)
        os.write(master, b"\t")
        popup = read_until(master, b"List, create, or delete branches", timeout=8.0).decode(errors="replace")
        self.assertIn("List, create, or delete branches", _ANSI_RE.sub("", popup))
        os.write(master, b"ranch")
        time.sleep(0.2)
        os.write(master, b"\r")
        read_until(master, b"\x1b[?2004h", timeout=5.0)
        self.assertEqual(self._capture_line(master), "git branch ")

        # 2) Single match (`ls --col<Tab>`) completes immediately without opening fzf.
        os.write(master, b"ls --col")
        read_until(master, b"ls --col", timeout=5.0)
        os.write(master, b"\t")
        read_until(master, b"or ", timeout=5.0)
        self.assertEqual(self._capture_line(master), "ls --color ")

        # 3) Alias (`gco <Tab>`) expands `git checkout`, shows branch description, preserves `gco`.
        os.write(master, b"gco ")
        read_until(master, b"gco ", timeout=5.0)
        os.write(master, b"\t")
        alias_popup = read_until(master, b"init", timeout=8.0).decode(errors="replace")
        self.assertIn("main", _ANSI_RE.sub("", alias_popup))
        os.write(master, b"main")
        time.sleep(0.2)
        os.write(master, b"\r")
        read_until(master, b"\x1b[?2004h", timeout=5.0)
        self.assertEqual(self._capture_line(master), "gco main ")

        # 4) Cancelling fzf with Esc leaves `git b` untouched.
        os.write(master, b"git b")
        read_until(master, b"git b", timeout=5.0)
        os.write(master, b"\t")
        read_until(master, b"List, create, or delete branches", timeout=8.0)
        os.write(master, b"\x1b")
        read_until(master, b"\x1b[?2004h", timeout=5.0)
        self.assertEqual(self._capture_line(master), "git b")

        # 5) Without fzf-bash-completion.sh, `cd <Tab>` uses pure-MIT compgen + fzf fallback cleanly.
        os.write(master, b"cd ")
        read_until(master, b"cd ", timeout=5.0)
        os.write(master, b"\t")
        cd_popup = read_until(master, b"beta_dir", timeout=8.0).decode(errors="replace")
        self.assertIn("beta_dir", _ANSI_RE.sub("", cd_popup))
        os.write(master, b"beta")
        time.sleep(0.2)
        os.write(master, b"\r")
        read_until(master, b"\x1b[?2004h", timeout=5.0)
        self.assertEqual(self._capture_line(master), "cd beta_dir/")


if __name__ == "__main__":
    unittest.main()
