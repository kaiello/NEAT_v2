"""R01–R03/R70. Synthetic legacy records with independent native page witnesses."""
from hashlib import sha256
import unittest

from neat import core
from .legacy_spans import match

REF = dict(key="sources/rig/r1/atlas.pdf", version="printing-1", sha256="a"*64)
LINES = ["Page 7", "A1: Green  strip", "under a blue tile.", "Next topic."]
VISIBLE = [LINES[3], *LINES[:3]]


def record(**changes):
    row = dict(schema="legacy-span/v1", source=REF, id="entry:44", method="old-book",
               line=0, page=2, index=1, label="Page 7", quote=" Green  strip  \r\n  under a blue ")
    row.update(changes)
    return dict(row, sha256=sha256(core.canonical(row)).hexdigest())


def resolve(row, lines=LINES, visible=VISIBLE, eligible=None):
    return match(row, REF, 2, "7", lines, visible, {2, 3} if eligible is None else eligible)


class LegacyMatch(unittest.TestCase):
    def test_new_offsets_keep_independent_old_metadata(self):
        for label in (None, "7", "Page 7"):
            row = record(label=label, line=85, quote=" Green  strip\nunder a blue ")
            before = core.canonical(row)
            self.assertEqual(resolve(row), [dict(line=2, start=4, stop=16), dict(line=3, start=0, stop=12)])
            self.assertEqual(core.canonical(row), before)
        self.assertEqual(resolve(record(quote="strip under")), [
            dict(line=2, start=11, stop=16), dict(line=3, start=0, stop=5)])
        self.assertEqual(resolve(record(quote="tile")), [dict(line=3, start=13, stop=17)])

    def test_identity_and_receipt(self):
        for key, value in (("id", "other"), ("method", "other"), ("line", 14),
                           ("label", None), ("quote", "strip"), ("sha256", "0"*64)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                resolve(dict(record(), **{key: value}))
        for key, value in (("version", "printing-2"), ("key", "sources/rig/r2/atlas.pdf"),
                           ("sha256", "b"*64)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                resolve(record(source=dict(REF, **{key: value})))

    def test_bounded_fields(self):
        for key, value in (("schema", "legacy-span/v2"), ("label", "Page 2"), ("index", True),
                           ("page", 1), ("index", 2), ("line", False), ("line", -1), ("extra", 0),
                           ("method", "x"*65), ("id", "x"*129), ("id", ""), ("method", "\n")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                resolve(record(**{key: value}))
        for mask in ({2}, {3}, {2., 3}, set()):
            with self.assertRaises(ValueError):
                resolve(record(), eligible=mask)

    def test_literal_spaces_order_boundaries_and_no_skipping(self):
        for text in ("reen", "stri", "Green strip", "Green  strip\runder", "green  strip",
                     "strip blue", "strip\tunder", "blue under", " ", "Green  strip\nunder a blu"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                resolve(record(quote=text))

    def test_no_ambiguous_or_mismatched_source_lines(self):
        for rows in (VISIBLE[2:], VISIBLE[::-1], VISIBLE + [LINES[1]], VISIBLE + LINES[1:3],
                     VISIBLE[:2] + ["B1: Green  strip", LINES[2]],
                     VISIBLE[:3] + ["under a blue disc."], VISIBLE[:3] + ["Gap", LINES[2]],
                     VISIBLE[:2] + ["A1: Green  strip under", "a blue tile."]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                resolve(record(), visible=rows)
        with self.assertRaises(ValueError):
            resolve(record(quote="blue"), lines=LINES + ["blue again"])
