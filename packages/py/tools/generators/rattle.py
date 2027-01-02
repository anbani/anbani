"""Generate Rattle scalar tables from the shared canonical script data."""
from __future__ import annotations

from pathlib import Path
import re
import json

from . import morse, legacy, hyphenation, morphology, art

from .tables import SCRIPT_KEYS, SOURCES, _letters, _rows, ambigram_pairs, contraction_maps, rs_str

OUT = Path("packages/rattle/anbani/src/generated/letters.rt")
SPECS_OUT = Path("packages/rattle/anbani/specs/Letters.antt")
ALPHABET_OUT = Path("packages/rattle/anbani/src/generated/alphabet.rt")
ALPHABET_SPEC_OUT = Path("packages/rattle/anbani/specs/AlphabetData.antt")
MORSE_OUT = Path("packages/rattle/anbani/src/generated/morse.rt")
MORSE_SPEC_OUT = Path("packages/rattle/anbani/specs/MorseData.antt")
ABBREVIATIONS = Path("common/data/nlp/georgian_contractions.csv")
ABBREVIATIONS_OUT = Path("packages/rattle/anbani/src/generated/abbreviations.rt")
ABBREVIATIONS_SPEC_OUT = Path("packages/rattle/anbani/specs/Abbreviations.antt")
NAMES_OUT = Path("packages/rattle/anbani/src/generated/names.rt")
NAMES_SPEC_OUT = Path("packages/rattle/anbani/specs/NamesData.antt")
CONTRACTIONS_OUT = Path("packages/rattle/anbani/src/generated/contractions.rt")
CONTRACTIONS_SPEC_OUT = Path("packages/rattle/anbani/specs/ContractionsData.antt")
NGRAMS_OUT = Path("packages/rattle/anbani/src/generated/ngrams.rt")
NGRAM_CHUNKS_OUT = Path("packages/rattle/anbani/ngram_chunks")
NGRAM_DEPS_OUT = Path("packages/rattle/anbani/ngram_deps.bzl")
NGRAM_CHUNK_SIZE = 2048
FONT_CHUNKS_OUT = Path("packages/rattle/anbani/font_chunks")
FONT_DEPS_OUT = Path("packages/rattle/anbani/font_deps.bzl")
# The proof of one crate holds all its glyphs in memory (about 0.3 GB a font), so the fonts are checked in small groups.
FONTS_PER_CHUNK = 3
LETTER_NUMBERS_OUT = Path("packages/rattle/anbani/src/generated/letter_numbers.rt")
LETTER_NUMBERS_SPEC_OUT = Path("packages/rattle/anbani/specs/LetterNumbersData.antt")
NUMBERS_SPEC_OUT = Path("packages/rattle/anbani/specs/NumbersData.antt")
LEGACY_OUT = Path("packages/rattle/anbani/src/generated/legacy.rt")
LEGACY_SPEC_OUT = Path("packages/rattle/anbani/specs/LegacyData.antt")
NGRAM_SOURCES = (Path("common/data/nlp/ambigram_nc5_len7.csv"), Path("common/data/nlp/ambigram_nc1_len10.csv"))
ALIASES = (
    ("მხედრული", "mkhedruli"), ("ასომთავრული", "asomtavruli"), ("ნუსხური", "nuskhuri"),
    ("მთავრული", "mtavruli"), ("ხუცური", "khutsuri"), ("შანიძისეული", "shanidziseuli"),
    ("ტფილელისეული", "tfileliseuli"), ("დეკორატიული", "sasataure"), ("სასათაურე", "sasataure"),
    ("ჰომოგლიფი", "homoglyph"),
    ("ბრაილი", "braille"), ("ფონეტიკური", "phonetic"), ("ლათინური", "qwerty"),
    ("კირილიცა", "cyrillic"), ("ბერძნული", "greek"), ("სომხური", "armenian"),
    ("ნაციონალური", "national"), ("გამარტივებული", "national_simplified"), ("ქვერთი", "qwerty"),
    ("ზოგადი", "common"), ("ტრანსკრიფცია", "common"), ("ისო", "iso_9984"), ("ბგნ", "bgn"),
    ("anbanismtavruli", "sasataure"), ("latin", "qwerty"),
)
BICAMERAL = (
    ("sasataure", "asomtavruli", "mtavruli"), ("tfileliseuli", "mtavruli", "mkhedruli"),
    ("shanidziseuli", "asomtavruli", "mkhedruli"), ("khutsuri", "asomtavruli", "nuskhuri"),
)
VERSIONED_TARGETS = (
    ("national:2002", "national"), ("national_simplified:2002", "national_simplified"),
    ("iso_9984:1996", "iso_9984"), ("bgn_pcgn:1981", "bgn"), ("bgn:1981", "bgn"),
)
SENTENCE_FINAL = ("ა.შ.", "ა. შ.", "სხვ.")
CLASSIFICATION = ("mkhedruli", "mtavruli", "asomtavruli", "nuskhuri", "latin", "cyrillic", "braille")
NUMERAL_SCRIPTS = ("mkhedruli", "mtavruli", "asomtavruli", "nuskhuri")


