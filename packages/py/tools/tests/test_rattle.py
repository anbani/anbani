import contextlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from conformance import load_fixtures, run  # noqa: E402
from generators import rattle  # noqa: E402
from rattle_conformance import DomainError, call_cli, command_arguments, select_fixtures, verify_capabilities  # noqa: E402
from repo_paths import REPO_ROOT  # noqa: E402


class RattleDataTests(unittest.TestCase):
    def test_generated_script_classes_match_canonical_patterns(self):
        letters = json.loads((REPO_ROOT / "common/data/scripts/letters.json").read_text(encoding="utf-8"))
        for pattern in letters["regex"].values():
            ranges = rattle.character_ranges(pattern)
            candidates = {0, 0x10FFFF, 65, 4340, 0x10C7, 0x2D27}
            for lo, hi in ranges:
                candidates.update(range(max(0, lo - 1), min(0x10FFFF, hi + 1) + 1))
            for codepoint in candidates:
                self.assertEqual(any(lo <= codepoint <= hi for lo, hi in ranges),
                                 re.fullmatch(pattern, chr(codepoint)) is not None)

    def test_numerals_match_first_canonical_mapping(self):
        tables = json.loads((REPO_ROOT / "common/data/scripts/letters.json").read_text(encoding="utf-8"))["alphabets"]
        expected = {}
        for script in rattle.NUMERAL_SCRIPTS:
            for char, numeral in zip(tables[script], tables["numeric"]):
                if char and numeral.isdigit():
                    expected.setdefault(ord(char), int(numeral))
        self.assertEqual(dict(rattle.numeral_table(tables)), expected)

    def test_positional_source_table_preserves_first_occurrences(self):
        from generators.tables import SCRIPT_KEYS, SOURCES
        alphabets = json.loads((REPO_ROOT / "common/data/scripts/letters.json").read_text())["alphabets"]
        index = {(source, scalar): position for source, scalar, position in rattle.source_index(alphabets)}
        for source in SOURCES:
            values = alphabets[source]
            for value in values:
                if len(value) == 1:
                    self.assertEqual(index[SCRIPT_KEYS.index(source), ord(value)], values.index(value))
        self.assertEqual(len(index), len(rattle.source_index(alphabets)))

    def test_canonical_morse_and_abbreviation_data(self):
        import csv
        from generators import morse
        data = morse._layout((REPO_ROOT / morse.SOURCE).read_bytes())
        direct = morse._direct(data)
        self.assertEqual(len(direct), len(set(direct.values())))
        spellings = morse.laz_matches(data)
        self.assertEqual([len(key) for key, _ in spellings], sorted((len(key) for key, _ in spellings), reverse=True))
        self.assertTrue(all(char in direct for _, char in spellings))
        with (REPO_ROOT / rattle.ABBREVIATIONS).open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        expected = list(dict.fromkeys(row["CONTRACTION"] for row in rows if "." in row["CONTRACTION"]))
        keys = rattle.abbreviation_keys(rows)
        self.assertEqual([key for key, _ in keys], expected)
        self.assertEqual({key for key, final in keys if final}, set(rattle.SENTENCE_FINAL))

    def test_shared_script_names_match_rust_contract(self):
        import re
        source = (REPO_ROOT / "packages/rs/crates/anbani-core/src/script.rs").read_text()
        aliases = source.split("pub const ALIASES", 1)[1].split("];", 1)[0]
        pairs = tuple(re.findall(r'\("([^"]+)", "([^"]+)"\)', aliases))
        self.assertEqual(pairs, rattle.ALIASES)
        bicameral = source.split("pub const BICAMERAL", 1)[1].split("];", 1)[0]
        triples = tuple(re.findall(r'\("([^"]+)", "([^"]+)", "([^"]+)"\)', bicameral))
        self.assertEqual(triples, rattle.BICAMERAL)

    def test_transliteration_rules_match_rust_source(self):
        rust = (REPO_ROOT / "packages/rs/crates/anbani-core/src/nlp/georgianisation.rs").read_text()
        native = (REPO_ROOT / "packages/rattle/anbani/src/nlp/georgianisation.rt").read_text()
        def rules(source):
            return source[source.index("pub const DIPHTHONGS"):source.index("/// How much context")].strip()
        self.assertEqual(rules(native), rules(rust))

    def test_shared_map_and_ngram_generation_preserves_existing_outputs(self):
        from generators import tables
        for path, expected in tables.render(REPO_ROOT).items():
            self.assertEqual((REPO_ROOT / path).read_bytes(), expected, str(path))
        generated = rattle.render(REPO_ROOT)
        for source, name in zip(rattle.NGRAM_SOURCES, ("balanced", "accurate")):
            rows = tables._rows((REPO_ROOT / source).read_bytes(), str(source), {"MASKED", "NGRAM", "REDUNDANT"})
            pairs = tables.ambigram_pairs(rows)
            actual = []
            from generators.tables import rs_str
            files = sorted(path for path in generated if path.name.startswith(name + "_"))
            for path in files:
                data = generated[path]
                self.assertLess(len(data), 500_000)
                actual.extend(line.strip() for line in data.decode("utf-8").splitlines() if line.startswith("    ("))
            expected = [f"({rs_str(masked)}, {rs_str(ngram)})," for masked, ngram in pairs]
            self.assertEqual(actual, expected)

    def test_letter_number_tables_cover_both_conventions(self):
        import re
        alphabets = json.loads((REPO_ROOT / "common/data/scripts/letters.json").read_text())["alphabets"]
        digits, high, alternate = rattle.letter_number_data(alphabets)
        values = dict(rattle.numeral_table(alphabets))
        reference = (REPO_ROOT / "packages/rs/crates/anbani-core/src/numbers/letters.rs").read_text()
        additive = reference.split("const ADDITIVE", 1)[1].split("];", 1)[0]
        expected = dict((int(value), glyph) for value, glyph in re.findall(r"\((\d+), '([^']+)'\)", additive))
        actual = {digit * 10 ** place: char for place, row in enumerate(digits) for digit, char in enumerate(row, 1)}
        actual[10000] = high
        self.assertEqual(actual, expected)
        self.assertEqual(values[ord(alternate)], 400)
        for alternate_convention in (False, True):
            for number in range(1, 20000):
                written = [high] if number >= 10000 else []
                for place in range(3, -1, -1):
                    digit = number // 10 ** place % 10
                    if digit:
                        written.append(alternate if alternate_convention and place == 2 and digit == 4 else digits[place][digit - 1])
                summands = [values[ord(char)] for char in written]
                self.assertEqual(sum(summands), number)
                orders = [len(str(value)) for value in summands]
                self.assertEqual(orders, sorted(set(orders), reverse=True))

    def test_legacy_tables_match_the_canonical_rust_data(self):
        from generators import legacy
        source = REPO_ROOT / "common/data/legacy"
        decoded, layouts = rattle.legacy_maps(source)
        actual = {(mode, scalar): target for mode, scalar, target in decoded}
        for mode, column in enumerate((1, 3, 2)):
            for row in legacy.rows(source, "fonts.tsv"):
                if row[column] != "-":
                    self.assertEqual(actual[mode, ord(row[0])], ord(row[column]))
        for mode, column in enumerate((1, 2, 3), 4):
            for index, row in enumerate(legacy.rows(source, "codepages.tsv")):
                scalar = 0xFFFD if row[column] == "-" else int(row[column][2:], 16)
                self.assertEqual(actual[mode, index + 128], scalar)
        self.assertEqual(len(actual), len(decoded))
        self.assertEqual(len({(mode, source) for mode, source, _ in layouts}), len(layouts))
        generated = rattle.render(REPO_ROOT)[rattle.LEGACY_OUT].decode()
        for name in ("KA", "EN"):
            data = generated.split(f"pub static {name}_TRIGRAM_DATA:", 1)[1].split("= [", 1)[1].split("];", 1)[0]
            values = bytes(int(value) for value in re.findall(r"[0-9]+", data))
            reference = REPO_ROOT / f"packages/rs/crates/anbani-core/src/legacy/{name.lower()}3.bin"
            self.assertEqual(values, reference.read_bytes())

    def test_hyphenation_pattern_data_matches_rust(self):
        from generators import hyphenation
        path = next(iter(hyphenation.render(REPO_ROOT)))
        rust = (REPO_ROOT / path).read_bytes()
        native = (REPO_ROOT / "packages/rattle/anbani/src/generated/hyph_ka.rt").read_bytes()
        self.assertEqual(native, rust)

    def test_rattle_art_and_morphology_retain_all_generated_entries(self):
        from generators import art, morphology
        root = REPO_ROOT
        fonts = (root / art.ART / "fonts.rs").read_text()
        expected_fonts = re.findall(r"(?ms)^    (Font \{.*?^    \] \}),", fonts)
        actual_fonts = []
        for path, data in sorted(rattle.art_files(root).items()):
            self.assertLess(len(data), 500_000)
            if path.parent.name == "src" and path.name == f"{path.parent.parent.name}.rt":
                group = re.findall(r"(?ms)^    (Font \{.*?^    \] \}),", data.decode())
                self.assertIn(f"static FONTS: [Font; {len(group)}]", data.decode())
                self.assertLessEqual(len(group), rattle.FONTS_PER_CHUNK)
                actual_fonts.extend(group)
        self.assertEqual(actual_fonts, expected_fonts)
        reference = next(iter(morphology.render(root).values())).decode()
        expected_cells = reference.split("pub static CELLS:", 1)[1].split("= [", 1)[1].split("];", 1)[0].splitlines()
        expected_cells = [line.strip() for line in expected_cells if line.strip()]
        actual_cells = []
        for path, data in sorted(rattle.morphology_files(root).items()):
            self.assertLess(len(data), 500_000)
            if path.parent.name == "paradigms":
                actual_cells.extend(line.strip() for line in data.decode().splitlines() if line.strip().startswith('"'))
        self.assertEqual(actual_cells, expected_cells)

    def test_rattle_generated_bytes_are_current(self):
        for path, expected in rattle.render(REPO_ROOT).items():
            self.assertEqual((REPO_ROOT / path).read_bytes(), expected)
            if path.suffix == ".antt":
                self.assertNotIn(b"[[", expected, str(path))
                self.assertNotIn(b"]]", expected, str(path))
                self.assertNotRegex(expected, rb"\[ +\]", str(path))

    def test_unsupported_character_classes_fail_closed(self):
        for pattern in ("abc", "[^a-z]", "[a-]", "[z-a]", "[\\w]"):
            with self.subTest(pattern=pattern), self.assertRaises(ValueError):
                rattle.character_ranges(pattern)


