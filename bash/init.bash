# Post-init hook for Bash: wires Readline defaults, Carapace, and attaches
# either ble.sh (live menu) or fzf Tab completion (fallback).

[ -n "${BASH_VERSION:-}" ] || return 0
case $- in
    *i*) ;;
    *) return 0 ;;
esac

if [ -z "${SHELL_LIVE_COMPLETE_DIR:-}" ]; then
    SHELL_LIVE_COMPLETE_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
fi

if [[ -z "${BLE_VERSION-}" && -t 0 ]] && [[ -o emacs || -o vi ]]; then
    bind 'set show-all-if-ambiguous on'
    bind 'set menu-complete-display-prefix on'
    bind 'set completion-ignore-case on'
    bind 'set colored-stats on'
    bind 'set colored-completion-prefix on'
    bind 'TAB:menu-complete'
    bind '"\e[Z": menu-complete-backward'
fi

if [[ -z "${SHELL_LIVE_COMPLETE_SKIP_CARAPACE:-}" ]] \
    && ! declare -F _carapace_completer >/dev/null 2>&1 \
    && ! declare -F _carapace_completer_ble >/dev/null 2>&1; then
    . "$SHELL_LIVE_COMPLETE_DIR/bash/carapace.bash"
fi

if [[ -n "${BLE_VERSION-}" ]]; then
    ble-attach
elif [[ "${SHELL_LIVE_COMPLETE_MODE:-auto}" != "readline" ]] && command -v fzf >/dev/null 2>&1; then
    . "$SHELL_LIVE_COMPLETE_DIR/bash/carapace-fzf.sh"
fi
