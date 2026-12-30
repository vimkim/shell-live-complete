# Live-filtering completion menu for Zsh using built-in zsh/complist and Carapace.

[ -n "${ZSH_VERSION:-}" ] || return 0
case $- in
    *i*) ;;
    *) return 0 ;;
esac

if ! (( $+functions[fzf-tab-complete] || $+functions[_fzf_tab_complete] )); then
    zmodload -i zsh/complist
    if [[ "${SHELL_LIVE_COMPLETE_MENU_COMPLETE:-1}" != "0" ]]; then
        setopt MENU_COMPLETE
    fi
    zstyle ':completion:*:*:*:*:*' menu select interactive
    zstyle ':completion:*' menu select interactive
    zstyle ':completion:*' matcher-list 'm:{a-z}={A-Z}' 'r:|[._-]=* r:|=*' 'l:|=* r:|=*'
    zstyle ':completion:*' group-name ''
    zstyle ':completion:*' group-order 'main commands' 'commands' 'subcommands'
    zstyle ':completion:*:*:git:*' group-order \
        'main commands' \
        'ancillary manipulator commands' \
        'ancillary interrogator commands' \
        'interrogator commands' \
        'low-level manipulator commands' \
        'low-level interrogator commands' \
        'low-level helper commands'
    zstyle ':completion:*' format $'\e[2;37mCompleting %d\e[m'
    bindkey -M menuselect '^I' down-line-or-history
    bindkey -M menuselect '^[[Z' up-line-or-history
    [[ -n "${terminfo[kcbt]:-}" ]] && bindkey -M menuselect "$terminfo[kcbt]" up-line-or-history
fi

if [[ -z "${SHELL_LIVE_COMPLETE_SKIP_CARAPACE:-}" ]] \
    && (( $+commands[carapace] )) \
    && ! (( $+functions[_carapace_completer] )); then
    source <(carapace _carapace zsh)
fi
