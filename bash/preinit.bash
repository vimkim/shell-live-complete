# Pre-init hook for Bash: loads minimal ble.sh (--noattach) when enabled and
# enables progcomp_alias so Bash aliases inherit Carapace completions.

[ -n "${BASH_VERSION:-}" ] || return 0
case $- in
    *i*) ;;
    *) return 0 ;;
esac

if [ -z "${SHELL_LIVE_COMPLETE_DIR:-}" ]; then
    SHELL_LIVE_COMPLETE_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
fi

_slc_mode="${SHELL_LIVE_COMPLETE_MODE:-auto}"
if [[ -z "${BASH_DISABLE_BLESH:-}" && ( "$_slc_mode" = "auto" || "$_slc_mode" = "ble" ) ]]; then
    for _slc_blesh in \
        "${SHELL_LIVE_COMPLETE_BLESH:-}" \
        "$HOME/.local/share/blesh/ble.sh" \
        "/usr/share/blesh/ble.sh" \
        "/usr/local/share/blesh/ble.sh"; do
        if [[ -n "$_slc_blesh" && -r "$_slc_blesh" ]]; then
            if [ -r "$SHELL_LIVE_COMPLETE_DIR/bash/blesh-init.sh" ]; then
                source -- "$_slc_blesh" --noattach --rcfile "$SHELL_LIVE_COMPLETE_DIR/bash/blesh-init.sh"
            else
                source -- "$_slc_blesh" --noattach
            fi
            break
        fi
    done
    unset _slc_blesh
fi
unset _slc_mode

if (( BASH_VERSINFO[0] >= 5 )); then
    shopt -s progcomp_alias
fi