def character_ranges(pattern: str) -> list[tuple[int, int]]:
    """Read the literal ranges and singletons of the canonical character classes."""
    if not pattern.startswith("[") or not pattern.endswith("]") or any(c in pattern[1:-1] for c in "\\[^]"):
        raise ValueError(f"unsupported Rattle character class: {pattern!r}")
    characters = pattern[1:-1]
    ranges = []
    index = 0
    while index < len(characters):
        first = characters[index]
        if first == "-":
            raise ValueError(f"unsupported Rattle character class: {pattern!r}")
        if index + 1 < len(characters) and characters[index + 1] == "-":
            if index + 2 == len(characters):
                raise ValueError(f"incomplete Rattle character range: {pattern!r}")
            last = characters[index + 2]
            if last == "-" or ord(first) > ord(last):
                raise ValueError(f"invalid Rattle character range: {pattern!r}")
            ranges.append((ord(first), ord(last)))
            index += 3
        else:
            ranges.append((ord(first), ord(first)))
            index += 1
    return ranges


def numeral_table(alphabets: dict[str, list[str]]) -> list[tuple[int, int]]:
    values: dict[int, int] = {}
    for script in NUMERAL_SCRIPTS:
        for character, numeral in zip(alphabets[script], alphabets["numeric"]):
            if character and numeral.isdigit():
                if len(character) != 1:
                    raise ValueError(f"Rattle numeral is not a Unicode scalar: {character!r}")
                values.setdefault(ord(character), int(numeral))
    return sorted(values.items())


def array(name: str, pairs: list[tuple[int, int]]) -> list[str]:
    return [
        f"pub const {name}: [(u32, u32); {len(pairs)}] = [",
        *(f"    ({first}, {second})," for first, second in pairs),
        "];",
        "",
    ]


def spec_array(name: str, pairs: list[tuple[int, int]]) -> list[str]:
    values = ", ".join(f"({first}, {second})" for first, second in pairs)
    return [f"abbrev pub {name} : List (ℕ × ℕ)", f"{name} = [ {values} ]", ""]


def source_index(alphabets: dict[str, list[str]]) -> list[tuple[int, int, int]]:
    rows = []
    for source in SOURCES:
        index = SCRIPT_KEYS.index(source)
        first: dict[int, int] = {}
        for position, character in enumerate(alphabets[source]):
            if len(character) == 1:
                first.setdefault(ord(character), position)
        rows.extend((index, code, position) for code, position in sorted(first.items()))
    return rows


def bytes_list(text: str) -> str:
    if not text:
        return "[]"
    return "[ " + ", ".join(str(byte) for byte in text.encode("utf-8")) + " ]"


def alphabet_files(alphabets: dict[str, list[str]]) -> dict[Path, bytes]:
    width = len(alphabets["mkhedruli"])
    rows = source_index(alphabets)
    runtime = [
        "//! Positional alphabet data with canonical first-occurrence source indices.",
        "// GENERATED by packages/py/tools/gen.py from common/data/scripts/letters.json. Do not edit.",
        "",
        f"pub const WIDTH: usize = {width};",
        f"pub const KEYS: [&str; {len(SCRIPT_KEYS)}] = [",
        *(f"    {rs_str(key)}," for key in SCRIPT_KEYS),
        "];",
        "",
        f"pub const TABLES: [[&str; WIDTH]; {len(SCRIPT_KEYS)}] = [",
    ]
    for key in SCRIPT_KEYS:
        runtime.extend([f"    // {key}", "    [" + ", ".join(rs_str(value) for value in alphabets[key]) + "],"])
    runtime.extend(["];", "", f"pub const SOURCE_INDEX: [(usize, u32, usize); {len(rows)}] = ["])
    runtime.extend(f"    ({source}, {scalar}, {index})," for source, scalar, index in rows)
    runtime.extend(["];", ""])
    specifications = [
        "-- GENERATED by packages/py/tools/gen.py from common/data/scripts/letters.json. Do not edit.",
        "from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌",
        "",
        "abbrev pub keys : List (List ℕ)",
        "keys = [ " + ", ".join(bytes_list(key) for key in SCRIPT_KEYS) + " ]",
        "",
        "abbrev pub tables : List (List (List ℕ))",
        "tables = [",
    ]
    for key in SCRIPT_KEYS:
        specifications.append("    [ " + ", ".join(bytes_list(value) for value in alphabets[key]) + " ],")
    # AnTT list syntax accepts commas between entries, without a trailing comma.
    specifications[-1] = specifications[-1].removesuffix(",")
    specifications.extend(["]", "", "abbrev pub source_index : List (ℕ × ℕ × ℕ)", "source_index = ["])
    specifications.extend(f"    ({source}, {scalar}, {index})," for source, scalar, index in rows)
    specifications[-1] = specifications[-1].removesuffix(",")
    specifications.extend(["]", ""])
    return {
        ALPHABET_OUT: "\n".join(runtime).encode("utf-8"),
        ALPHABET_SPEC_OUT: "\n".join(specifications).encode("utf-8"),
    }


