#!/usr/bin/env python3
"""Record real Zsh and Bash `git checkout` live-completion demos to light/dark GIFs."""

from __future__ import annotations

import fcntl
import json
import os
from pathlib import Path
import pty
import select
import shutil
import struct
import subprocess
import tempfile
import termios
import time


REPO = Path(__file__).resolve().parents[1]
ASSETS = REPO / "assets/readme"
COLS = 86
ROWS = 18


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


def _setup_demo_repo(repo_dir: Path) -> None:
    repo_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-b", "main"], cwd=repo_dir, check=True, stdout=subprocess.DEVNULL)
    subprocess.run(["git", "config", "user.email", "demo@example.com"], cwd=repo_dir, check=True)
    subprocess.run(["git", "config", "user.name", "Demo"], cwd=repo_dir, check=True)

    (repo_dir / "README.md").write_text("demo\n")
    subprocess.run(["git", "add", "README.md"], cwd=repo_dir, check=True)
    subprocess.run(["git", "commit", "-m", "Initial setup"], cwd=repo_dir, check=True, stdout=subprocess.DEVNULL)

    for branch, msg in (
        ("feat/live-filter", "Filter menu while keeping editline"),
        ("feat/zsh-group-order", "Prioritize main commands"),
        ("fix/alias-expansion", "Expand bash aliases via progcomp_alias"),
    ):
        subprocess.run(["git", "checkout", "-b", branch], cwd=repo_dir, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        (repo_dir / "README.md").write_text(f"{branch}\n")
        subprocess.run(["git", "commit", "-am", msg], cwd=repo_dir, check=True, stdout=subprocess.DEVNULL)

    subprocess.run(["git", "checkout", "main"], cwd=repo_dir, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _record_pty_cast(
    argv: list[str],
    env: dict[str, str],
    cwd: Path,
    ready_marker: bytes,
    steps: list[tuple[str, float]],
    cast_path: Path,
) -> None:
    master, slave = pty.openpty()
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0))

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

    events: list[tuple[float, str]] = []
    dsr_count = 0
    da2_count = 0
    all_bytes = b""

    def pump(duration: float, record: bool, t_start: float) -> None:
        nonlocal dsr_count, da2_count, all_bytes
        end = time.monotonic() + duration
        while time.monotonic() < end:
            if select.select([master], [], [], 0.03)[0]:
                try:
                    chunk = os.read(master, 65536)
                except OSError:
                    break
                if not chunk:
                    break
                all_bytes += chunk
                while dsr_count < all_bytes.count(b"\x1b[6n"):
                    os.write(master, b"\x1b[5;1R")
                    dsr_count += 1
                while da2_count < all_bytes.count(b"\x1b[>c"):
                    os.write(master, b"\x1b[>0;10;1c")
                    da2_count += 1
                if record:
                    cleaned = chunk.replace(b"\x1b[6n", b"").replace(b"\x1b[>c", b"")
                    if cleaned:
                        events.append((time.monotonic() - t_start, cleaned.decode("utf-8", "replace")))

    try:
        # Wait for shell init
        init_deadline = time.monotonic() + 10.0
        while ready_marker not in all_bytes and time.monotonic() < init_deadline:
            pump(0.1, record=False, t_start=0.0)
        pump(0.4, record=False, t_start=0.0)

        # Clear screen and record clean prompt
        t0 = time.monotonic()
        os.write(master, b"\x0c")
        pump(0.35, record=True, t_start=t0)

        for payload, pause in steps:
            if payload:
                os.write(master, payload.encode("utf-8"))
            pump(pause, record=True, t_start=t0)
    finally:
        proc.kill()
        proc.wait(timeout=5)
        os.close(master)

    header = {
        "version": 2,
        "width": COLS,
        "height": ROWS,
        "timestamp": int(time.time()),
        "env": {"SHELL": argv[0], "TERM": "xterm-256color"},
    }
    with cast_path.open("w", encoding="utf-8") as fp:
        fp.write(json.dumps(header) + "\n")
        for ts, text in events:
            fp.write(json.dumps([round(ts, 4), "o", text]) + "\n")