class RattleConformanceTests(unittest.TestCase):
    def setUp(self):
        self.fixtures = load_fixtures(["golden.json", "golden-rs.json", "golden-art.json"])
        self.support = json.loads((REPO_ROOT / "packages/rattle/support.json").read_text())

    def test_declared_operations_select_complete_shared_vectors(self):
        selected = select_fixtures(self.support, self.fixtures)
        vectors = dict((name, data["vectors"]) for name, data in selected)
        self.assertEqual({v["id"] for v in vectors["golden.json"]}, set(self.support["operations"]))
        self.assertEqual(len(vectors["golden.json"]), 124)
        self.assertEqual({v["id"] for v in vectors["golden-rs.json"]}, set(self.support["extended_operations"]))
        self.assertEqual(len(vectors["golden-rs.json"]), 83)
        self.assertEqual(len(vectors["golden-art.json"]), 740)

    def test_alphabet_preview_selects_72_non_morse_vectors(self):
        support = {**self.support, "status": "preview", "conversion_scope": "non-morse",
                   "operations": ["core.classify", "toolkit.numeric_value", "core.convert", "core.interpret"],
                   "extended_operations": [], "art_operations": []}
        selected = select_fixtures(support, self.fixtures)
        vectors = [v for _, data in selected for v in data["vectors"]]
        self.assertEqual(len(vectors), 72)
        self.assertFalse(any("kartvelian_morse" in v["args"][1:3] for v in vectors
                             if v["id"] in {"core.convert", "core.interpret"}))
        with self.assertRaisesRegex(ValueError, "scope requires"):
            select_fixtures({**support, "operations": [*support["operations"], "morse.encode"]}, self.fixtures)

    def test_stable_status_requires_complete_shared_suite(self):
        incomplete = {**self.support, "status": "stable", "operations": self.support["operations"][:-1]}
        with self.assertRaisesRegex(ValueError, "missing operations"):
            select_fixtures(incomplete, self.fixtures)
        stable = select_fixtures({**self.support, "status": "stable"}, self.fixtures)
        self.assertEqual(len(dict(stable)["golden.json"]["vectors"]), 124)

    def test_conversion_options_and_capabilities_match_the_native_cli(self):
        self.assertEqual(command_arguments("core.convert", ["ა", "mkhedruli", "shanidziseuli", {"verse": True, "sentence_caps": False}]),
                         ["ა", "mkhedruli", "shanidziseuli", "--verse", "--no-sentence-caps"])
        self.assertEqual(command_arguments("core.convert", ["ა", "mkhedruli", "shanidziseuli", {"verse": "yes"}])[-1], "--invalid-option")
        with patch("rattle_conformance.subprocess.run", return_value=subprocess.CompletedProcess([], 0, json.dumps(sorted(set(self.support["operations"] + self.support["extended_operations"] + self.support["art_operations"]))), "")):
            verify_capabilities(Path("/abs/anbani-rattle"), self.support)
        with patch("rattle_conformance.subprocess.run", return_value=subprocess.CompletedProcess([], 0, '[]', "")):
            with self.assertRaisesRegex(ValueError, "differ"):
                verify_capabilities(Path("/abs/anbani-rattle"), self.support)

    def test_cli_distinguishes_domain_errors_from_executable_failures(self):
        with patch("rattle_conformance.subprocess.run", return_value=subprocess.CompletedProcess([], 2, "", "invalid")):
            with self.assertRaises(DomainError):
                call_cli(Path("/abs/anbani-rattle"), "core.classify", ["bad"])
        with patch("rattle_conformance.subprocess.run", return_value=subprocess.CompletedProcess([], 3, "", "fault")):
            with self.assertRaises(RuntimeError):
                call_cli(Path("/abs/anbani-rattle"), "core.classify", ["bad"])
        with patch("rattle_conformance.subprocess.run", return_value=subprocess.CompletedProcess([], 0, '"mkhedruli"\n', "")):
            self.assertEqual(call_cli(Path("/abs/anbani-rattle"), "core.classify", ["ა"]), "mkhedruli")

    def test_cli_passes_text_verbatim_over_stdin(self):
        with patch("rattle_conformance.subprocess.run", return_value=subprocess.CompletedProcess([], 0, '"unknown"\n', "")) as process:
            call_cli(Path("/abs/anbani-rattle"), "core.classify", ["ა\0\n"])
        process.assert_called_once_with(["/abs/anbani-rattle", "call-stdin", "core.classify"], input="ა\0\n",
                                        capture_output=True, encoding="utf-8", timeout=60, check=False)

    def test_art_and_noun_options_use_lossless_transport(self):
        self.assertEqual(command_arguments("art.render", ["Anbani Braille", "ა\0ბ"]), ["ა\0ბ", "Anbani Braille"])
        self.assertEqual(command_arguments("art.html", ["a<b", None]), ["a<b", "--no-gradient"])
        self.assertEqual(command_arguments("art.html", ["a<b", "null"]), ["a<b", "--gradient=null"])
        self.assertEqual(command_arguments("morph.decline", ["ანა", {"proper": True, "plural": False, "stem": "whole"}]),
                         ["ანა", "--proper", "--no-plural", "--stem=whole"])

    def test_exhaustive_sweep_comparison_counts_and_hashes_actual_bytes(self):
        import hashlib
        import importlib.util
        path = REPO_ROOT / "packages/py/tools/rattle-build.py"
        spec = importlib.util.spec_from_file_location("rattle_build_test", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        stream = b"test-pair\n" * 39998
        source = "a" * 40
        self.assertEqual(module.compare_letter_sweep(stream, stream, source), {
            "pairs": 39998, "sha256": hashlib.sha256(stream).hexdigest(), "rust_source_sha": source,
        })
        with self.assertRaisesRegex(ValueError, "exhaustive Rust reference"):
            module.compare_letter_sweep(stream, stream + b"x", source)
        with self.assertRaisesRegex(ValueError, "exhaustive Rust reference"):
            module.compare_letter_sweep(b"x\n", b"x\n", source)

    def test_infrastructure_failure_does_not_satisfy_error_fixture(self):
        fixture = [("golden.json", {"vectors": [{"id": "example", "args": [], "raises": True}], "float_tolerance": 0})]
        def failed(*_args):
            raise RuntimeError("runner unavailable")

        def rejected(*_args):
            raise DomainError("invalid input")

        with contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(run("Rattle", failed, fixture, DomainError))
            self.assertTrue(run("Rattle", rejected, fixture, DomainError))


if __name__ == "__main__":
    unittest.main()
