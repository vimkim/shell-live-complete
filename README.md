<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/hero-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/hero-light.svg">
    <img src="./assets/readme/hero-light.svg" width="100%" alt="shell-live-complete: live-filtering Carapace completion for Bash and Zsh">
  </picture>
</p>

<p align="center"><strong>English</strong> · <a href="./README.ko.md">한국어</a></p>

`shell-live-complete` brings Nushell-style live-filtering [Carapace](https://carapace.sh/) completion menus to Bash and Zsh. Pressing `Tab` keeps your editline active in Zsh (`zsh/complist`) and Bash (minimal `ble.sh`), or falls back to an interactive `fzf` popup with Carapace descriptions when `ble.sh` is disabled or missing.

## How it works

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/how-it-works-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/how-it-works-light.svg">
    <img src="./assets/readme/how-it-works-light.svg" width="100%" alt="shell-live-complete routing flow across Zsh, Bash ble.sh, Bash fzf, and Readline fallbacks">
  </picture>
</p>

Zsh loads built-in `zsh/complist` with `menu select interactive`, `group-order`, and `menuselect` `Tab`/`Shift-Tab` navigation so typing updates the editline and narrows Carapace candidates together. Bash loads minimal `ble.sh` with syntax highlighting and status markers turned off, leaving `complete_menu_filter=1` and `progcomp_alias` active for `carapace _carapace bash-ble`. When `ble.sh` is absent or bypassed with `BASH_DISABLE_BLESH=1`, `carapace-fzf-complete` parses the active command segment, expands Bash aliases, queries `carapace <cmd> export`, displays colored descriptions in `fzf`, and exits `10` to hand non-Carapace completions to an optional external `fzf_bash_completion` or a built-in MIT `compgen` fallback.

## Quickstart

Clone the repository and pick your shell integration:

```bash
git clone https://github.com/vimkim/shell-live-complete.git ~/.local/share/shell-live-complete
```

For Zsh, load `zsh/init.zsh` in `~/.zshrc` after `compinit` and Oh My Zsh or plugin managers:

```zsh
source "$HOME/.local/share/shell-live-complete/zsh/init.zsh"
```

For Bash, load `bash/preinit.bash` before Readline `bind` calls and `bash/init.bash` at the end of `~/.bashrc`:

```bash
# Near the top of interactive ~/.bashrc
source "$HOME/.local/share/shell-live-complete/bash/preinit.bash"

# At the end of ~/.bashrc
source "$HOME/.local/share/shell-live-complete/bash/init.bash"
```

Run `just --choose` inside the repository to pick lint, test, diagram, or demo recording recipes interactively.

## Live demos

Both demos run `git checko<Tab>`, accept `checkout`, press `<Tab>` to list branches with commit descriptions, type to filter down to `feat/live-filter`, and execute `git checkout feat/live-filter`.

### Zsh (`zsh/complist` interactive menu)

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/demo-zsh-dark.gif">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/demo-zsh-light.gif">
    <img src="./assets/readme/demo-zsh-light.gif" width="100%" alt="Zsh live-filtering git checkout completion demo">
  </picture>
</p>

### Bash (minimal `ble.sh` live menu)

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/demo-bash-dark.gif">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/demo-bash-light.gif">
    <img src="./assets/readme/demo-bash-light.gif" width="100%" alt="Bash minimal ble.sh live-filtering git checkout completion demo">
  </picture>
</p>

## Usage and configuration

### Behavior by shell and mode

| Shell / Mode | Keeps editline | Live filter as you type | Carapace descriptions | Notes |
|---|:---:|:---:|:---:|---|
| Zsh (`zsh/init.zsh`) | Yes | Yes (case-insensitive, substring) | Yes | Built-in `zsh/complist` (`menu select interactive`), no plugins needed |
| Bash + minimal `ble.sh` | Yes | Yes (`complete_menu_filter=1`) | Yes (`bash-ble`) | Disables highlighting, ghost text, and markers; expands aliases (`progcomp_alias`) |
| Bash + `fzf` fallback | No (modal) | Yes (inside `fzf`) | Yes (`carapace ... export`) | Runs without `ble.sh`; expands aliases and falls back to `compgen` + `fzf` |
| Bash + Readline fallback | Yes | No (`menu-complete`) | `Alt-?` | Zero external UI dependency |

### Prerequisites

- [carapace-bin](https://carapace.sh/) (`carapace >= 1.0`)
- Zsh: Zsh 5.x (uses built-in `zsh/complist`)
- Bash live menu: Bash 4+ (5+ for `progcomp_alias`) and [ble.sh](https://github.com/akinomyoga/ble.sh) (optional, auto-detected)
- Bash `fzf` fallback: `fzf` and `python3` (uses an optional external `~/.config/bash/fzf-bash-completion.sh` if present, otherwise built-in MIT `compgen` + `fzf`)

### Keybindings

- Zsh (`menuselect`): `Tab` / `Down` moves forward, `Shift-Tab` / `Up` moves backward, typing narrows the menu live, `Enter` inserts onto the editline without executing, and `Ctrl-G` cancels.
- Bash (`ble.sh`): `Tab` opens the menu or completes the highlighted candidate, typing narrows the menu live, `Enter` accepts and submits, and `Ctrl-G` cancels.

### Environment variables

| Variable | Default | Effect |
|---|---|---|
| `BASH_DISABLE_BLESH` | unset | Set `1` to bypass `ble.sh` and use the `fzf` popup mode |
| `SHELL_LIVE_COMPLETE_MODE` | `auto` | One of `auto`, `ble`, `fzf`, or `readline` |
| `SHELL_LIVE_COMPLETE_BLESH` | auto-detected | Custom path to `ble.sh` |
| `SHELL_LIVE_COMPLETE_FZF_BASH_COMPLETION` | `~/.config/bash/fzf-bash-completion.sh` | Optional external GPL-3.0 `fzf-bash-completion.sh` for non-Carapace Bash completions |
| `SHELL_LIVE_COMPLETE_SKIP_CARAPACE` | unset | Set `1` when initializing `carapace _carapace` yourself |
| `SHELL_LIVE_COMPLETE_MENU_COMPLETE` | `1` | Zsh only: set `0` to complete the common prefix on 1st `Tab` and enter `interactive` on 2nd `Tab` |

If you manage `carapace` loading order yourself (for example, before `wt config shell init bash`), source `bash/carapace.bash` at that point; `bash/init.bash` skips reloading when `_carapace_completer` or `_carapace_completer_ble` already exists.

## Development and license

Run syntax checks and the unit/PTY test suite:

```bash
just check
```

Regenerate Archify architecture SVGs or re-record the Zsh and Bash demo GIFs:

```bash
just readme-diagrams
just record-demos
```

Licensed under the [MIT License](LICENSE).