def morse_files(data: dict) -> dict[Path, bytes]:
    direct = list(morse._direct(data).items())
    aliases = morse.laz_matches(data)
    reverse = dict((char, spelling) for spelling, char in data["laz_latin_profile"]["latin_to_mkhedruli"].items())
    escape = data["unicode_escape"]["token"]
    word = data["text_serialization"]["word_separator_token"]
    digits = [data["digits"][digit] for digit in "0123456789"]
    runtime = [
        "//! Canonical Kartvelian Morse code and Laz Latin spellings.",
        f"// GENERATED by packages/py/tools/gen.py from {morse.SOURCE}. Do not edit.",
        "",
        f"pub const ESCAPE: &str = {rs_str(escape)};",
        f"pub const WORD: &str = {rs_str(word)};",
        "pub const DIGITS: [&str; 10] = [" + ", ".join(rs_str(digit) for digit in digits) + "];",
        "",
        f"pub const DIRECT: [(char, &str); {len(direct)}] = [",
        *(f"    ({morse.rs_char(char)}, {rs_str(token)})," for char, token in direct),
        "];",
        f"pub const LAZ: [(&str, char); {len(aliases)}] = [",
        *(f"    ({morse.rs_str(spelling)}, {morse.rs_char(char)})," for spelling, char in aliases),
        "];",
        f"pub const LAZ_REVERSE: [(char, &str); {len(reverse)}] = [",
        *(f"    ({morse.rs_char(char)}, {morse.rs_str(spelling)})," for char, spelling in reverse.items()),
        "];", "",
    ]
    specifications = [
        f"-- GENERATED by packages/py/tools/gen.py from {morse.SOURCE}. Do not edit.",
        "from RattleGenerated.Prelude use List, ℕ, [], ◌∷◌",
        "",
        "abbrev pub escape : List ℕ",
        "escape = " + bytes_list(escape),
        "abbrev pub word : List ℕ",
        "word = " + bytes_list(word),
        "abbrev pub digits : List (List ℕ)",
        "digits = [ " + ", ".join(bytes_list(digit) for digit in digits) + " ]",
        "",
        "abbrev pub direct : List (ℕ × List ℕ)",
        "direct = [",
        ",\n".join(f"    ({ord(char)}, {bytes_list(token)})" for char, token in direct),
        "]", "",
        "abbrev pub laz : List (List ℕ × ℕ)",
        "laz = [",
        ",\n".join(f"    ({bytes_list(spelling)}, {ord(char)})" for spelling, char in aliases),
        "]", "",
        "abbrev pub laz_reverse : List (ℕ × List ℕ)",
        "laz_reverse = [",
        ",\n".join(f"    ({ord(char)}, {bytes_list(spelling)})" for char, spelling in reverse.items()),
        "]", "",
    ]
    return {
        MORSE_OUT: "\n".join(runtime).encode("utf-8"),
        MORSE_SPEC_OUT: "\n".join(specifications).encode("utf-8"),
    }


def abbreviation_keys(rows: list[dict[str, str]]) -> list[tuple[str, bool]]:
    keys = dict.fromkeys(row["CONTRACTION"] for row in rows if "." in row["CONTRACTION"])
    return [(key, key in SENTENCE_FINAL) for key in keys]


def abbreviation_files(rows: list[dict[str, str]]) -> dict[Path, bytes]:
    keys = abbreviation_keys(rows)
    runtime = [
        "//! Contractions containing full stops, in canonical CSV order.",
        f"// GENERATED by packages/py/tools/gen.py from {ABBREVIATIONS}. Do not edit.",
        "",
        f"pub const ABBREVIATIONS: [(&str, bool); {len(keys)}] = [",
        *(f"    ({rs_str(key)}, {str(final).lower()})," for key, final in keys),
        "];", "",
    ]
    specifications = [
        f"-- GENERATED by packages/py/tools/gen.py from {ABBREVIATIONS}. Do not edit.",
        "from RattleGenerated.Prelude use List, ℕ, Bool, false, true, [], ◌∷◌",
        "",
        "abbrev pub abbreviations : List (List ℕ × Bool)",
        "abbreviations = [",
        ",\n".join(f"    ({bytes_list(key)}, {str(final).lower()})" for key, final in keys),
        "]", "",
    ]
    return {
        ABBREVIATIONS_OUT: "\n".join(runtime).encode("utf-8"),
        ABBREVIATIONS_SPEC_OUT: "\n".join(specifications).encode("utf-8"),
    }


