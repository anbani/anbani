# Changelog

Per-package history before 4.0 is in each package's README.

## 4.0.1 (anbani JS, Python) · 4.0.3 (Anbani Rattle)

- The script that pairs Asomtavruli capitals with Mtavruli is called დეკორატიული. The earlier name სასათაურე and the id
  `sasataure` keep working. Python accepts both Georgian names for the first time.
- JavaScript: names take capitals in the two-case scripts. `capitals.open(bytes)` opens the separate name pack (release
  `names-ka-a78ad0f048e0`), `convert(text, from, to, { names })` uses it. Without a pack nothing changes.
- JavaScript: `convert(text, from, to, { marks: false })` leaves an apostrophe after a letter alone instead of reading it
  as a capital mark.
- Python: the package metadata names the licence GPL-3.0-or-later.
- Rattle: the TextArt fonts of 1.10.0 to 1.11.0. Version 4.0.2 was tagged but never released; 4.0.3 is the same library.

## 1.12.0 (anbani-textart)

- Anbani Aivani, Louver and StarChart bring the collection to 36 styles. Gemini Helium drew the three fonts
  with art direction and selection by Giorgi Gachechiladze.
- Each font covers all 33 Georgian letters in Mkhedruli and Asomtavruli, Latin A–Z, digits and punctuation.

## 1.11.0 (anbani-textart)

- Seven new block fonts bring the collection to 33 styles. GPT-6.3 Astra drew Anbani Kilim, Niello, Murmuration,
  Orca, Palace, Slipstream and Via with art direction and selection by Giorgi Gachechiladze.
- Each font covers all 33 Georgian letters in Mkhedruli and Asomtavruli, Latin A–Z, digits and punctuation.

## 1.10.1 (anbani-textart)

- Anbani Chrdili: the Asomtavruli letter Ⴛ has its right arm and leg. Only that letter changed. The Rust core and
  Rattle's generated fonts carry the fix; they reach users with their next releases.

## 1.10.0 (anbani-textart)

- Five new fonts: Anbani Chukurtma, Frond, Conveyor and Skybridge (block) and Anbani Afterglow (line). Claude Opus 5.6
  drew them in the textart-forge benchmark; Giorgi Gachechiladze art-directed and picked them, and each font credits
  both in `author.name`. The Rust core (`anbani-core` art) carries them too.
- Rattle's generated fonts include them; they reach users with the next Rattle release.

## 4.0.1 (Anbani Rattle)

- Advanced Georgian tools for cardinal, ordinal and letter numerals, dates, money, Roman numerals, normalization, legacy encodings, phonology, morphology, lorem and TextArt.
- Separate Rust-extended and TextArt conformance reports, an exhaustive letter-numeral comparison and a checked optional membership reader for the published licensed spell pack.

## 4.0.0 (Anbani Rattle)

- Native Rattle source module and Linux x86-64-v3 CLI with a pinned upstream compiler, AnTT specifications and checked builds.
- Complete shared contract coverage (124 vectors across all 19 operations), independent downloaded-source consumer verification and proof/checksum reports in the GitHub release.

## 1.9.0 (anbani-textart)

- Nine new block fonts: Anbani Scene, Stipple, Wireframe, Burin, Cloison, Footlights, Backslash, Sundial and
  Chrdili. AI models drew them in the textart-forge benchmark; Giorgi Gachechiladze art-directed and picked them.
  Each font credits both in `author.name` (for example `Giorgi Gachechiladze & GPT-6.2 Astra`). The Rust core
  (`anbani-core` art) carries them too.

## 4.0.0 (anbani JS, Python, Rust) · 1.8.1 (anbani-textart)

- One repository for the Georgian alphabet libraries: `packages/js`, `packages/py` and `packages/rs`, with shared
  data and test vectors in `common`. Each package still builds, tests and installs on its own.
- anbani.js, anbani.py and anbani.rs share MAJOR.MINOR from now on: a 4.0.x of any of them has the same features and
  passes the same vectors in `common/spec/golden.json`. PATCH moves per language. TextArt keeps its own line.
- Kartvelian Morse (`kartvelian_morse`) in all three languages, generated from one layout.
- Bicameral capitalisation: the stop of a known abbreviation (`ქ.`, `გვ.`, `ე. წ.`, …) no longer starts a sentence,
  except `ა.შ.` and `სხვ.`; a dialogue line opening with a dash starts one; opt-in `verse` capitalises every line
  (`convert(..., { verse: true })`, `verse=True`, `anbani convert --verse`, 4th call argument `{"verse": true}`).
- Python packaging moves to PEP 621 and the standard-library JSON parser (the hjson dependency is gone).
- Opt-in Rust bindings as separate packages: `anbani-rs` (Python), `@anbani/native` (Node), `@anbani/wasm`
  (WebAssembly) and a C ABI.
- Generated data, fixtures, licences and NOTICE files are checked in per package, with provenance in
  `common/data/manifest.json` and [SOURCES.md](SOURCES.md).
