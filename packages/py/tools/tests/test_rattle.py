import json
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from generators import rattle  # noqa: E402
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

    def test_rattle_generated_bytes_are_current(self):
        for path, expected in rattle.render(REPO_ROOT).items():
            self.assertEqual((REPO_ROOT / path).read_bytes(), expected)

    def test_unsupported_character_classes_fail_closed(self):
        for pattern in ("abc", "[^a-z]", "[a-]", "[z-a]", "[\\w]"):
            with self.subTest(pattern=pattern), self.assertRaises(ValueError):
                rattle.character_ranges(pattern)


if __name__ == "__main__":
    unittest.main()
