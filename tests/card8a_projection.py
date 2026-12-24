"""R66. Synthetic graph readback before the public rehearsal."""
from hashlib import sha256
from unittest.mock import patch
import unittest

from neat.core import canonical
from tests.card8a_fixture import fixture
from tools.assets8a.inventory import inventory
from tools.assets8a import projection


class Projection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = []
        for n, edition in enumerate(("r1", "r2"), 1):
            raw = fixture(edition)
            doc = inventory(raw, "pavilion", edition, "manual", sha256(raw).hexdigest(), [n])
            cls.inputs.append((raw, doc, sha256(canonical(doc)).hexdigest()))

    def test_readback_and_isolation(self):
        self.assertEqual(projection.rehearse(self.inputs),
                         dict(projected=2, replayed=2, denied=8, reopened=2))

    def test_no_projection_on_bad_source_pin_or_aliasing(self):
        a, b = self.inputs
        with patch.object(projection, "local_graph", side_effect=AssertionError):
            for bad in ([a, a], [a, (b[0], b[1], a[2])], [a, (a[0], b[1], b[2])]):
                with self.assertRaises(ValueError):
                    projection.rehearse(bad)

    def test_extra_evidence_prevents_original_render(self):
        with patch.object(projection, "local_graph") as graph, \
                patch.object(projection, "preview", side_effect=AssertionError):
            graph.return_value.__enter__.return_value.resolve.return_value = [{}, {}]
            with self.assertRaises(ValueError):
                projection.rehearse(self.inputs)
