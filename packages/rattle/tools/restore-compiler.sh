#!/usr/bin/env bash
# Install only the qualified compiler bundle pinned by this package.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
lock="$here/../compiler.lock.json"
toolchain="$here/../toolchain.lock.json"
source_dir=$(realpath "${1:?usage: restore-compiler.sh UPSTREAM_DIR}")
upstream=$(jq -er .upstream.commit "$toolchain")
lock_hash=$(sha256sum "$toolchain" | cut -d' ' -f1)
[[ "$(git -C "$source_dir" rev-parse HEAD)" == "$upstream" ]]
jq -e --arg upstream "$upstream" --arg hash "$lock_hash" \
    '.schema == 1 and .upstream_commit == $upstream and .toolchain_lock_sha256 == $hash' "$lock" >/dev/null
url=$(jq -er .asset_url "$lock")
case "$url" in
    https://github.com/anbani/anbani/releases/download/rattle-toolchain-*/*) ;;
    *) echo 'Compiler asset must be a pinned Anbani toolchain release.' >&2; exit 1 ;;
esac
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
curl --fail --silent --show-error --location --proto '=https' --retry 3 "$url" -o "$work/compiler.tar.gz"
printf '%s  %s\n' "$(jq -er .asset_sha256 "$lock")" "$work/compiler.tar.gz" | sha256sum --check -
tar -xzf "$work/compiler.tar.gz" -C "$work" --no-same-owner
(cd "$work" && sha256sum --check SHA256SUMS)
compiler_hash=$(jq -er .compiler_sha256 "$lock")
jq -e --arg upstream "$upstream" --arg hash "$lock_hash" --arg checksum "$compiler_hash" \
    '.upstream_commit == $upstream and .lock_sha256 == $hash and .compiler_sha256 == $checksum and .bootstrap_stage_4_5_equal == true' \
    "$work/compiler.json" >/dev/null
jq -e '.upstream_cat == true and .upstream_stack_test == true and .external_consumer == true' "$work/qualification.json" >/dev/null
printf '%s  %s\n' "$compiler_hash" "$work/rattle" | sha256sum --check -
install -D -m755 "$work/rattle" "$source_dir/rattle/build/rattle"