def names_files() -> dict[Path, bytes]:
    styles = [(name, SCRIPT_KEYS.index(upper), SCRIPT_KEYS.index(lower)) for name, upper, lower in BICAMERAL]
    sources = [(name, SCRIPT_KEYS.index(name)) for name in SOURCES]
    runtime = [
        "//! Script names, aliases and bicameral pairs shared with Anbani's native implementations.",
        "// GENERATED by packages/py/tools/gen.py. Do not edit.",
        "",
        f"pub const ALIASES: [(&str, &str); {len(ALIASES)}] = [",
        *(f"    ({rs_str(alias)}, {rs_str(canonical)})," for alias, canonical in ALIASES),
        "];",
        f"pub const BICAMERAL: [(&str, usize, usize); {len(styles)}] = [",
        *(f"    ({rs_str(name)}, {upper}, {lower})," for name, upper, lower in styles),
        "];",
        f"pub const SOURCES: [(&str, usize); {len(sources)}] = [",
        *(f"    ({rs_str(name)}, {index})," for name, index in sources),
        "];",
        f"pub const VERSIONED_TARGETS: [(&str, &str); {len(VERSIONED_TARGETS)}] = [",
        *(f"    ({rs_str(name)}, {rs_str(target)})," for name, target in VERSIONED_TARGETS),
        "];", "",
    ]
    specifications = [
        "-- GENERATED by packages/py/tools/gen.py. Do not edit.",
        "from RattleGenerated.Prelude use List, ℕ, [], ◌∷◌",
        "",
        "abbrev pub aliases : List (List ℕ × List ℕ)",
        "aliases = [",
        ",\n".join(f"    ({bytes_list(alias)}, {bytes_list(canonical)})" for alias, canonical in ALIASES),
        "]", "",
        "abbrev pub bicameral : List (List ℕ × ℕ × ℕ)",
        "bicameral = [",
        ",\n".join(f"    ({bytes_list(name)}, {upper}, {lower})" for name, upper, lower in styles),
        "]", "",
        "abbrev pub sources : List (List ℕ × ℕ)",
        "sources = [",
        ",\n".join(f"    ({bytes_list(name)}, {index})" for name, index in sources),
        "]", "",
        "abbrev pub versioned_targets : List (List ℕ × List ℕ)",
        "versioned_targets = [",
        ",\n".join(f"    ({bytes_list(name)}, {bytes_list(target)})" for name, target in VERSIONED_TARGETS),
        "]", "",
    ]
    return {
        NAMES_OUT: "\n".join(runtime).encode("utf-8"),
        NAMES_SPEC_OUT: "\n".join(specifications).encode("utf-8"),
    }


