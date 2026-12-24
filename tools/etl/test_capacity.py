"""Independent synthetic capacity controls for R01–R04 and R61–R67."""
from collections import Counter
import unittest

from tools.assets8a import contract
from . import scale_fixture as fixture


class Fixture(unittest.TestCase):
    def test_scale(self):
        raw = fixture.pdf()
        self.assertGreater(len(raw), 3 * 1024**2)
        self.assertLess(len(raw), 8 * 1024**2)
        self.assertEqual(raw, fixture.pdf())
        labels = fixture.labels()
        self.assertEqual((len(labels), labels.count(None), labels[0]), (190, 3, None))
        self.assertEqual(len({label for label in labels if label}), 187)
        captions = fixture.captions()
        self.assertNotIn(1, captions)
        self.assertIn(190, captions)
        parsed = {page: contract.parse(text) for page, text in captions.items()}
        self.assertEqual(Counter((kind, more) for kind, _, more in parsed.values()),
                         {("figure", False): 62, ("figure", True): 24,
                          ("table", False): 11, ("table", True): 5})
        self.assertEqual(parsed[17], ("figure", parsed[16][1], True))
        for n, (kind, name, more) in parsed.items():
            if more:
                self.assertEqual(parsed[n-1][:2], (kind, name))
        self.assertEqual(fixture.terms(1), [])
        terms = [t for n in range(1, 191) for t in fixture.terms(n)]
        self.assertEqual((len(terms), len(set(terms))), (1588, 1588))
