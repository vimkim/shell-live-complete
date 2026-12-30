#!/bin/bash
# Regenerate light and dark Archify SVGs from assets/readme/source/how-it-works.json.
set -eu

repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
archify_dir="${ARCHIFY:-$HOME/.agents/skills/archify}"
archify_bin="$archify_dir/bin/archify.mjs"
export_svg="$archify_dir/bin/export-svg.mjs"

tmp_dir="$(mktemp -d)"
trap 'rm -rf -- "$tmp_dir" "$repo_root/.archify"' EXIT

node "$archify_bin" finalize workflow \
    "$repo_root/assets/readme/source/how-it-works.json" \
    "$tmp_dir/how-it-works.html" \
    --repo-root "$repo_root" \
    --quality showcase \
    --json

rm -f \
    "$repo_root/assets/readme/how-it-works-light.svg" \
    "$repo_root/assets/readme/how-it-works-dark.svg"

node "$export_svg" "$tmp_dir/how-it-works.html" "$repo_root/assets/readme/how-it-works-light.svg" light
node "$export_svg" "$tmp_dir/how-it-works.html" "$repo_root/assets/readme/how-it-works-dark.svg" dark
