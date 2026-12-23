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

The typed library surface includes script classification, additive numeric values, conversion and interpretation, Kartvelian Morse, NLP, statistics, and advanced Georgian tools. See the capability manifest and proof report for the operations verified in the particular release.

- `anbani::classify(&str) -> &'static str`, `anbani::numeric_value(&str) -> Option<u64>`
- `anbani::convert(text, source, target)`, `anbani::convert_with(text, source, target, Options)`, `anbani::interpret(text, target)`
- `anbani::morse::{encode, decode, Profile}` (Mkhedruli and Laz Latin)
- `anbani::nlp::{expand, contract, expand_text, contract_text, georgianise, latinise, word_tokenize, sentence_tokenize, paragraph_tokenize, cleanup}`
- `anbani::statistics::{count_normalized, count, frequency, friedman_ratio, friedman}`
- `anbani::letter_numbers::{to_letters, from_letters, roundtrip, Convention}` for the two classic conventions, with validated descending decimal orders
- `anbani::numbers` for cardinal and ordinal words, fractions, decimal words, dates, money, Roman numerals and Koronikon
- `anbani::normalize::{normalize, Profile}` for clean, search and modern profiles
- `anbani::legacy::{decode, decode_bytes, relayout, decode_auto, detect, Encoding, Layout}` for seven legacy encodings and three keyboard layout repairs
- `anbani::phon::{syllables, syllabify, hyphenate, hyphen_breaks, ipa, ssml, harmonic, Hyphenation, Ipa}` for Georgian phonology
- `anbani::morph::{decline, oblique_candidates, segment, analyze, conjugate, NounOptions, Stem}` for noun declension and curated verb paradigms
- `anbani::lorem::Lorem` for repeatable seeded text and names
- `anbani::art::{font, render, alphabet, FONTS}`, `art::colour` and `art::homoglyph` for TextArt and its color and glyph metadata
- `anbani::spell::Dawg::{from_bytes, contains, check}` for the optional licensed spell pack

Numeric overflow is represented by `None`; conversion and Morse domain failures have typed errors. Conversion covers the positional and bicameral scripts, with sentence, verse and apostrophe capitalization controls. The normalized count table and Friedman ratio expose exact integer results alongside floating-point statistics.

## Advanced inputs and verification

The shared suite, Rust extended suite and TextArt suite are tracked separately in `support.json` and the generated proof report. The semantic theorems listed below apply to their stated native models. Every included capability also passes the checked library and executable builds and its declared fixtures.

| Capability | Supported input domain | Proof and fixture scope |
| --- | --- | --- |
| Letter numerals | Integers 1–19,999, classic and classic-u; four Georgian scripts on input, with surrounding whitespace and descending decimal orders | Encoder and decoder models and round-trip over every value; 39,998 differential pairs |
| Cardinal, ordinal and fractional numbers | Signed integers through ±999,999,999,999,999,999; decimal text and supported positive denominators | Typed encoding models and extended fixtures, including rejected inputs |
| Dates, money, Roman and Koronikon | Gregorian years 1–9999, existing dates; signed tetri amounts in the represented range; Roman 1–3999; Koronikon cycles representing AD years 1–9999 | Gregorian validation and arithmetic, ordinal/Roman/cardinal encoding and extended fixtures |
| Normalization | Valid UTF-8 with the clean, search or modern profile | Explicit scalar transformations and extended fixtures |
| Legacy decoding and keyboard layout | Seven named code pages and font encodings; three named keyboard mappings; valid UTF-8 or explicit bytes | Canonical explicit mapping contracts; automatic detection checked against extended fixtures |
| Phonology | Georgian and mixed valid UTF-8, configured hyphenation and IPA profiles | Canonical letter folding and nucleus contracts; syllable, hyphenation, IPA and SSML extended fixtures |
| Morphology | Georgian noun forms, configurable stems and the curated verb paradigms | Checked execution and extended declension, segmentation, analysis and conjugation fixtures |
| Lorem | Unsigned 64-bit seeds, finite requested counts and optional word list | Checked execution and repeatable output fixtures against the reference generator |
| TextArt | Valid UTF-8, bundled font keys or titles, four alphabet metadata views and supported palette, gradient and homoglyph options | Sample Style scalar-separator contract, extended metadata/color fixtures and complete art rendering fixture suite |
| Spell pack | Verified published ABSC schema-1 data and its corresponding alphabet | Checked parser and membership traversal, little-endian word contract, 520 independent membership checks and malformed-pack rejection |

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
anbani-rattle call phon.syllables 'სიტყვა'
anbani-rattle call morph.decline 'ანა' --proper
anbani-rattle call art.render 'ანბანი' 'Anbani Braille'
printf '%s' 'ანბანი' | anbani-rattle call-stdin core.classify
# With the verified optional spell-pack assets:
anbani-rattle spell-check-pack "$(jq -r '.alphabet | join("")' spellcheck.meta.json)" სახლი ანბანი < spellcheck.bin
```

The `call` commands produce one JSON result (including structured arrays and objects) and exit with status 2 on a domain error. `call-stdin` accepts all valid UTF-8 text, including embedded NULs and newlines. Conversion accepts `--verse` and `--no-verse` plus the sentence/apostrophe capitalization controls. Morse accepts an optional `mkhedruli` or `laz_latin` profile, and georgianisation accepts `fast`, `balanced` or `accurate`. Noun declension accepts explicit `--proper`, `--plural`, `--archaic` switches, their `--no-*` counterparts and `--stem=auto|whole|<oblique>`. For `art.render`, the text is the first CLI argument (or stdin) and the font key or title is the second. `art.html` accepts `--no-gradient` or `--gradient=<colors>`. The available operations are listed in `support.json`.

## Build and verification

Run inside the Anbani Rattle module on Linux with the qualified compiler and pinned Bazelisk:

```sh
bazel build --define checked=off //anbani:anbani //cli:anbani_rattle
bazel test --define checked=off //...
bazel run //anbani:anbani.dev -- --only PREFIX
```

The development target shows unresolved proof goals. The support manifest records separate shared, extended Rust and TextArt suite coverage. The optional spell pack membership reader works on the published ABSC schema-1 pack `spell-ka-licensed-13fcea52fb01` with its strict smaller-target topological order. The separate `spell-pack.lock.json` identifies the approved assets. Verify them before passing the binary and metadata alphabet to `spell-check-pack`; the optional pack is distributed independently under its own source notices. `packages/py/tools/rattle_spell_conformance.py --pack <directory> --cli <executable>` checks the pinned pack and exercises native membership and malformed-input rejection. When letter numerals are included, the release check compares all 39,998 value/convention pairs against the Rust reference stream at the exact tagged source revision, and requires the same result from the archived CLI. Release builds require the ordinary checked library and whole-program verdict, the proved test harness, shared fixture conformance, a negative proof control, and a fresh external source consumer. The release includes the tested capabilities, source revision, compiler and binary digests, and proof evidence. The upstream [threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md) describes the trusted base and known limitations. The target is intended for research and trusted inputs.