def _type_steps(text: str, char_delay: float = 0.08) -> list[tuple[str, float]]:
    return [(ch, char_delay) for ch in text]


def _render_agg(cast_path: Path, out_gif: Path, theme: str) -> None:
    subprocess.run(
        [
            "agg",
            "--cols",
            str(COLS),
            "--rows",
            str(ROWS),
            "--font-family",
            "IBM Plex Mono,DejaVu Sans Mono",
            "--font-size",
            "16",
            "--line-height",
            "1.35",
            "--last-frame-duration",
            "2.8",
            "--theme",
            theme,
            str(cast_path),
            str(out_gif),
        ],
        check=True,
    )


def main() -> int:
    ASSETS.mkdir(parents=True, exist_ok=True)
    blesh = _find_blesh()
    if blesh is None:
        raise RuntimeError("ble.sh is required to record the Bash live-menu demo")

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        home = root / "home"
        home.mkdir()
        (home / ".cache").mkdir()
        real_cache = Path.home() / ".cache/blesh"
        if real_cache.is_dir():
            shutil.copytree(real_cache, home / ".cache/blesh")

        # Record Zsh demo
        zsh_repo = root / "repo-zsh"
        _setup_demo_repo(zsh_repo)
        (home / ".zshrc").write_text(
            'bindkey -e\n'
            'PROMPT="%F{cyan}demo%f %F{magenta}main%f %F{green}❯%f "\n'
            'autoload -Uz compinit\n'
            'compinit -u -C -d "$ZDOTDIR/.zcompdump"\n'
            f'source "{REPO / "zsh/init.zsh"}"\n'
        )
        zsh_steps: list[tuple[str, float]] = [
            *_type_steps("git checko"),
            ("\t", 1.15),
            ("\r", 0.55),
            ("\t", 1.25),
            *_type_steps("feat/l", 0.12),
            ("", 1.15),
            ("\r", 0.55),
            ("\r", 1.3),
        ]
        zsh_cast = root / "zsh.cast"
        _record_pty_cast(
            [shutil.which("zsh") or "zsh", "--no-globalrcs", "-i"],
            {**os.environ, "HOME": str(home), "ZDOTDIR": str(home), "TERM": "xterm-256color"},
            zsh_repo,
            "❯".encode("utf-8"),
            zsh_steps,
            zsh_cast,
        )
        _render_agg(zsh_cast, ASSETS / "demo-zsh-light.gif", "github-light")
        _render_agg(zsh_cast, ASSETS / "demo-zsh-dark.gif", "github-dark")

        # Record Bash (minimal ble.sh) demo
        bash_repo = root / "repo-bash"
        _setup_demo_repo(bash_repo)
        bashrc = home / ".bashrc"
        bashrc.write_text(
            'PS1="\\[\\e[36m\\]demo\\[\\e[0m\\] \\[\\e[35m\\]main\\[\\e[0m\\] \\[\\e[32m\\]❯\\[\\e[0m\\] "\n'
            f'export SHELL_LIVE_COMPLETE_BLESH="{blesh}"\n'
            f'source "{REPO / "bash/preinit.bash"}"\n'
            f'source "{REPO / "bash/init.bash"}"\n'
        )
        bash_steps: list[tuple[str, float]] = [
            *_type_steps("git checko"),
            ("\t", 1.15),
            (" ", 0.55),
            ("\t", 1.25),
            *_type_steps("live", 0.14),
            ("", 1.15),
            ("\t", 0.65),
            ("\r", 1.3),
        ]
        bash_cast = root / "bash.cast"
        _record_pty_cast(
            [shutil.which("bash") or "bash", "--noprofile", "--rcfile", str(bashrc), "-i"],
            {**os.environ, "HOME": str(home), "TERM": "xterm-256color"},
            bash_repo,
            "❯".encode("utf-8"),
            bash_steps,
            bash_cast,
        )
        _render_agg(bash_cast, ASSETS / "demo-bash-light.gif", "github-light")
        _render_agg(bash_cast, ASSETS / "demo-bash-dark.gif", "github-dark")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