def nlp_files(root: Path, contraction_rows: list[dict[str, str]]) -> dict[Path, bytes]:
    maps = contraction_maps(contraction_rows)
    runtime = [
        "//! Canonical contraction and expansion maps, in replacement order.",
        f"// GENERATED by packages/py/tools/gen.py from {ABBREVIATIONS}. Do not edit.",
        "",
    ]
    specifications = [
        f"-- GENERATED by packages/py/tools/gen.py from {ABBREVIATIONS}. Do not edit.",
        "from RattleGenerated.Prelude use List, ℕ, [], ◌∷◌", "",
    ]
    for name, pairs in maps.items():
        runtime.extend([f"pub const {name}: [(&str, &str); {len(pairs)}] = [",
                        *(f"    ({rs_str(key)}, {rs_str(value)})," for key, value in pairs), "];", ""])
        specifications.extend([f"abbrev pub {name.lower()} : List (List ℕ × List ℕ)", f"{name.lower()} = [",
                               ",\n".join(f"    ({bytes_list(key)}, {bytes_list(value)})" for key, value in pairs),
                               "]", ""])
    ngrams = [
        "//! Apply canonical balanced and accurate transliteration substitutions in CSV order.",
        "// GENERATED by packages/py/tools/gen.py from common/data/nlp/ambigram*.csv. Do not edit.",
        "",
    ]
    dependencies = ["# GENERATED by packages/py/tools/gen.py. Do not edit.", "NGRAM_DEPS = ["]
    chunks = {}
    for source, name in zip(NGRAM_SOURCES, ("BALANCED", "ACCURATE")):
        rows = _rows((root / source).read_bytes(), str(source), {"MASKED", "NGRAM", "REDUNDANT"})
        pairs = ambigram_pairs(rows)
        modules = []
        for start in range(0, len(pairs), NGRAM_CHUNK_SIZE):
            chunk = pairs[start:start + NGRAM_CHUNK_SIZE]
            filename = f"{name.lower()}_{start // NGRAM_CHUNK_SIZE:02d}"
            crate = f"anbani_ngram_{filename}"
            package = NGRAM_CHUNKS_OUT / filename
            modules.append(crate)
            dependencies.append(f'    "//anbani/ngram_chunks/{filename}:{crate}",')
            body = [
                f"// GENERATED by packages/py/tools/gen.py from {source}. Do not edit.", "",
                f"pub(super) static PAIRS: [(&str, &str); {len(chunk)}] = [",
                *(f"    ({rs_str(masked)}, {rs_str(ngram)})," for masked, ngram in chunk),
                "];", "",
            ]
            chunks[package / "src" / f"{filename}.rt"] = "\n".join(body).encode("utf-8")
            wrapper = [
                f"// GENERATED by packages/py/tools/gen.py from {source}. Do not edit.",
                '#![targets("x86_64-linux")]', "", f"mod {filename};", "", "#[total]",
                "pub fn apply(text: String) -> String {",
                f"    anbani_ngram_engine::apply(text, &{filename}::PAIRS)", "}", "",
            ]
            chunks[package / "src/lib.rt"] = "\n".join(wrapper).encode("utf-8")
            chunks[package / "BUILD.bazel"] = (
                '# GENERATED by packages/py/tools/gen.py. Do not edit.\n'
                'load("@rattle//bazel:rules.bzl", "rattle_library")\n\n'
                'rattle_library(\n'
                f'    name = "{crate}",\n'
                '    deps = ["@rattle//library/std", "//anbani/ngram_engine:anbani_ngram_engine"],\n'
                '    visibility = ["//visibility:public"],\n)\n'
            ).encode("utf-8")
            chunks[package / "proofs/Lib.antt"] = b"pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic\n"
        ngrams.extend(["#[total]", f"pub fn {name.lower()}(mut text: String) -> String {{",
                       *(f"    text = {module}::apply(text);" for module in modules), "    text", "}", ""])
    dependencies.extend(["]", ""])
    return {
        CONTRACTIONS_OUT: "\n".join(runtime).encode("utf-8"),
        CONTRACTIONS_SPEC_OUT: "\n".join(specifications).encode("utf-8"),
        NGRAMS_OUT: "\n".join(ngrams).encode("utf-8"),
        NGRAM_DEPS_OUT: "\n".join(dependencies).encode("utf-8"),
        **chunks,
    }


def letter_number_data(alphabets: dict[str, list[str]]) -> tuple[list[list[str]], str, str]:
    values: dict[int, list[str]] = {}
    for character, numeral in zip(alphabets["mkhedruli"], alphabets["numeric"]):
        if character and numeral.isdigit():
            values.setdefault(int(numeral), []).append(character)
    expected = {digit * 10 ** order for order in range(4) for digit in range(1, 10)} | {10000}
    if set(values) != expected or set(values[400]) != {"ჳ", "უ"}:
        raise ValueError("canonical Georgian letter numerals no longer match the two classic conventions")
    for value, chars in values.items():
        if any(len(char) != 1 for char in chars) or (value != 400 and len(chars) != 1):
            raise ValueError(f"ambiguous Georgian numeral value {value}")
    digits = [[("ჳ" if digit * 10 ** order == 400 else values[digit * 10 ** order][0])
               for digit in range(1, 10)] for order in range(4)]
    return digits, values[10000][0], "უ"


def letter_number_files(alphabets: dict[str, list[str]]) -> dict[Path, bytes]:
    digits, ten_thousand, alternate = letter_number_data(alphabets)
    runtime = [
        "//! The two classic letter numeral conventions, in ascending decimal order.",
        "// GENERATED by packages/py/tools/gen.py from common/data/scripts/letters.json. Do not edit.",
        "",
        f"pub const TEN_THOUSAND: char = {morse.rs_char(ten_thousand)};",
        f"pub const FOUR_HUNDRED_U: char = {morse.rs_char(alternate)};",
        "pub const DIGITS: [[char; 9]; 4] = [",
        *("    [" + ", ".join(morse.rs_char(c) for c in row) + "]," for row in digits),
        "];", "",
    ]
    specifications = [
        "-- GENERATED by packages/py/tools/gen.py from common/data/scripts/letters.json. Do not edit.",
        "from RattleGenerated.Prelude use List, ℕ, [], ◌∷◌",
        "",
        "abbrev pub ten_thousand : ℕ",
        f"ten_thousand = {ord(ten_thousand)}",
        "abbrev pub four_hundred_u : ℕ",
        f"four_hundred_u = {ord(alternate)}",
        "abbrev pub digits : List (List ℕ)",
        "digits = [ " + ", ".join("[ " + ", ".join(str(ord(c)) for c in row) + " ]" for row in digits) + " ]", "",
    ]
    return {LETTER_NUMBERS_OUT: "\n".join(runtime).encode("utf-8"),
            LETTER_NUMBERS_SPEC_OUT: "\n".join(specifications).encode("utf-8")}


