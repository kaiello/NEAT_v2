"""R04/R07/R09. Synthetic application entry points with a private working directory."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from neat import core
from .pipeline import Objects


class Commands(unittest.TestCase):
    def setUp(self):
        self.cwd = Path(self.enterContext(TemporaryDirectory()))
        self.folder = self.cwd / "out" / "parallel-ingest"

    def cli(self, *args, code=0):
        # Import from the checkout without exposing a path parameter on the CLI.
        root = Path(__file__).resolve().parents[2]
        result = subprocess.run([sys.executable, "-B", *(["-O"] if not __debug__ else []),
                                 "-m", "tools.etl", *args], cwd=self.cwd, capture_output=True,
                                env=dict(os.environ, PYTHONPATH=str(root)), timeout=90)
        self.assertEqual(result.returncode, code, result.stderr[-400:])
        return json.loads(result.stdout)

    def test_cli_requires_explicit_review_and_publication(self):
        review = ("review", "--run", "first")
        self.cli(*review, code=1)
        self.assertFalse(self.folder.exists())
        ingest = ("ingest", "--run", "first", "--edition", "r1", "--workers", "2", "--expected", "0")
        plan = self.cli(*ingest, "--plan-only")
        self.assertEqual(plan["pages"], 10)
        self.assertEqual(self.cli(*review, code=1)["missing"], 20)
        result = self.cli(*ingest)
        store = Objects(self.folder)
        before = store.path.read_bytes()
        checked = self.cli(*review)
        self.assertEqual(before, store.path.read_bytes())
        self.assertEqual(checked["sha256"], result["sha256"])
        self.assertEqual(checked["plan"], plan["plan"])
        self.assertEqual([checked[k] for k in ("scope", "edition", "run", "expected", "e5")],
                         ["bench", "r1", "first", 0, False])
        self.assertEqual(checked["entries"], checked["evidence"])
        self.assertEqual(checked["reopened"], 0)
        publish = ("publish", "--run", "first", "--expected", "0", "--approved")
        self.cli(*publish, "0"*64, code=1)
        self.assertIsNone(store.read("HEAD#bench"))
        self.assertEqual(self.cli(*publish, checked["sha256"])["generation"], 1)
        self.assertEqual(self.cli(*review, "--active")["reopened"], checked["evidence"])
        self.cli(*publish, checked["sha256"], code=1)
        self.assertEqual(store.read("HEAD#bench")["generation"], 1)
        root = core.decode(store.get(store.read("SEAL#first")["ref"]))
        entries = core.decode(store.get(root["entries"]))
        self.assertEqual(len(entries), checked["evidence"])
        self.assertEqual(sum(x["box_candidate"] for x in entries.values()), 2)
        image, = [x for x in entries.values() if x["kind"] == "image"]
        self.assertIsNone(image["occurrence"])
        self.assertFalse(image["box_candidate"])
