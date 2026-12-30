# Interactive fzf Tab completion for Bash (MIT):
# Uses Carapace `export` JSON (colored candidates + descriptions, incl. Bash
# aliases) when available, and delegates everything else to an optional external
# fzf_bash_completion or a lightweight built-in compgen + fzf fallback.

[ -n "${BASH_VERSION:-}" ] || return 0
case $- in
    *i*) ;;
    *) return 0 ;;
esac

if [ -z "${SHELL_LIVE_COMPLETE_DIR:-}" ]; then
    SHELL_LIVE_COMPLETE_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
fi

for _slc_fzf_bash in \
    "${SHELL_LIVE_COMPLETE_FZF_BASH_COMPLETION:-}" \
    "$HOME/.config/bash/fzf-bash-completion.sh"; do
    if [[ -n "$_slc_fzf_bash" && -r "$_slc_fzf_bash" ]]; then
        . "$_slc_fzf_bash"
        break
    fi
done
unset _slc_fzf_bash

# Snapshot commands bound to _carapace_completer after shell init finishes so
# commands with dedicated completers (like wt and cd) stay on fallback.
_SLC_CARAPACE_FZF_CMDS=""
while IFS= read -r _slc_line; do
    case "$_slc_line" in
        *" -F _carapace_completer "*)
            _slc_cmd="${_slc_line##* _carapace_completer }"
            [ -n "$_slc_cmd" ] && _SLC_CARAPACE_FZF_CMDS+=$'C\t'"$_slc_cmd"$'\n'
            ;;
    esac
done < <(complete -p 2>/dev/null)
unset _slc_line _slc_cmd

_slc_resolve_helper() {
    if [ -x "$SHELL_LIVE_COMPLETE_DIR/bin/carapace-fzf-complete" ]; then
        printf '%s\n' "$SHELL_LIVE_COMPLETE_DIR/bin/carapace-fzf-complete"
        return 0
    fi
    command -v carapace-fzf-complete 2>/dev/null
}

_slc_pure_fzf_fallback() {
    local prefix="${READLINE_LINE:0:READLINE_POINT}"
    local cur="" word_start="$READLINE_POINT"
    if [[ "$prefix" =~ (^|[[:space:]])([^[:space:]]*)$ ]]; then
        cur="${BASH_REMATCH[2]}"
        word_start=$(( READLINE_POINT - ${#cur} ))
    fi

    local -a candidates=()
    local line
    if [[ "${prefix:0:word_start}" != *[^[:space:]]* ]]; then
        while IFS= read -r line; do
            candidates+=("$line")
        done < <(compgen -A alias -A builtin -A function -A command -- "$cur" 2>/dev/null | awk '!seen[$0]++')
    elif [[ "$prefix" =~ ^[[:space:]]*cd[[:space:]] ]]; then
        while IFS= read -r line; do
            [[ "$line" != */ ]] && line+="/"
            candidates+=("$line")
        done < <(compgen -d -- "$cur" 2>/dev/null)
    else
        while IFS= read -r line; do
            [[ -d "$line" && "$line" != */ ]] && line+="/"
            candidates+=("$line")
        done < <(compgen -f -- "$cur" 2>/dev/null)
    fi

    (( ${#candidates[@]} > 0 )) || return 0

    local selected
    if (( ${#candidates[@]} == 1 )); then
        selected="${candidates[0]}"
    else
        selected=$(printf '%s\n' "${candidates[@]}" | fzf \
            --height "${FZF_TMUX_HEIGHT:-40%}" \
            --layout=reverse \
            --border=none \
            --select-1 \
            --exit-0 \
            --prompt "> ${prefix#"${prefix%%[![:space:]]*}"}") || return 0
    fi
    [ -n "$selected" ] || return 0

    local escaped suffix="${READLINE_LINE:READLINE_POINT}" trail=" "
    printf -v escaped '%q' "$selected"
    if [[ "$selected" == */ || "$suffix" == " "* ]]; then
        trail=""
    fi
    READLINE_LINE="${READLINE_LINE:0:word_start}${escaped}${trail}${suffix}"
    READLINE_POINT=$(( word_start + ${#escaped} + ${#trail} ))
}

_slc_bash_fzf_tab_complete() {
    local _slc_helper
    _slc_helper="$(_slc_resolve_helper)"
    if [[ -n "${_SLC_CARAPACE_FZF_CMDS:-}" && -n "$_slc_helper" ]] \
        && command -v carapace >/dev/null 2>&1 \
        && command -v fzf >/dev/null 2>&1; then
        local _slc_ctx="${_SLC_CARAPACE_FZF_CMDS}"
        local _slc_alias _slc_val _slc_result _slc_rc
        for _slc_alias in "${!BASH_ALIASES[@]}"; do
            _slc_val="${BASH_ALIASES[$_slc_alias]//[$'\r\n']/ }"
            _slc_ctx+=$'A\t'"$_slc_alias"$'\t'"$_slc_val"$'\n'
        done

        _slc_result=$("$_slc_helper" \
            --line "$READLINE_LINE" \
            --point "$READLINE_POINT" <<<"$_slc_ctx")
        _slc_rc=$?
        if (( _slc_rc == 0 )); then
            if [[ "$_slc_result" == *$'\001' ]]; then
                _slc_result="${_slc_result%$'\001'}"
                READLINE_POINT="${_slc_result%%$'\n'*}"
                READLINE_LINE="${_slc_result#*$'\n'}"
            fi
            return 0
        fi
        if (( _slc_rc != 10 )); then
            return 0
        fi
    fi

    if declare -F fzf_bash_completion >/dev/null 2>&1; then
        # Keep FZF_TMUX_HEIGHT non-empty so fzf-bash-completion skips its \e[6n DSR probe.
        FZF_TMUX_HEIGHT="${FZF_TMUX_HEIGHT:-40%}" fzf_bash_completion
    elif command -v fzf >/dev/null 2>&1; then
        _slc_pure_fzf_fallback
    fi
}

if [[ -t 0 ]] && [[ -o emacs || -o vi ]] && command -v fzf >/dev/null 2>&1; then
    bind -m emacs -x '"\t": _slc_bash_fzf_tab_complete'
    bind -m vi-insert -x '"\t": _slc_bash_fzf_tab_complete'
fi
