#!/usr/bin/env python3
"""Exercise the optional native Rattle membership reader against the approved public spell pack."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import random
import struct
import subprocess

from repo_paths import REPO_ROOT


def load(pack: Path, lock: dict):
    for name, expected in lock["files"].items():
        actual = hashlib.sha256((pack / name).read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError(f"spell pack checksum differs: {name}")
    metadata = json.loads((pack / "spellcheck.meta.json").read_text(encoding="utf-8"))
    blob = (pack / "spellcheck.bin").read_bytes()
    magic, version, _, states, edges, root, alphabet_size, _ = struct.unpack_from("<4sHHIIIII", blob)
    alphabet = metadata["alphabet"]
    if (magic, version, states, edges, alphabet_size) != (b"ABSC", 1, lock["states"], lock["edges"], len(alphabet)):
        raise ValueError("spell pack header differs from the pinned schema")
    starts = struct.unpack_from(f"<{states + 1}I", blob, 28)
    finals_start = 28 + 4 * (states + 1)
    symbols_start = finals_start + (states + 7) // 8
    targets_start = symbols_start + edges
    targets = struct.unpack_from(f"<{edges}I", blob, targets_start)
    if len(blob) != targets_start + edges * 4 or starts[0] != 0 or starts[-1] != edges:
        raise ValueError("invalid spell pack dimensions")
    if any(left > right for left, right in zip(starts, starts[1:])):
        raise ValueError("invalid spell pack offsets")
    for state in range(states):
        start, end = starts[state:state + 2]
        if any(targets[edge] >= state for edge in range(start, end)):
            raise ValueError("spell pack is outside the supported topological order")
        symbols = blob[symbols_start + start:symbols_start + end]
        if any(symbol >= len(alphabet) for symbol in symbols) or any(left >= right for left, right in zip(symbols, symbols[1:])):
            raise ValueError("invalid spell pack symbols")
    return blob, alphabet, root, starts, targets, finals_start, symbols_start


def expected_cases(graph):
    blob, alphabet, root, starts, targets, finals, symbols = graph
    index = {char: i for i, char in enumerate(alphabet)}
    def fold(word):
        return "".join(chr(ord(c) - 0xBC0) if 0x1C90 <= ord(c) <= 0x1CBF else c for c in word.strip())
    def final(state):
        return bool(blob[finals + state // 8] & (1 << (state % 8)))
    def contains(word):
        state = root
        for character in fold(word):
            code = index.get(character)
            matching = next((edge for edge in range(starts[state], starts[state+1]) if blob[symbols+edge] == code), None)
            if matching is None:
                return False
            state = targets[matching]
        return final(state)
    cases = ["სახლი", "საქართველო", "წიგნი", "ᲛᲐᲜᲥᲐᲜᲐ", "სახლიიი", "", "english", " ა "]
    if [contains(word) for word in cases[:5]] != [True, True, True, True, False]:
        raise ValueError("published spell pack differs from the existing Rust tests")
    rng = random.Random(42)
    for _ in range(128):
        state = root
        letters = []
        while starts[state] < starts[state+1]:
            if final(state) and rng.randrange(4) == 0:
                break
            edge = rng.randrange(starts[state], starts[state+1])
            letters.append(alphabet[blob[symbols + edge]])
            state = targets[edge]
        word = "".join(letters)
        cases.extend([word, word + "ა", word[:-1], word.upper()])
    return cases, [contains(word) for word in cases]


def run(pack, executable, lock):
    graph = load(pack, lock)
    cases, expected = expected_cases(graph)
    if executable is None:
        print(f"Verified published pack structure and {len(cases)} membership expectations")
        return
    blob, alphabet, *_ = graph
    process = subprocess.run([str(executable.resolve()), "spell-check-pack", "".join(alphabet), *cases],
                             input=blob, capture_output=True, timeout=180, check=True)
    actual = json.loads(process.stdout)
    if actual != {"states": lock["states"], "edges": lock["edges"], "answers": expected}:
        raise ValueError("native membership differs from the pinned pack reference")
    damaged = bytearray(blob)
    damaged[0] = 0
    for bad in (damaged, blob[:-1]):
        rejected = subprocess.run([str(executable.resolve()), "spell-check-pack", "".join(alphabet), "სახლი"],
                                  input=bad, capture_output=True, timeout=60, check=False)
        if rejected.returncode != 2:
            raise ValueError("native spell reader did not reject corrupted pack as a domain error")
    print(f"Rattle spell membership: {len(cases)}/{len(cases)} cases, 2 corruption rejections")
    return {"tag": lock["tag"], "pack_sha256": lock["files"]["spellcheck.bin"],
            "states": lock["states"], "edges": lock["edges"], "membership_cases": len(cases),
            "corruption_rejections": 2}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", type=Path, required=True)
    parser.add_argument("--cli", type=Path)
    args = parser.parse_args()
    lock = json.loads((REPO_ROOT / "packages/rattle/spell-pack.lock.json").read_text())
    run(args.pack, args.cli, lock)


if __name__ == "__main__":
    main()
