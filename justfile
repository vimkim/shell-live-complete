ARCHIFY := env_var_or_default("ARCHIFY", env_var("HOME") + "/.agents/skills/archify")

default:
    @just --list

lint:
    bash -n bash/preinit.bash bash/carapace.bash bash/blesh-init.sh bash/carapace-fzf.sh bash/init.bash scripts/render-readme-diagrams.sh
    zsh -n zsh/init.zsh

test:
    python3 -m unittest discover -s tests -v

readme-diagrams:
    ARCHIFY="{{ARCHIFY}}" bash scripts/render-readme-diagrams.sh

record-demos:
    python3 scripts/record-demos.py

check: lint test
