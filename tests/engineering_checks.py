"""R68. Offline controls for the engineering index, outside product discovery."""
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import unittest

from tools import engineering as eng


class Trace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = tomllib.loads(eng.MANIFEST.read_text(encoding="utf-8"))

    def setUp(self):
        self.data = deepcopy(self.original)

    def reject(self):
        with self.assertRaises(ValueError):
            eng.validate(self.data)

    def test_current_manifest_and_stable_order(self):
        eng.validate(self.data)
        self.assertEqual(eng.render(self.data), eng.BOARD.read_text(encoding="utf-8"))
        for table in self.data.values():
            if isinstance(table, dict):
                reverse = list(reversed(table.items()))
                table.clear()
                table.update(reverse)
        self.assertEqual(eng.render(self.data), eng.render(self.original))

    def test_cli_only_prints_a_plan(self):
        args = [sys.executable, "-B", *(["-O"] if sys.flags.optimize else []),
                "tools/engineering.py", "--ready"]
        result = subprocess.run(args, capture_output=True, check=True, cwd=eng.ROOT)
        self.assertEqual(result.stdout.decode(), eng.ready(self.data))
        self.assertIn(eng.ready(self.data), eng.render(self.data))
        self.assertIn("Review PR11", eng.ready(self.data))
        self.assertNotIn("Review PR12", eng.ready(self.data))

    def test_stale_view_and_idempotent_refresh(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = Path(tmp, "board.md")
            board.write_bytes(b"old")
            with self.assertRaises(ValueError):
                eng.sync(board, "new\n", write=False)
            self.assertEqual(board.read_bytes(), b"old")
            for _ in range(2):
                eng.sync(board, "new\n", write=True)
                eng.sync(board, "new\n", write=False)
                self.assertEqual(board.read_bytes(), b"new\n")
            with self.assertRaises(ValueError):
                eng.sync(board, "different\n", write=False)

    def test_version_and_duplicate_identifiers(self):
        for value in (True, 1.0, 2):
            self.data["version"] = value
            self.reject()
        self.data["version"] = 1
        self.data["decision"]["PR11"] = self.data["decision"].pop(next(iter(self.data["decision"])))
        self.reject()

    def test_missing_or_wrong_type_reference(self):
        for value in ("unknown", "V7", "PR11", True):
            self.data["result"]["Blind6D"]["test"] = value
            self.reject()

    def test_orphan_and_unknown_field(self):
        self.data["test"]["Unused"] = next(iter(self.data["test"].values()))
        self.reject()
        del self.data["test"]["Unused"]
        self.data["card"]["PR11"]["ready"] = True
        self.reject()

    def test_complete_requirement_coverage(self):
        self.data["requirement"]["R68"]["path"] = "docs/card6c.md"
        self.reject()

    def test_self_and_indirect_cycle(self):
        for parent in ("PR11", "PR12"):
            self.data["card"]["PR11"]["needs"] = [parent]
            self.reject()

    def test_gate_must_be_supported(self):
        self.data["release"]["Handoff"]["status"] = "checked"
        self.reject()
        self.data["release"]["Handoff"]["status"] = "blocked"
        self.data["result"]["Blind6D"]["status"] = "pass"
        self.reject()

    def test_cannot_remove_spent_gate(self):
        del self.data["result"]["Blind6D"]
        self.reject()

    def test_unmet_gate_withholds_review(self):
        self.data["card"]["PR11"]["gates"] = ["Handoff"]
        eng.validate(self.data)
        self.assertNotIn("Review PR11", eng.ready(self.data))
        self.assertIn("Handoff", eng.ready(self.data))

    def test_rejects_wrong_and_unknown_commits(self):
        for sha in ("HEAD", "0" * 40, "123abc", "../.."):
            self.data["result"]["Blind6D"]["commit"] = sha
            self.reject()

    def test_invalid_paths_and_anchors(self):
        for path in ("", "../README.md", "/etc/passwd", "docs/../README.md", ".git/config",
                     "missing.py", "docs", "GOAL.md#no-such-heading", "https://example.org"):
            self.data["card"]["PR11"]["path"] = path
            self.reject()

    def test_historically_missing_component(self):
        self.data["component"]["Reader"]["path"] = "tools/engineering.py"
        self.reject()
