# Anbani for Rattle

Toolchain qualification for a native Anbani implementation in Rattle. The initial supported target is Linux x86-64-v3.

`toolchain.lock.json` pins the compiler source and its build tools. The `rattle-toolchain` GitHub Actions workflow bootstraps the compiler in stages, compares the two final optimized builds, and checks the compiler on a clean runner with upstream examples and an external Rattle consumer. The stage-one checkpoint can resume the pinned upstream work after a bounded job timeout.

## Development references

Before editing `.rt` or `.antt` files, read the pinned upstream [Rattle skill](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/skills/rattle/SKILL.md), [AnTT skill](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/skills/antt/SKILL.md) and [guide](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/GUIDE.md). The upstream [threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md) defines the assumptions for proof claims.

The checkout script fetches the full pinned Rattle repository, including AnTT and its machine model. On Linux, with a qualified compiler installed at `.rattle-upstream/rattle/build/rattle`, build and run the qualification target from `packages/rattle/qualification`.

```sh
bazel build --define checked=off :qualification
bazel run --define checked=off :qualification
```

The qualification binary is a small proof and build test. Anbani language operations will follow the shared conformance suite.
