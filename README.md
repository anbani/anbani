# Anbani · ანბანი

**Georgian alphabet and language toolkit for JavaScript, Python, Rust and Rattle.**

[![CI](https://github.com/anbani/anbani/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/anbani/anbani/actions/workflows/ci.yml) [![npm: anbani](https://img.shields.io/npm/v/anbani?logo=npm&label=JavaScript&color=CB3837)](https://www.npmjs.com/package/anbani) [![PyPI: anbani](https://img.shields.io/pypi/v/anbani?logo=pypi&label=Python&color=3775A9)](https://pypi.org/project/anbani/) [![crates.io: anbani-cli](https://img.shields.io/crates/v/anbani-cli?logo=rust&label=Rust%20CLI&color=CE422B)](https://crates.io/crates/anbani-cli) [![npm: TextArt](https://img.shields.io/npm/v/anbani-textart?logo=npm&label=TextArt&color=CB3837)](https://www.npmjs.com/package/anbani-textart) [![GPL-3.0 family](https://img.shields.io/badge/license-GPLv3-5b6770)](#licences)

Convert between Georgian scripts, transliterate, analyse text and create TextArt. Explore the tools in your browser at [anbani.ge](https://anbani.ge).

![Anbani TUI demo showing live script conversion, character inspection, the Georgian alphabet, number readings and TextArt.](common/docs/assets/anbani-tui.gif)

Recorded with the Anbani 4.0.0 Rust CLI.

## Quickstart

### Terminal & Rust CLI

```sh
cargo install anbani-cli --locked
anbani tui "ანბანი"
```

Compare scripts and transliteration schemes side by side, inspect characters, explore Georgian numbers and switch between TextArt fonts. Use `1`–`8` to change tabs, `i` to edit the input, `:` for the command palette and `?` for help.

The CLI also works with shell pipelines and structured output:

```sh
anbani convert "ანბანი" -f mkhedruli -t asomtavruli
# ႠႬႡႠႬႨ

anbani --json inspect "ანბანი"
```

### JavaScript

```sh
npm install anbani
```

```js
import anbani from "anbani";

console.log(anbani.core.convert("ანბანი", "mkhedruli", "asomtavruli"));
// ႠႬႡႠႬႨ
```

### Python

```sh
python -m pip install anbani
```

```python
from anbani.core.converter import convert

print(convert("ანბანი", "mkhedruli", "asomtavruli"))
# ႠႬႡႠႬႨ
```

### Rust library

```sh
cargo add anbani-core
```

```rust
fn main() {
    let text = anbani_core::convert("ანბანი", "mkhedruli", "asomtavruli")
        .expect("valid script conversion");
    println!("{text}"); // ႠႬႡႠႬႨ
}
```

### Rattle library and CLI

The native Rattle library and Linux x86-64-v3 executable are available from [GitHub Releases](https://github.com/anbani/anbani/releases/tag/rattle-v4.0.1). Download the CLI archive, verify it against the release's `SHA256SUMS`, and extract it:

```sh
sha256sum --ignore-missing -c SHA256SUMS
tar -xzf anbani-rattle-v4.0.1-x86_64-v3-linux.tar.gz
./anbani-rattle-v4.0.1/anbani-rattle call core.convert "ანბანი" mkhedruli asomtavruli
# "ႠႬႡႠႬႨ"
```

The [Rattle package guide](packages/rattle) explains how to import the downloadable Bazel source module, use the pinned compiler and inspect the AnTT proof report.

### TextArt

Render Georgian letters using expressive terminal-friendly fonts.

```sh
npx anbani-textart "ანბანი" "Anbani Block Small"
```

[Try TextArt in your browser](https://anbani.ge/textart).

## What you can do

- **Convert and transliterate.** Mkhedruli (ქართული), Mtavruli (ᲥᲐᲠᲗᲣᲚᲘ), Asomtavruli (ႵႠႰႧႳႪႨ), Nuskhuri (ⴕⴀⴐⴇⴓⴊⴈ), bicameral styles and romanisation schemes.
- **Process Georgian text.** Latin-to-Georgian typing, contraction expansion, tokenisation, script detection, letter numerals, text statistics and synthetic lorem ipsum.
- **Explore the expanded Rust toolkit.** Unicode inspection, normalisation, legacy encodings, number words, phonology, morphology, spellchecking with optional word packs, and an MCP server.
- **Make TextArt.** Generate Georgian block-letter art in the terminal, on the web or from a library.

The JavaScript and Python packages are pure implementations with no required native dependencies. The Rust core has no dependencies and supports `no_std` with `alloc`. Shared [test vectors](common/spec/golden.json) keep common language behaviours aligned across the implementations.

## Packages

| Published package | Install | Documentation |
|---|---|---|
| [JavaScript · `anbani`](https://www.npmjs.com/package/anbani) | `npm install anbani` | [JavaScript API](packages/js/anbani) |
| [Python · `anbani`](https://pypi.org/project/anbani/) | `python -m pip install anbani` | [Python API](packages/py/anbani) |
| [TextArt · `anbani-textart`](https://www.npmjs.com/package/anbani-textart) | `npm install anbani-textart` | [TextArt API](packages/js/textart) |
| [Rust core · `anbani-core`](https://crates.io/crates/anbani-core) | `cargo add anbani-core` | [Rust workspace](packages/rs) |
| [Rust CLI · `anbani-cli`](https://crates.io/crates/anbani-cli) | `cargo install anbani-cli --locked` | [CLI commands](packages/rs#cli) |
| [Rattle · `anbani-rattle`](https://github.com/anbani/anbani/releases/tag/rattle-v4.0.1) | GitHub release source and Linux CLI archives | [Rattle API and build guide](packages/rattle) |

Other published Rust crates are [`anbani-api`](https://crates.io/crates/anbani-api), [`anbani-spell`](https://crates.io/crates/anbani-spell), [`anbani-tui`](https://crates.io/crates/anbani-tui) and [`anbani-mcp`](https://crates.io/crates/anbani-mcp).

Additional Rust bindings are available as source packages: [Python](packages/py/anbani-rs), [Node](packages/js/native), [WebAssembly](packages/js/wasm) and the [C ABI](packages/rs/crates/anbani-cabi). Registry publishing for the Python, Node and WebAssembly bindings is pending.

## Development

The monorepo keeps JavaScript, Python, Rust and Rattle in `packages/`. Canonical data, shared test vectors and documentation live in [`common/`](common).

The shared development checks use Python 3.12+, Node and the Rust toolchain pinned in [`packages/rs/rust-toolchain.toml`](packages/rs/rust-toolchain.toml). The [Rattle build guide](packages/rattle#build-and-verification) specifies its separate pinned compiler and Bazel toolchain.

```sh
npm --prefix packages/js ci
python3.12 -m venv packages/py/.venv && . packages/py/.venv/bin/activate
python -m pip install build maturin==1.16.0 -e 'packages/py/anbani[pdf,dev]'
make -f .github/Makefile check
```

`python packages/py/tools/gen.py` regenerates package-local data from `common/data`. Use `--check` to verify the generated data.

[Changelog](common/docs/CHANGELOG.md) · [Data sources](common/docs/SOURCES.md) · [Report an issue](https://github.com/anbani/anbani/issues)

## Licences

JavaScript `anbani` is GPL-3.0-only. Python, Rust and TextArt use GPL-3.0-or-later in the current source. Rattle distributions include the Anbani GPL-3.0 license and upstream Rattle runtime notices. Third-party data retains its own licences. See [LICENSE](LICENSE), [SOURCES.md](common/docs/SOURCES.md) and each package's NOTICE.
