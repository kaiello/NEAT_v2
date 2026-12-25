"""R04/R07/R09. Synthetic application entry points with a private working directory."""
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from neat import core, rank
from . import __main__ as cli
from .pipeline import Objects


class Commands(unittest.TestCase):
    def setUp(self):
        self.cwd = Path(self.enterContext(TemporaryDirectory()))
        self.folder = self.cwd / "out" / "parallel-ingest"

    def cli(self, *args, code=0):
        # Import from the checkout without exposing a path parameter on the CLI.
        root = Path(__file__).resolve().parents[2]
        env = dict(os.environ, PYTHONPATH=str(root))
        if os.getenv("NEAT_RANK_TEST") == "1":
            env["NEAT_MODEL_DIR"] = str(rank.model_dir().absolute())
        result = subprocess.run([sys.executable, "-B", *(["-O"] if not __debug__ else []),
                                 "-m", "tools.etl", *args], cwd=self.cwd, capture_output=True,
                                env=env, timeout=90)
        self.assertEqual(result.returncode, code, result.stderr[-400:])
        return json.loads(result.stdout)

    def test_denied_active_review_stops_before_diagnostics(self):
        store = Objects(self.folder)
        with (patch("sys.argv", ["etl", "review", "--run", "first", "--active"]),
              patch.object(Objects, "existing", return_value=store),
              patch.object(cli.release.query, "current", side_effect=ValueError),
              patch.object(cli.etl, "incomplete") as diagnostic,
              patch.object(store, "get") as get, redirect_stdout(StringIO()) as output):
            self.assertEqual(cli.main(), 1)
        diagnostic.assert_not_called()
        get.assert_not_called()
        self.assertEqual(json.loads(output.getvalue()), dict(status="blocked", command="review"))

    def test_report_separates_operator_request_from_artifact_failure(self):
        store = Objects(self.folder)
        pin = cli.etl.plan(store, "first", "r1", 0)
        # Only the existence of a seal matters for request validation.
        store.checkpoint("SEAL#first", pin)
        args = ("ingest", "--run", "first", "--edition")
        self.assertEqual(self.cli(*args, "r1", "--expected", "1", code=1)["reason"], "stale_generation")
        self.assertEqual(self.cli(*args, "r2", "--expected", "0", code=1)["reason"], "plan_mismatch")
        with (patch("sys.argv", ["etl", *args, "r1", "--expected", "0"]),
              patch.object(cli, "FOLDER", self.folder), patch.object(cli, "_run", side_effect=RuntimeError),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(cli.main(), 1)
        self.assertEqual(json.loads(output.getvalue()), dict(status="blocked", command="ingest"))

    @unittest.skipUnless(os.getenv("NEAT_RANK_TEST") == "1", "local pinned E5 required")
    def test_two_worker_e5_then_fresh_read_only_review(self):
        result = self.cli("ingest", "--run", "first", "--edition", "r1",
                          "--expected", "0", "--workers", "2", "--e5")
        self.assertEqual((result["pages"], result["shards"]), (10, 30))
        store = Objects.existing(self.folder)
        before = store.path.read_bytes()
        report = self.cli("review", "--run", "first")
        self.assertEqual(before, store.path.read_bytes())
        self.assertEqual(report["sha256"], result["sha256"])
        self.assertEqual((report["shards"], report["quarantined"], report["reopened"]), (30, 0, 0))
        self.assertTrue(report["e5"])
        self.assertGreater(report["vectors"], 10)
        self.assertIsNone(store.read("HEAD#bench"))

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
        self.assertIsNone(checked["generation"])
        self.assertEqual(self.cli(*ingest)["sha256"], result["sha256"])
        with (patch("sys.argv", ["etl", *ingest]), patch.object(cli, "FOLDER", self.folder),
              patch.object(Objects, "get", side_effect=ValueError("missing version")),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(cli.main(), 1)
        self.assertEqual(json.loads(output.getvalue())["reason"], "missing_or_inconsistent_artifact")
        self.assertEqual(before, store.path.read_bytes())
        publish = ("publish", "--run", "first", "--expected", "0", "--approved")
        self.cli(*publish, "0"*64, code=1)
        self.assertIsNone(store.read("HEAD#bench"))
        self.assertEqual(self.cli(*publish, checked["sha256"])["generation"], 1)
        active = self.cli(*review, "--active")
        self.assertEqual(active["reopened"], checked["evidence"])
        self.assertEqual(active["generation"], 1)
        self.cli(*publish, checked["sha256"], code=1)
        self.assertEqual(store.read("HEAD#bench")["generation"], 1)
        root = core.decode(store.get(store.read("SEAL#first")["ref"]))
        entries = core.decode(store.get(root["entries"]))
        self.assertEqual(len(entries), checked["evidence"])
        self.assertEqual(sum(x["box_candidate"] for x in entries.values()), 2)
        image, = [x for x in entries.values() if x["kind"] == "image"]
        self.assertIsNone(image["occurrence"])
        self.assertFalse(image["box_candidate"])
