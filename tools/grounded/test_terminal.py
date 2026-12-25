"""R13/R17. Terminal evidence must survive systematic changes of typography."""
from itertools import product
from unicodedata import category
from unittest import TestCase

from . import printed


def entry(line, role="passage"):
    return dict(kind="definition" if role == "passage" else "figure", parts=[dict(role=role, quote=line)])


class Terminal(TestCase):
    def test_unicode_punctuation_around_first_word(self):
        marks = [c for c in map(chr, range(0x110000)) if category(c).startswith("P")]
        misses = []
        for sep, mark, word in product((": ", ". "), marks, ("sEe", "Seed")):
            text = "V4" + sep + mark + word + mark + " packets."
            if printed.terminal(entry(text)) != (word == "Seed"):
                misses.append((sep, hex(ord(mark)), word))
        self.assertEqual(len(misses), 0, misses[:4])

    def test_nested_wrappers_case_and_compatibility_forms(self):
        wrappers = ("({})", " [ «{}» ]", "‘({})’", '“[{}]”', "<{}>", "‘… {}!’", "［« {} »］",
                    "  •  {} ", " ʼ{}ʼ", "【{}】", "\u2009「 {} 」", "＿{}＿", "—{}—")
        words = ("See", "SEE", "seE", "Ｓｅｅ", "ſee", "Ⓢⓔⓔ", "𝐒𝐞𝐞")
        misses = []
        for sep, wrap, word in product((": ", ". ", " – ", " — "), wrappers, words):
            start = "V4" + sep
            for suffix in ("", "d"):
                line = start + wrap.format(word + suffix) + " packets."
                item = entry(line)
                if (printed.terminal(item) != bool(suffix) or printed.identity(item) != ("definition", "v4")
                        or item != entry(line)):
                    misses.append(line)
        self.assertEqual(len(misses), 0, misses[:4])

    def test_incomplete_or_unparsed_openings(self):
        for line in ("V4: (…)", "V4. [—]", "V4: №", "V4.(See C8.)", "V4.\u00a0[See C8.]",
                     "V4:(See C8.)", "(See C8.)", "V4： （ＳＥＥ C8.）"):
            with self.subTest(line=line):
                self.assertFalse(printed.terminal(entry(line)))
        for line in ("V4. Seeding boxes.", "V4: [Seer].", "V4: A lens to see small seeds.",
                     "V4. (Seed packets.)", "V4: See2 samples.", "V4: ‘Ｓｅｅｄ’ trays."):
            with self.subTest(line=line):
                self.assertTrue(printed.terminal(entry(line)))

    def test_every_part_and_caption_retains_the_veto(self):
        item = entry("V4: Seed trays.")
        item["parts"].append(dict(role="passage", quote="(See also J4.)"))
        self.assertFalse(printed.terminal(item))
        for role in ("caption", "continuation"):
            self.assertFalse(printed.terminal(entry("Fig. V4. Seeds (See J4).", role)))
            self.assertTrue(printed.terminal(entry("Fig. V4. Seed varieties.", role)))

    def test_compatibility_folding_cannot_absorb_a_word_boundary(self):
        for role in ("passage", "caption", "continuation"):
            for pattern in ("(№ {} C8.)", "({}™ C8.)", "‘{}℠ C8.’"):
                with self.subTest(role=role, pattern=pattern):
                    self.assertFalse(printed.terminal(entry("V4: " + pattern.format("See"), role)))
                    self.assertTrue(printed.terminal(entry("V4: " + pattern.format("Seed"), role)))
