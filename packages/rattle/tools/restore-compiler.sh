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
expected_url="https://github.com/anbani/anbani/releases/download/rattle-toolchain-$lock_hash/rattle-compiler-x86_64-linux.tar.gz"
[[ "$url" == "$expected_url" ]] || { echo 'Compiler asset does not match the pinned toolchain lock.' >&2; exit 1; }
run_id=$(jq -er '.qualification_run_id | select(type == "string" and test("^[1-9][0-9]*$"))' "$lock")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
curl --fail --silent --show-error --location --proto '=https' --retry 3 "$url" -o "$work/compiler.tar.gz"
printf '%s  %s\n' "$(jq -er .asset_sha256 "$lock")" "$work/compiler.tar.gz" | sha256sum --check -
tar -xzf "$work/compiler.tar.gz" -C "$work" --no-same-owner
(cd "$work" && sha256sum --check SHA256SUMS)
compiler_hash=$(jq -er .compiler_sha256 "$lock")
jq -e --arg upstream "$upstream" --arg hash "$lock_hash" --arg checksum "$compiler_hash" --arg run "$run_id" \
    '.schema == 1 and .upstream_commit == $upstream and .lock_sha256 == $hash and .compiler_sha256 == $checksum and
      .github_run_id == $run and .bootstrap_stage_4_5_equal == true' "$work/compiler.json" >/dev/null
source_sha=$(jq -er '.anbani_source_sha | select(type == "string" and test("^[0-9a-f]{40}$"))' "$work/compiler.json")
jq -e --arg run "$run_id" --arg source "$source_sha" \
    '.schema == 1 and .github_run_id == $run and .anbani_source_sha == $source and
      .upstream_cat == true and .upstream_stack_test == true and .external_consumer == true' "$work/qualification.json" >/dev/null
printf '%s  %s\n' "$compiler_hash" "$work/rattle" | sha256sum --check -
install -D -m755 "$work/rattle" "$source_dir/rattle/build/rattle"
