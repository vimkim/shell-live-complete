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

    # Query Carapace with 3-way closing-quote retry so unclosed quotes do not
    # abort xargs before Carapace sees the partial token.
    _slc_carapace_query() {
        local command="$1" mode="$2" compline="$3"
        local data rc
        data=$(printf '%s\n' "${compline}''" | xargs carapace "${command}" "${mode}" 2>/dev/null)
        rc=$?
        if [ "$rc" -eq 1 ]; then
            data=$(printf '%s\n' "${compline}'" | xargs carapace "${command}" "${mode}" 2>/dev/null)
            rc=$?
            if [ "$rc" -eq 1 ]; then
                data=$(printf '%s\n' "${compline}\"" | xargs carapace "${command}" "${mode}" 2>/dev/null)
                rc=$?
            fi
        fi
        [ "$rc" -eq 0 ] || return 1
        printf '%s' "$data"
    }

    # Normalize COMP_WORDS[0] to its basename (e.g. /bin/rm -> rm) and fall
    # back to Readline's default filename completion when Carapace yields none.
    _carapace_completer() {
        export COMP_LINE
        export COMP_POINT
        export COMP_TYPE
        export COMP_WORDBREAKS

        declare -x CARAPACE_SHELL=bash
        declare -x CARAPACE_SHELL_ALIASES="$(compgen -a)"
        declare -x CARAPACE_SHELL_BUILTINS="$(compgen -b)"
        declare -x CARAPACE_SHELL_FUNCTIONS="$(compgen -A function)"
        declare -x CARAPACE_SHELL_JOBS="$(jobs 2>/dev/null | while read -r line; do [[ $line =~ \[([0-9]+)\] ]] && echo "%${BASH_REMATCH[1]}"; done)"
        declare -x CARAPACE_SHELL_VARIABLES="$(compgen -v)"

        local command="${COMP_WORDS[0]##*/}" nospace data compline="${COMP_LINE:0:${COMP_POINT}}"
        if [[ -z "$command" ]]; then
            COMPREPLY=()
            compopt +o noquote -o default 2>/dev/null
            return 0
        fi

        data=$(_slc_carapace_query "${command}" bash "${compline}") || data=""
        if [[ -z "$data" ]]; then
            COMPREPLY=()
            compopt +o noquote -o default 2>/dev/null
            return 0
        fi

        IFS=$'\001' read -r -d '' nospace data <<<"${data}"
        mapfile -t COMPREPLY < <(printf '%s\n' "${data}")
        unset 'COMPREPLY[-1]'

        [ "${nospace}" = true ] && compopt -o nospace
        local IFS=$'\n'
        [[ "${COMPREPLY[*]}" == "" ]] && COMPREPLY=()
        if (( ${#COMPREPLY[@]} == 0 )); then
            compopt +o noquote -o default 2>/dev/null
        fi
    }

    if [[ -n "${BLE_VERSION-}" ]]; then
        # Defer ble/no-default until Carapace yields at least one candidate so
        # ble.sh's native file completion fallback stays active on empty results.
        _carapace_completer_ble() {
            if [[ ${BLE_ATTACHED-} ]]; then
                [[ :$comp_type: == *:auto:* ]] && return

                local command="${COMP_WORDS[0]##*/}"
                [[ -n "$command" ]] || return 0
                local compline="${COMP_LINE:0:${COMP_POINT}}"
                local data
                data=$(_slc_carapace_query "${command}" bash-ble "${compline}") || data=""

                local IFS=$'\n'
                local -a c=()
                if [[ -n "$data" ]]; then
                    mapfile -t c <<<"$data"
                fi

                local cand yielded=0
                for cand in "${c[@]}"; do
                    if [[ -n "$cand" ]]; then
                        if (( ! yielded )); then
                            compopt -o ble/no-default
                            bleopt complete_menu_style=desc
                            yielded=1
                        fi
                        ble/complete/cand/yield mandb "${cand%$'\t'*}" "${cand##*$'\t'}"
                    fi
                done
            else
                _carapace_completer
            fi
        }
    fi
fi
