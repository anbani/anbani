# Anbani for Rattle

Native Rattle source library and standalone CLI for Georgian scripts. The supported target is Linux x86-64-v3. The capability manifest records the complete shared operation surface.

`toolchain.lock.json` pins the compiler source and its build tools. The `rattle-toolchain` GitHub Actions workflow bootstraps the compiler in stages, compares the two final optimized builds, and checks the compiler on a clean runner with upstream examples and an external Rattle consumer. The stage-one checkpoint can resume the pinned upstream work after a bounded job timeout.

## Development references

Before editing `.rt` or `.antt` files, read the pinned upstream [Rattle skill](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/skills/rattle/SKILL.md), [AnTT skill](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/skills/antt/SKILL.md) and [guide](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/GUIDE.md). The upstream [threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md) defines the assumptions for proof claims.

The checkout script fetches the full pinned Rattle repository, including AnTT and its machine model. On Linux, with a qualified compiler installed at `.rattle-upstream/rattle/build/rattle`, build and run the qualification target from `packages/rattle/qualification` in the repository checkout.

```sh
bazel build --define checked=off :qualification
bazel run --define checked=off :qualification
```

The qualification binary is a small proof and build test. The Anbani package includes native functions, separate AnTT specifications, and fixtures generated from the same canonical data and behavioral contract as the other Anbani implementations.

## Library

The `anbani` Bazel module exports `@anbani//anbani:anbani`. The source archive includes the complete module, proof sources, version and compiler locks, license, canonical-data notice, and an external consumer example. Rattle developers can import the library using overrides in their own root module. With absolute paths to the extracted source module and the pinned upstream Rattle checkout:

```bazel
bazel_dep(name = "anbani")
bazel_dep(name = "rattle")
local_path_override(module_name = "anbani", path = "/path/to/anbani-rattle-source")
local_path_override(module_name = "rattle", path = "/path/to/rattle/rattle")
```

The package's `tools/checkout-upstream.sh`, `tools/restore-compiler.sh`, and `tools/install-bazelisk.sh` scripts fetch and verify the pinned compiler and Bazelisk on Linux. The root module in the Anbani checkout expects the upstream repository at `.rattle-upstream/` in the repository root.

The typed library surface includes script classification, additive numeric values, conversion and interpretation, the Kartvelian Morse codec, NLP contraction/expansion, transliteration, tokenization and cleanup, and character statistics. See the capability manifest for the operations of the particular release.

- `anbani::classify(&str) -> &'static str`, `anbani::numeric_value(&str) -> Option<u64>`
- `anbani::convert(text, source, target)`, `anbani::convert_with(text, source, target, Options)`, `anbani::interpret(text, target)`
- `anbani::morse::{encode, decode, Profile}` (Mkhedruli and Laz Latin)
- `anbani::nlp::{expand, contract, expand_text, contract_text, georgianise, latinise, word_tokenize, sentence_tokenize, paragraph_tokenize, cleanup}`
- `anbani::statistics::{count_normalized, count, frequency, friedman_ratio, friedman}`
- `anbani::letter_numbers::{to_letters, from_letters, roundtrip, Convention}` for the two classic conventions, with validated descending decimal orders

Numeric overflow is represented by `None`; conversion and Morse domain failures have typed errors. Conversion covers the positional and bicameral scripts, with sentence, verse and apostrophe capitalization controls. The normalized count table and Friedman ratio expose exact integer results alongside floating-point statistics.

## Native CLI

```sh
anbani-rattle --version
anbani-rattle capabilities
anbani-rattle call core.classify 'ანბანი'
anbani-rattle call toolkit.numeric_value 'ჩქ'
anbani-rattle call core.convert 'ანბანი' mkhedruli mtavruli
anbani-rattle call core.interpret 'anbani' mkhedruli
anbani-rattle call morse.encode 'ანბანი' mkhedruli
anbani-rattle call nlp.word_tokenize 'გამარჯობა, მსოფლიო!'
anbani-rattle call toolkit.frequency 'აბ ბ'
anbani-rattle call numbers.letters 1846 classic
anbani-rattle call numbers.letters 'ჩყმვ'
printf '%s' 'ანბანი' | anbani-rattle call-stdin core.classify
```

The `call` commands produce one JSON result (including structured arrays and objects) and exit with status 2 on a domain error. `call-stdin` accepts all valid UTF-8 text, including embedded NULs and newlines. Conversion accepts `--verse` and `--no-verse` plus the sentence/apostrophe capitalization controls. Morse accepts an optional `mkhedruli` or `laz_latin` profile, and georgianisation accepts `fast`, `balanced` or `accurate`. The available operations are listed in `support.json`.

## Build and verification

Run inside the Anbani Rattle module on Linux with the qualified compiler and pinned Bazelisk:

```sh
bazel build --define checked=off //anbani:anbani //cli:anbani_rattle
bazel test --define checked=off //...
bazel run //anbani:anbani.dev -- --only PREFIX
```

The development target shows unresolved proof goals. The separate extended-suite manifest records Rust-only and art fixture coverage. When letter numerals are included, the release check compares all 39,998 value/convention pairs against the Rust reference stream at the exact tagged source revision, and requires the same result from the archived CLI. Release builds require the ordinary checked library and whole-program verdict, the proved test harness, shared fixture conformance, a negative proof control, and a fresh external source consumer. The release includes the tested capabilities, source revision, compiler and binary digests, and proof evidence. The upstream [threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md) describes the trusted base and known limitations. The target is intended for research and trusted inputs.
