#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
lock="$here/../toolchain.lock.json"
target=${1:?usage: install-bazelisk.sh TARGET_DIRECTORY}
version=$(jq -er .bazelisk.version "$lock")
digest=$(jq -er .bazelisk.linux_amd64_sha256 "$lock")
mkdir -p "$target"
curl --fail --silent --show-error --location --retry 3 \
    "https://github.com/bazelbuild/bazelisk/releases/download/$version/bazelisk-linux-amd64" -o "$target/bazel"
printf '%s  %s\n' "$digest" "$target/bazel" | sha256sum --check -
chmod 0755 "$target/bazel"
