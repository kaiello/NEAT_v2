"""R69. Exercise the Cloud runner with small, public unittest cases only."""
import io
import json
import subprocess
import sys
import unittest

from tools import cloud_suite


class Inventory(unittest.TestCase):
    def test_duplicate_methods_cannot_fill_the_offline_count(self):
        method = "tests.test_discovery.Policy.test_incomplete_or_contradictory_comparison"
        cmd = [sys.executable, "-B", "-S", "-m", "tools.cloud_suite", *([method] * 22)]
        run = subprocess.run(cmd, capture_output=True, timeout=20)
        row = json.loads(run.stdout.split(b"R69=")[-1])
        self.assertEqual(row["total"], 22)
        self.assertFalse(cloud_suite.passed(row, 22, [], "offline"))
        self.assertNotEqual(run.returncode, 0)

    def test_digest_rejects_substituted_module_even_at_the_same_count(self):
        row = dict(total=22, passed=22, skipped=[], failures=[], errors=[], unexpected=[],
                   valid=True, ids_sha256="dc28d2eb9cc060f9c706636ab1caecf0eb940640c0a9ec1f21b727db904e2a62")
        self.assertTrue(cloud_suite.passed(row, 22, [], "offline"))
        for change in (dict(ids_sha256="0"*64), dict(passed=21), dict(total=23),
                       dict(valid=False), dict(passed=22.0)):
            with self.subTest(change=change):
                self.assertFalse(cloud_suite.passed({**row, **change}, 22, [], "offline"))

    def test_prior_discovery_identity_is_checked_independently(self):
        skip = ["test_rank.LocalE5.test_windows_scoring_after_docling_import"]
        row = dict(total=294, passed=293, skipped=skip, failures=[], errors=[], unexpected=[],
                   valid=True, ids_sha256="0f2743908fe419b6ad3a9d676bd0aa9857261ed6c5bcc0f81737a47292d6c0c9",
                   prior_sha256="0"*64)
        self.assertFalse(cloud_suite.passed(row, 294, skip, "discovery"))

    def test_subtest_failures_count_once_without_leaking_parameters(self):
        class Probe(unittest.TestCase):
            def test_example(self):
                for i in (1, 2):
                    with self.subTest(private=i):
                        self.fail("diagnostic")

        Probe.__qualname__ = "Probe"
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(Probe)
        result = unittest.TextTestRunner(stream=io.StringIO(), resultclass=cloud_suite.Count).run(suite)
        row = result.summary()
        self.assertEqual((row["total"], row["passed"], len(row["failures"])), (1, 0, 1))
        self.assertEqual(row["failures"], [__name__ + ".Probe.test_example"])
        self.assertTrue(row["valid"])
        self.assertEqual(row["failure_events"], 2)
        self.assertNotIn("private", json.dumps(row))
        self.assertNotIn("diagnostic", json.dumps(row))
