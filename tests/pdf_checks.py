"""R69. Isolate original-byte checks from retrieval, graph and scoring."""
from hashlib import sha256
import unittest

from neat import bench, fixtures, relay, valve
from tests.relay_gate import PINS


class OriginalPDFs(unittest.TestCase):
    def test_frozen_bytes(self):
        total = 0
        for scope, module in (("stage", fixtures), ("bench", bench),
                              ("relay", relay), ("valve", valve)):
            for edition in ("r1", "r2"):
                sample = module.sample(edition)
                documents = {None: sample} if module is fixtures else sample
                pins = PINS[scope][edition]
                self.assertEqual(documents.keys(), pins.keys())
                for name, (raw, _, _) in documents.items():
                    total += 1
                    with self.subTest(scope=scope, edition=edition, document=name):
                        self.assertEqual(sha256(raw).hexdigest(), pins[name])
        self.assertEqual(total, 20)
