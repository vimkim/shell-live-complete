# Carapace loader for Bash: picks bash-ble when ble.sh is attached, else bash.

[ -n "${BASH_VERSION:-}" ] || return 0
case $- in
    *i*) ;;
    *) return 0 ;;
esac

if (( BASH_VERSINFO[0] >= 4 )) && command -v carapace >/dev/null 2>&1; then
    if [[ -n "${BLE_VERSION-}" ]]; then
        source <(carapace _carapace bash-ble)
    else
        source <(carapace _carapace bash)
    fi
fi
