"""R04. Interrupt ordinary SQLite finalization through the CLI and retry."""
from contextlib import closing, redirect_stdout
from functools import partial
from io import StringIO
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from .check import prepare_collection

prepare_collection()

from neat import core
from . import __main__ as cli, pipeline as etl, release


class Completion(unittest.TestCase):
    def setUp(self):
        folder = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(cli, "FOLDER", folder))
        self.store = etl.Objects(folder)

    def invoke(self, code=0):
        args = ["etl", "ingest", "--run", "first", "--edition", "r1", "--expected", "0", "--workers", "1"]
        with patch("sys.argv", args), redirect_stdout(StringIO()) as out:
            self.assertEqual(cli.main(), code)
        return json.loads(out.getvalue())

    def test_abort_second_insert_then_normal_retry(self):
        with closing(sqlite3.connect(self.store.path)) as db, db:
            db.execute("""CREATE TRIGGER interrupt BEFORE INSERT ON state
                          WHEN NEW.pk LIKE 'REGISTRY#%'
                          BEGIN SELECT RAISE(ABORT, 'interrupted'); END""")
        self.assertEqual(self.invoke(1)["status"], "blocked")
        self.assertIsNone(self.store.read("HEAD#bench"))
        self.assertIsNone(self.store.read("SEAL#first"))
        with closing(sqlite3.connect(self.store.path)) as db, db:
            self.assertEqual(db.execute("SELECT count(*) FROM state WHERE pk LIKE 'REGISTRY#%'").fetchone(), (0,))
            db.execute("DROP TRIGGER interrupt")
        result = self.invoke()
        seal = etl.sealed(self.store, "first")
        root = core.decode(self.store.get(seal))
        self.assertEqual(self.store.read("REGISTRY#" + root["build"]), dict(generation=1, ref=seal))
        self.assertEqual(result["sha256"], seal["sha256"])
        self.assertEqual(self.invoke()["sha256"], result["sha256"])
        self.assertIsNone(self.store.read("HEAD#bench"))

    def test_concurrent_winner_during_completion_read(self):
        # Stage the actual CLI artifacts, then let a second connection finish.
        with patch.object(etl.Objects, "complete", side_effect=sqlite3.OperationalError) as pending:
            blocked = self.invoke(1)
            self.assertEqual(blocked["status"], "blocked")
            self.assertIsNotNone(pending.call_args, f"completion not reached ({blocked.get('reason', 'unspecified')})")
        run, build, seal = pending.call_args.args
        refs = core.decode(self.store.get(seal))["shards"]
        winner = etl.Objects.existing(self.store.path.parent)
        commits = []

        class Interleave(sqlite3.Connection):
            def execute(db, sql, parameters=()):
                result = super().execute(sql, parameters)
                # The empty SELECT has finished. A second statement would see the new pair.
                if "SEAL#" + run in parameters and not commits:
                    commits.append(run)
                    winner.complete(run, build, seal)
                return result

        connect = partial(sqlite3.connect, factory=Interleave)
        with patch.object(sqlite3, "connect", connect):
            self.assertEqual(etl.assemble(self.store, run, refs), seal)
        self.assertEqual(commits, [run])
        self.assertEqual(self.invoke()["sha256"], seal["sha256"])
        self.assertIsNone(self.store.read("HEAD#bench"))

    def test_damaged_completion_is_never_repaired(self):
        self.invoke()
        seal = etl.sealed(self.store, "first")
        key = "REGISTRY#" + core.decode(self.store.get(seal))["build"]
        with closing(sqlite3.connect(self.store.path)) as db, db:
            db.execute("DELETE FROM state WHERE pk=?", (key,))
        before = self.store.path.read_bytes()
        self.assertEqual(self.invoke(1)["reason"], "missing_or_inconsistent_artifact")
        self.assertEqual(self.store.path.read_bytes(), before)
        self.assertIsNone(self.store.read(key))
        self.assertIsNone(self.store.read("HEAD#bench"))

    def test_surviving_registry_blocks_work_before_dispatch(self):
        self.invoke()
        with closing(sqlite3.connect(self.store.path)) as db, db:
            db.execute("DELETE FROM state WHERE pk='SEAL#first' OR pk LIKE 'TASK#%'")
        before = self.store.path.read_bytes()
        with patch.object(etl, "processes", side_effect=AssertionError("unexpected work")) as pool:
            self.assertEqual(self.invoke(1)["status"], "blocked")
            with self.assertRaises(ValueError):
                cli._ingest(self.store, "first", "r1", 0, 1, False, plan_only=True)
            pool.assert_not_called()
        self.assertEqual(before, self.store.path.read_bytes())

    def test_active_release_cannot_be_recreated(self):
        result = self.invoke()
        release.publish(release.runtime(self.store), "first", result["sha256"], 0)
        with closing(sqlite3.connect(self.store.path)) as db, db:
            db.execute("DELETE FROM state WHERE pk='SEAL#first' OR pk LIKE 'REGISTRY#%'")
        before = self.store.path.read_bytes()
        with self.assertRaises(ValueError):
            cli._ingest(self.store, "first", "r1", 0, 1, False)
        self.assertEqual(before, self.store.path.read_bytes())
