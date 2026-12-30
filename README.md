# shell-live-complete

[![MIT License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[한국어](README.ko.md)

Nushell-like live-filtering [Carapace](https://carapace.sh/) completion for **Bash** and **Zsh**.

Pressing `Tab` keeps your editline active (in Zsh and Bash + `ble.sh`) and narrows the candidate menu with Carapace descriptions as you keep typing — or falls back cleanly to an interactive `fzf` popup with Carapace descriptions when `ble.sh` is disabled or unavailable.

## Behavior by shell

| Shell / Mode | Keeps editline | Live filter as you type | Carapace descriptions | Notes |
|---|:---:|:---:|:---:|---|
| **Zsh** (`zsh/init.zsh`) | Yes | Yes (case-insensitive / substring) | Yes | Built-in `zsh/complist` (`menu select interactive`), no plugins required |
| **Bash + minimal `ble.sh`** | Yes | Yes (`complete_menu_filter=1`) | Yes (`bash-ble`) | Strips `ble.sh` down to menu completion only; supports Bash aliases (`progcomp_alias`) |
| **Bash + `fzf` fallback** | No (modal) | Yes (inside `fzf`) | Yes (`carapace ... export`) | Works without `ble.sh`; supports Bash aliases and falls back to `compgen` + `fzf` |
| **Bash + Readline fallback** | Yes | No (`menu-complete`) | `Alt-?` | Zero external UI dependency |

## Prerequisites

- [carapace-bin](https://carapace.sh/) (`carapace >= 1.0`)
- **Zsh**: Zsh 5.x (uses built-in `zsh/complist`)
- **Bash live menu**: Bash 4+ (5+ for `progcomp_alias`) + [ble.sh](https://github.com/akinomyoga/ble.sh) (optional; auto-detected)
- **Bash `fzf` fallback**: `fzf` + `python3` (optional external [fzf-tab-completion](https://github.com/lincheney/fzf-tab-completion) is used if present, otherwise built-in MIT `compgen` + `fzf` handles non-Carapace commands)

## Installation

```bash
git clone https://github.com/vimkim/shell-live-complete.git ~/.local/share/shell-live-complete
```

### Zsh (`~/.zshrc`)

Load after `compinit` (and after Oh My Zsh / plugin managers so nothing overrides `menu` styles):

```zsh
source "$HOME/.local/share/shell-live-complete/zsh/init.zsh"
```

If you already initialize Carapace separately (for example via a startup cache), set `SHELL_LIVE_COMPLETE_SKIP_CARAPACE=1` before sourcing `zsh/init.zsh`.

### Bash (`~/.bashrc`)

`bash/preinit.bash` loads minimal `ble.sh --noattach` (when installed) and enables `progcomp_alias`. `bash/init.bash` wires Readline defaults, Carapace, and attaches `ble.sh` or `fzf` completion:

```bash
# Near the top of interactive ~/.bashrc (before Readline bind calls)
source "$HOME/.local/share/shell-live-complete/bash/preinit.bash"

# ... your aliases and PATH/tool integrations (starship, atuin, wt, ...) ...

# At the end of ~/.bashrc
source "$HOME/.local/share/shell-live-complete/bash/init.bash"
```

If you manage `carapace` ordering yourself (e.g., before `wt config shell init bash`), source `bash/carapace.bash` at that point and `bash/init.bash` will detect `_carapace_completer` / `_carapace_completer_ble` and skip reloading it.

## Keybindings

- **Zsh (`menuselect`)**:
  - `Tab` / `Down`: next candidate
  - `Shift-Tab` / `Up`: previous candidate
  - Keep typing: updates editline and filters menu live
  - `Enter`: accept candidate onto editline without executing
  - `Ctrl-G`: cancel
- **Bash (`ble.sh`)**:
  - `Tab`: open menu / complete highlighted match
  - Keep typing: updates editline and filters menu live
  - `Enter`: accept match (or press `Tab` twice / arrows to select)
  - `Ctrl-G`: cancel

## Configuration

| Variable | Default | Effect |
|---|---|---|
| `BASH_DISABLE_BLESH` | unset | Set `1` to bypass `ble.sh` and use the `fzf` popup mode |
| `SHELL_LIVE_COMPLETE_MODE` | `auto` | `auto`, `ble`, `fzf`, or `readline` |
| `SHELL_LIVE_COMPLETE_BLESH` | auto-detected | Custom path to `ble.sh` |
| `SHELL_LIVE_COMPLETE_FZF_BASH_COMPLETION` | `~/.config/bash/fzf-bash-completion.sh` | Optional external GPL-3.0 `fzf-bash-completion.sh` path for non-Carapace Bash specs |
| `SHELL_LIVE_COMPLETE_SKIP_CARAPACE` | unset | Set `1` if you invoke `carapace _carapace` yourself |
| `SHELL_LIVE_COMPLETE_MENU_COMPLETE` | `1` | Zsh only: set `0` to keep `unsetopt MENU_COMPLETE` (common prefix on 1st Tab, interactive menu on 2nd Tab) |

## Verification

```bash
just check
# or directly:
python3 -m unittest discover -s tests -v
```

## License

[MIT](LICENSE)
