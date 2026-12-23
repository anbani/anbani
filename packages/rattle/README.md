# Anbani for Rattle

Native Rattle source library and standalone CLI for Georgian scripts. The initial supported target is Linux x86-64-v3; the capability manifest records the current preview surface.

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

The preview API includes `anbani::classify(&str) -> &'static str`, `anbani::numeric_value(&str) -> Option<u64>`, `anbani::convert`, `anbani::convert_with` and `anbani::interpret`. Numeric overflow returns `None`; conversion returns a typed domain error for unsupported names or undetectable input. The conversion scope includes positional alphabets, the four Georgian bicameral styles and Kartvelian Morse. `anbani::convert::Options` controls sentence, verse and apostrophe capitalization.

## Native CLI

```sh
anbani-rattle --version
anbani-rattle capabilities
anbani-rattle call core.classify 'ანბანი'
anbani-rattle call toolkit.numeric_value 'ჩქ'
anbani-rattle call core.convert 'ანბანი' mkhedruli mtavruli
anbani-rattle call core.interpret 'anbani' mkhedruli
anbani-rattle call morse.encode 'ანბანი' mkhedruli
printf '%s' 'ანბანი' | anbani-rattle call-stdin core.classify
```

The `call` commands produce one JSON result and exit with status 2 on a domain error. The executable accepts valid UTF-8 arguments. The available operations are listed in `support.json`.

## Build and verification

Run inside the Anbani Rattle module on Linux with the qualified compiler and pinned Bazelisk:

```sh
bazel build --define checked=off //anbani:anbani //cli:anbani_rattle
bazel test --define checked=off //...
bazel run //anbani:anbani.dev -- --only PREFIX
```

The development target shows unresolved proof goals. Release builds require the ordinary checked library and whole-program verdict, the proved test harness, shared fixture conformance, a negative proof control, and a fresh external source consumer. The release includes the tested capabilities, source revision, compiler and binary digests, and proof evidence. The upstream [threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md) describes the trusted base and known limitations. The target is intended for research and trusted inputs.