def numbers_spec_file(root: Path) -> dict[Path, bytes]:
    number_root = root / "packages/rs/crates/anbani-core/src/numbers"
    cardinal = (number_root / "cardinal.rs").read_text(encoding="utf-8")
    roman = (number_root / "roman.rs").read_text(encoding="utf-8")

    def constant(source: str, name: str) -> str:
        match = re.search(r"\bconst " + name + r"\s*:[^=]+?=\s*\[(.*?)\];", source, re.DOTALL)
        if not match:
            raise ValueError(f"missing canonical Rust number constant {name}")
        return match.group(1)

    def strings(name: str, count: int) -> list[str]:
        values = [json.loads(word) for word in re.findall(r'"(?:[^"\\]|\\.)*"', constant(cardinal, name))]
        if len(values) != count:
            raise ValueError(f"canonical {name} must have {count} entries")
        return values

    def pairs(source: str, name: str, count: int) -> list[tuple[int, str]]:
        values = [(int(value.replace("_", "")), word) for value, word in
                  re.findall(r'\(([0-9_]+),\s*"([^"]+)"\)', constant(source, name))]
        if len(values) != count:
            raise ValueError(f"canonical {name} must have {count} entries")
        return values

    output = [
        "-- GENERATED by packages/py/tools/gen.py from Rust's norm/CLDR numeral constants. Do not edit.",
        "from RattleGenerated.Prelude use List, ℕ, [], ◌∷◌", "",
    ]
    for name, count in (("BELOW_20", 20), ("VIGESIMAL", 4), ("HUNDREDS", 9)):
        output.extend([f"abbrev pub {name.lower()} : List (List ℕ)",
                      f"{name.lower()} = [ " + ", ".join(bytes_list(word) for word in strings(name, count)) + " ]", ""])
    for name, source, rust_name, count in (("scales", cardinal, "SCALES", 5), ("roman", roman, "ADDITIVE", 13)):
        output.extend([f"abbrev pub {name} : List (ℕ × List ℕ)",
                       f"{name} = [ " + ", ".join(f"({value}, {bytes_list(word)})" for value, word in pairs(source, rust_name, count)) + " ]", ""])
    return {NUMBERS_SPEC_OUT: "\n".join(output).encode("utf-8")}


def legacy_maps(source: Path) -> tuple[list[tuple[int, int, int]], list[tuple[int, int, int]]]:
    decoded = []
    fonts = legacy.rows(source, "fonts.tsv")
    for encoding, column in enumerate((1, 3, 2)):
        decoded.extend((encoding, ord(row[0]), ord(row[column])) for row in fonts if row[column] != "-")
    pages = legacy.rows(source, "codepages.tsv")
    for encoding, column in enumerate((1, 2, 3), start=4):
        decoded.extend((encoding, 128 + index, 0xFFFD if row[column] == "-" else int(row[column][2:], 16))
                       for index, row in enumerate(pages))
    rows = legacy.rows(source, "layouts.tsv")
    layouts = []
    for layout, (typed, meant) in enumerate(((2, 3), (3, 2), (4, 5))):
        seen = set()
        for index, row in enumerate(rows):
            character = row[typed]
            if character == "NONE" or character in seen:
                continue
            seen.add(character)
            chosen = index
            if layout == 2 and row[1] == "2" and character.isalpha():
                chosen = next((i for i, other in enumerate(rows) if other[0] == row[0] and other[1] == "1"), index)
            target = rows[chosen][meant]
            layouts.append((layout, ord(character), ord(character if target == "NONE" else target)))
    return decoded, layouts


