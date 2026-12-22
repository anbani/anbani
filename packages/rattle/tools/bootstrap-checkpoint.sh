#!/usr/bin/env bash
# Carry the small necessary state between hosted jobs, preserving executable modes and symlinks.
# Stage 1's upstream WORK directory is resumable. Completed checkpoints omit that large scratch tree.
set -euo pipefail
operation=${1:?pack or restore}
mode=${2:?stage1-resume, stage1, stage3 or stage4}
source_dir=$(realpath "${3:?Rattle repository directory}")
archive_dir=${4:?checkpoint directory}
here=$(cd "$(dirname "$0")" && pwd)
lock="$here/../toolchain.lock.json"
revision=$(jq -er .upstream.commit "$lock")
lock_hash=$(sha256sum "$lock" | cut -d' ' -f1)
[[ "$(git -C "$source_dir" rev-parse HEAD)" == "$revision" ]]
mkdir -p "$archive_dir"
archive_dir=$(realpath "$archive_dir")
cd "$source_dir/rattle"

case "$mode" in
    stage1-resume|stage1|stage3|stage4) ;;
    *) echo "Unknown checkpoint mode: $mode" >&2; exit 2 ;;
esac

case "$operation" in
    pack)
        # Sources and generated mounts are common to every later stage.
        mapfile -d '' -t paths < <(find build -mindepth 1 -maxdepth 1 \
            ! -name cargo ! -name 'stage[1-5]' -print0 | sort -z)
        paths+=(build/cargo/release/antt)
        case "$mode" in
            stage1-resume) paths+=(build/stage1) ;;
            stage1) paths+=(build/stage1/bootstrap) ;;
            stage3) paths+=(build/stage3/rattle build/cargo/x86_64-unknown-linux-musl/release/image) ;;
            stage4) paths+=(build/stage4 build/cargo/x86_64-unknown-linux-musl/release/image) ;;
        esac
        tar -cf - "${paths[@]}" | zstd -T2 -3 -o "$archive_dir/checkpoint.tar.zst"
        (cd "$archive_dir" && sha256sum checkpoint.tar.zst > SHA256SUMS)
        jq -n --arg revision "$revision" --arg lock_hash "$lock_hash" --arg mode "$mode" \
            '{schema:1, upstream_commit:$revision, lock_sha256:$lock_hash, checkpoint:$mode}' \
            > "$archive_dir/checkpoint.json"
        du -sh "$archive_dir"
        ;;
    restore)
        jq -e --arg revision "$revision" --arg lock_hash "$lock_hash" --arg mode "$mode" \
            '.schema == 1 and .upstream_commit == $revision and .lock_sha256 == $lock_hash and .checkpoint == $mode' \
            "$archive_dir/checkpoint.json" >/dev/null
        (cd "$archive_dir" && sha256sum --check SHA256SUMS)
        # This is a trusted prior job artifact containing only build/ outputs at the pinned source revision.
        zstd -dc "$archive_dir/checkpoint.tar.zst" | tar -xf -
        ;;
    *) echo "Unknown checkpoint action: $operation" >&2; exit 2 ;;
esac
