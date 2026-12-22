#!/usr/bin/env bash
# The upstream bootstrap.sh schedule, split at stage boundaries for bounded CI jobs.
# shellcheck disable=SC2154 # musl and image are set by the pinned upstream steps.sh.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
lock="$here/../toolchain.lock.json"
source_dir=$(realpath "${1:?usage: bootstrap-toolchain.sh SOURCE_DIRECTORY STAGE}")
stage=${2:?stage is required}
revision=$(jq -er .upstream.commit "$lock")
[[ $(uname -s) == Linux && $(uname -m) == x86_64 ]]
grep -qw avx2 /proc/cpuinfo
[[ "$(git -C "$source_dir" rev-parse HEAD)" == "$revision" ]]
git -C "$source_dir" diff --exit-code HEAD --
cd "$source_dir/rattle"
# shellcheck source=/dev/null
source bootstrap/steps.sh
export ANTT_CACHE_DIR="$PWD/build/stage1/antt-cache"
export JOBS=${JOBS:-2} CARGO_BUILD_JOBS=${CARGO_BUILD_JOBS:-2}

require_stage() {
    [[ -f "build/.anbani-stage$1" ]] && [[ "$(cat "build/.anbani-stage$1")" == "$revision" ]]
}
mark_stage() {
    printf '%s\n' "$revision" > "build/.anbani-stage$1"
}

case "$stage" in
    0)
        if require_stage 0; then exit 0; fi
        mkdir -p build/stage{1..5}
        (cd ../antt && rustup target add "$(jq -er .rust_target "$lock")")
        echo 'Stage 0'
        build_antt
        generate_sources
        bootstrap/mounts/generate.sh
        mark_stage 0
        ;;
    1)
        require_stage 0
        if require_stage 1; then exit 0; fi
        echo 'Stage 1'
        compile_with_antt build/stage1/bootstrap
        test -x build/stage1/bootstrap
        mark_stage 1
        ;;
    2)
        require_stage 1
        mkdir -p build/stage2
        (cd ../antt && rustup target add "$musl" && cargo fetch --locked --target "$musl")
        echo 'Stage 2'
        compile_with_prover build/stage1/bootstrap build/stage2
        build_image
        link build/stage1/bootstrap build/stage2 rattle --image "$image"
        mark_stage 2
        ;;
    3)
        require_stage 2
        mkdir -p build/stage3
        echo 'Stage 3'
        optimize build/stage2/rattle build/stage3
        link build/stage2/rattle build/stage3 rattle --image "$image"
        mark_stage 3
        ;;
    4|5)
        require_stage "$((stage - 1))"
        mkdir -p "build/stage$stage"
        previous=$((stage - 1))
        echo "Stage $stage"
        optimize "build/stage$previous/rattle" "build/stage$stage" -O3 --profile compiler/cli/rattle/profile.txt
        link "build/stage$previous/rattle" "build/stage$stage" rattle --image "$image"
        mark_stage "$stage"
        if [[ "$stage" == 5 ]]; then
            diff --recursive --brief build/stage4 build/stage5
            install build/stage5/rattle build/rattle
            echo 'Stages 4 and 5 are byte-identical.'
            sha256sum build/rattle
        fi
        ;;
    *) echo "Unknown stage: $stage" >&2; exit 2 ;;
esac
