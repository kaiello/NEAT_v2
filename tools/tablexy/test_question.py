"""R42/R52. Structured lookup and natural language must constrain the same cell."""
from unittest import TestCase

from . import fixture
from .cases import cases
from .question import parse


class Question(TestCase):
    def test_declared_positions_and_missing_corner(self):
        for key, page, i, j, expected, queries in cases():
            wanted = dict(table=key, x=list(fixture.COLS[j-2]), y=list(fixture.ROWS[page][i-2]),
                          page=page, ordinal=i+1, unit="kg",
                          condition="blue bins" if expected == "22*" else None)
            for text in queries:
                with self.subTest(text=text):
                    self.assertEqual(parse(text), wanted)

    def test_syntax_preserves_identifiers(self):
        wanted = dict(table="Tbl.3-A", x=["Dry (kg)", "Low"], y=["West", "Lime"],
                      page=None, ordinal=None, unit=None, condition=None)
        for text in ("  xy Tbl.3-A | x Dry (kg) / Low | y West/Lime  ",
                     "In table Tbl.3-A, what is the value for row West/Lime and column Dry (kg)/Low?",
                     "Show the entry in table Tbl.3-A for row West/Lime and column Dry (kg)/Low"):
            self.assertEqual(parse(text), wanted)
        self.assertEqual(parse("XY Tbl.3-A | X Low | Y Lime | unit N·m"),
                         dict(wanted, x=["Low"], y=["Lime"], unit="N·m"))

    def test_printed_slashes(self):
        text = r"XY Q-1 | X Speed (m/s)/High | Y A\/B/Left | unit m/s"
        self.assertEqual(parse(text), dict(table="Q-1", x=["Speed (m/s)", "High"],
                                          y=["A/B", "Left"], page=None, ordinal=None,
                                          unit="m/s", condition=None))

    def test_do_not_drop_terms(self):
        exact = "XY T1 | X North/Low | Y West/Lime"
        english = "What is the value in table T1 for row West/Lime and column North/Low"
        for question in (exact + " | page 1 | page 2", exact + " | ordinal 2 | page 1",
                         exact + " | unit kg | unit g", exact + " | page 0",
                         exact + " | for red | for blue", exact + " |", exact + " | round",
                         exact.replace("North/", "North//"), "XY T1 | X High | Y ",
                         english + " on page 4 on page 5?", english + " in kg on page 4?",
                         english + " on page 3.5?", english + " plus 1?", english + " + 1?",
                         english + " and column South/Low?", "Calculate the average in table T1",
                         "What is the value in table T1 for row Lime?", "Show table T1"):
            with self.subTest(question=question):
                self.assertIsNone(parse(question))