def legacy_files(root: Path) -> dict[Path, bytes]:
    source = root / "common/data/legacy"
    decoded, layouts = legacy_maps(source)
    runtime = [
        "//! Canonical legacy encoding and keyboard repairs and the two trigram models.",
        "// GENERATED by packages/py/tools/gen.py from common/data/legacy/*.tsv. Do not edit.",
        "",
    ]
    spec = [
        "-- GENERATED by packages/py/tools/gen.py from common/data/legacy/*.tsv. Do not edit.",
        "from RattleGenerated.Prelude use List, ℕ, [], ◌∷◌", "",
    ]
    for name, pairs in (("DECODE", decoded), ("RELAYOUT", layouts)):
        runtime.extend([f"pub const {name}: [(u8, u32, char); {len(pairs)}] = [",
                        *(f"    ({mode}, {c}, {morse.rs_char(chr(mapped))})," for mode, c, mapped in pairs), "];", ""])
        spec.extend([f"abbrev pub {name.lower()} : List (ℕ × ℕ × ℕ)", f"{name.lower()} = [",
                     ",\n".join(f"    ({mode}, {c}, {mapped})" for mode, c, mapped in pairs), "]", ""])
    for name, alphabet in (("KA", legacy.MKHEDRULI), ("EN", list(legacy.LATIN))):
        raw = legacy.trigram_costs(source, f"trigrams-{name.lower()}.tsv", alphabet)
        runtime.extend([f"pub const {name}_SYMBOLS: usize = {len(alphabet) + 1};",
                        f"pub static {name}_TRIGRAM_DATA: [u8; {len(raw)}] = ["])
        for i in range(0, len(raw), 32):
            runtime.append("    " + ", ".join(str(byte) for byte in raw[i:i+32]) + ",")
        runtime.extend(["];", f"pub static {name}_TRIGRAM_COST: &[u8; {len(raw)}] = &{name}_TRIGRAM_DATA;", ""])
    return {LEGACY_OUT: "\n".join(runtime).encode("utf-8"), LEGACY_SPEC_OUT: "\n".join(spec).encode("utf-8")}


def lorem_file(root: Path) -> dict[Path, bytes]:
    source = root / "packages/rs/crates/anbani-core/src/lorem.rs"
    text = source.read_text(encoding="utf-8")
    start = text.index("const FREQ_SUMMED:")
    end = text.index("/// A seeded generator", start)
    data = text[start:end].strip().replace("const FREQ_SUMMED:", "pub const FREQ_SUMMED:")
    for name in ("VEFXWORDS", "FNAMES", "LNAMES"):
        match = re.search(rf"pub static {name}: \[&str; (\d+)\] = \[(.*?)\];", data, re.S)
        if match is None or len(re.findall(r'"[^"\n]*"', match.group(2))) != int(match.group(1)):
            raise ValueError(f"invalid lorem source table {name}")
    return {Path("packages/rattle/anbani/src/generated/lorem.rt"):
            ("// GENERATED from packages/rs/crates/anbani-core/src/lorem.rs. Do not edit.\n\n" + data + "\n").encode("utf-8")}


def morphology_files(root: Path) -> dict[Path, bytes]:
    source = next(iter(morphology.render(root).values())).decode("utf-8")
    source = source.replace("use super::{Lemma, Screeve};", "use crate::morph::{Lemma, Screeve};")
    start = source.index("pub static CELLS:")
    end = source.index("];", start) + 2
    cell_rows = source[source.index("[", source.index("=", start)) + 1:end - 2].strip().splitlines()
    chunks = [cell_rows[index:index + 48] for index in range(0, len(cell_rows), 48)]
    directory = Path("packages/rattle/anbani/src/generated")
    output = {}
    modules = []
    for index, rows in enumerate(chunks):
        module = f"cells_{index:02}"
        modules.append(module)
        data = ("// GENERATED from common/data/morph. Do not edit.\n" +
                f"pub static VALUES: [&str; {len(rows)}] = [\n" +
                "\n".join(rows) + "\n];\n").encode("utf-8")
        if len(data) >= 500_000:
            raise ValueError(f"morphology chunk too large: {module}")
        output[directory / "paradigms" / f"{module}.rt"] = data
    declarations = "\n".join(f"mod {module};" for module in modules)
    references = "\n".join(f"    &{module}::VALUES," for module in modules)
    replacement = f"{declarations}\n\npub static CELLS: [&[&str]; {len(modules)}] = [\n{references}\n];"
    output[directory / "paradigms.rt"] = (source[:start] + replacement + source[end:]).encode("utf-8")
    return output


