default:
    @just --list

lint:
    bash -n bash/preinit.bash bash/carapace.bash bash/blesh-init.sh bash/carapace-fzf.sh bash/init.bash
    zsh -n zsh/init.zsh

test:
    python3 -m unittest discover -s tests -v

check: lint test
