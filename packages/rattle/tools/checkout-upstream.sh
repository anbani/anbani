#!/usr/bin/env bash
# Fetch the exact compiler, standard library, AnTT and machine model together.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
lock="$here/../toolchain.lock.json"
source_dir=${1:?usage: checkout-upstream.sh SOURCE_DIRECTORY}
repository=$(jq -er .upstream.repository "$lock")
revision=$(jq -er .upstream.commit "$lock")
if [[ ! "$revision" =~ ^[0-9a-f]{40}$ ]]; then
    echo 'Toolchain lock must contain a full commit SHA.' >&2
    exit 1
fi
if [[ ! -d "$source_dir/.git" ]]; then
    git init --quiet "$source_dir"
    git -C "$source_dir" remote add origin "$repository"
    git -C "$source_dir" fetch --depth=1 origin "$revision"
    git -C "$source_dir" checkout --quiet --detach FETCH_HEAD
fi
[[ "$(git -C "$source_dir" rev-parse HEAD)" == "$revision" ]]
[[ "$(git -C "$source_dir" remote get-url origin)" == "$repository" ]]
git -C "$source_dir" diff --exit-code HEAD --
test -d "$source_dir/antt" && test -d "$source_dir/x86-model" && test -d "$source_dir/rattle"
printf 'Rattle upstream: %s\n' "$revision"