def art_files(root: Path, rendered: dict[Path, bytes] | None = None) -> dict[Path, bytes]:
    fonts_path = art.ART / "fonts.rs"
    if rendered is None:
        fonts = (root / fonts_path).read_bytes()
        homoglyphs = art.render_homoglyphs(root)
    else:
        fonts = rendered[fonts_path]
        homoglyphs = rendered[art.ART / "homoglyphs.rs"]
    text = fonts.decode("utf-8")
    declaration = re.search(r"pub static FONTS: \[Font; (\d+)\] = \[", text)
    if declaration is None:
        raise ValueError("cannot locate TextArt font table")
    rows = text[declaration.end():].strip().removesuffix("];\n").removesuffix("];").strip()
    entries = re.findall(r"(?ms)^\s*(Font \{.*?^    \] \}),", rows)
    if len(entries) != int(declaration.group(1)):
        raise ValueError("TextArt font count differs from its table")
    directory = Path("packages/rattle/anbani/src/generated")
    banner = "GENERATED from common/data/textart. Do not edit."
    output = {}
    crates = []
    dependencies = [f"# {banner}", "FONT_DEPS = ["]
    for start in range(0, len(entries), FONTS_PER_CHUNK):
        group = entries[start:start + FONTS_PER_CHUNK]
        name = f"fonts_{start // FONTS_PER_CHUNK:02d}"
        crate = f"anbani_{name}"
        package = FONT_CHUNKS_OUT / name
        crates.append(crate)
        dependencies.append(f'    "//anbani/font_chunks/{name}:{crate}",')
        output[package / "src" / f"{name}.rt"] = "\n".join([
            f"// {banner}", "use anbani_font_engine::{Font, Kind};", "",
            f"pub(super) static FONTS: [Font; {len(group)}] = [", *(f"    {entry}," for entry in group), "];", "",
        ]).encode("utf-8")
        output[package / "src/lib.rt"] = "\n".join([
            f"// {banner}", '#![targets("x86_64-linux")]', "", f"mod {name};", "use anbani_font_engine::Font;", "",
            "#[total]", "pub fn fonts() -> &'static [Font] {", f"    &{name}::FONTS", "}", "",
            "#[total]", "pub fn find(key: &str) -> Option<&'static Font> {",
            f"    anbani_font_engine::find(&{name}::FONTS, key)", "}", "",
        ]).encode("utf-8")
        output[package / "BUILD.bazel"] = (
            f"# {banner}\n"
            'load("@rattle//bazel:rules.bzl", "rattle_library")\n\n'
            "rattle_library(\n"
            f'    name = "{crate}",\n'
            "    const_eval = True,\n"
            '    deps = ["@rattle//library/std", "//anbani/font_engine:anbani_font_engine"],\n'
            '    visibility = ["//visibility:public"],\n)\n'
        ).encode("utf-8")
        output[package / "proofs/Lib.antt"] = b"pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic\n"
    output[FONT_DEPS_OUT] = "\n".join([*dependencies, "]", ""]).encode("utf-8")
    lookups = []
    for crate in crates:
        lookups.extend([f"    if let Some(font) = {crate}::find(key) {{", "        return Some(font);", "    }"])
    output[directory / "fonts.rt"] = "\n".join([
        f"// {banner}", "use anbani_font_engine::Font;", "",
        "/// Every `TextArt` font, in the collection's order.", "#[total]", "pub fn fonts() -> Vec<&'static Font> {",
        "    let mut all = Vec::new();", *(f"    all.extend({crate}::fonts());" for crate in crates), "    all", "}", "",
        "#[total]", "pub(crate) fn find(key: &str) -> Option<&'static Font> {", *lookups, "    None", "}", "",
    ]).encode("utf-8")
    output[directory / "homoglyphs.rt"] = homoglyphs.replace(b"use super::homoglyph::Candidate;", b"use crate::art::homoglyph::Candidate;")
    return output


def render(root: Path, art_outputs: dict[Path, bytes] | None = None) -> dict[Path, bytes]:
    data = _letters((root / "common/data/scripts/letters.json").read_bytes())
    contraction_rows = _rows((root / ABBREVIATIONS).read_bytes(), str(ABBREVIATIONS), {"CONTRACTION", "EXPANSION"})
    out = [
        "//! Canonical Unicode script classes and Georgian letter numeral values.",
        "// GENERATED by packages/py/tools/gen.py from common/data/scripts/letters.json. Do not edit.",
        "",
    ]
    specs = [
        "-- GENERATED by packages/py/tools/gen.py from common/data/scripts/letters.json. Do not edit.",
        "from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌",
        "",
    ]
    for script in CLASSIFICATION:
        ranges = character_ranges(data["regex"][script])
        out.extend(array(script.upper(), ranges))
        specs.extend(spec_array(script, ranges))
    numerals = numeral_table(data["alphabets"])
    out.extend(array("NUMERALS", numerals))
    specs.extend(spec_array("numerals", numerals))
    return {OUT: "\n".join(out).encode("utf-8"), SPECS_OUT: "\n".join(specs).encode("utf-8"),
            **alphabet_files(data["alphabets"]),
            **morse_files(morse._layout((root / morse.SOURCE).read_bytes())),
            **abbreviation_files(contraction_rows),
            **names_files(), **nlp_files(root, contraction_rows), **letter_number_files(data["alphabets"]),
            **numbers_spec_file(root), **legacy_files(root), **lorem_file(root), **morphology_files(root), **art_files(root, art_outputs),
            Path("packages/rattle/anbani/src/generated/hyph_ka.rt"): next(iter(hyphenation.render(root).values()))}
