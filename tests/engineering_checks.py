"""R68–R71. Offline controls for the engineering index, outside product discovery."""
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch

from tools import engineering as eng


FIRST_CLOUD = "61875dfa088b2f8185942e4779b1b1c7a7bf99e6"
CORRECTED = ("CorrectedPDF", "CorrectedA", "CorrectedB", "CorrectedReview", "CorrectedCI")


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
        self.data["card"]["PR12"]["status"] = "review"
        self.assertNotIn("Review PR11", eng.ready(self.data))
        self.assertIn("Review PR12", eng.ready(self.data))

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
        for key in ("R68", "R70", "R71"):
            with self.subTest(requirement=key):
                self.data = deepcopy(self.original)
                self.data["requirement"][key]["path"] = "docs/card6c.md"
                self.reject()
        for key, field, item in (("C14", "needs", "C14B"), ("C14", "gates", "ReaderReview14"),
                                 ("Adopt14", "gates", "NativeReview14"),
                                 ("C17", "gates", "MatrixSynthetic"), ("C17", "gates", "MatrixAcceptance"),
                                 ("C14", "gates", "RegistryReview14"), ("Adopt14", "gates", "Review14")):
            with self.subTest(card=key, missing=item):
                self.data = deepcopy(self.original)
                self.data["card"][key][field].remove(item)
                self.reject()
        self.assertIn("Hold Adopt14 (", eng.ready(self.original))
        # The proposed roadmap owns no implementation or measurement.
        plans = dict(PR13=("proposed", ["PR12"], ["CorrectedCloud"]),
                     Corpus=("deferred", ["PR13", "Adopt14"], []),
                     NLQ=("deferred", ["Corpus"], []), C16=("deferred", ["NLQ"], []),
                     LegacyPilot=("deferred", ["C16", "LegacyMap", "LegacyScope"], []),
                     LegacyMigration=("deferred", ["LegacyPilot"], []),
                     LegacyParity=("deferred", ["LegacyMigration"], []),
                     C16B=("deferred", ["LegacyMigration"], []),
                     Review16=("deferred", ["LegacyMigration", "LegacyParity", "C16B"], []),
                     C9=("deferred", ["C8A", "NLQ", "C16", "Review16"], []),
                     C17=("deferred", ["LegacyMigration", "LegacyParity", "C16B", "Review16", "C9"],
                          ["MatrixSynthetic", "MatrixAcceptance"]))
        owners = {row["card"] for row in self.original["component"].values()}
        for key, (status, needs, gates) in plans.items():
            with self.subTest(card=key):
                card = self.original["card"][key]
                self.assertEqual((card["status"], card["needs"], card["gates"]), (status, needs, gates))
                self.assertIn("R70", card["requirements"])
                self.assertNotIn(key, owners)
                self.assertIn("Hold " + key + " (", eng.ready(self.original))
                for dependency in needs:
                    with self.subTest(missing=dependency):
                        self.data = deepcopy(self.original)
                        self.data["card"][key]["needs"].remove(dependency)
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
        self.data["card"]["PR12"]["status"] = "review"
        self.data["card"]["PR12"]["gates"] = ["Handoff"]
        eng.validate(self.data)
        self.assertNotIn("Review PR12", eng.ready(self.data))
        self.assertIn("Handoff", eng.ready(self.data))

        self.check_adoption()

        # A passing synthetic gate alone never advances a downstream proposal.
        self.data = deepcopy(self.original)
        self.corrected_passes()
        self.data["card"]["PR12"]["status"] = "review"
        eng.validate(self.data)
        self.assertIn("Hold PR13 (PR12, proposed)", eng.ready(self.data))
        self.data["card"]["PR12"]["status"] = "implemented"
        eng.validate(self.data)
        self.assertIn("Hold PR13 (proposed)", eng.ready(self.data))
        self.assertEqual(self.data["release"]["Handoff"]["status"], "blocked")
        for field in ("gates", "needs"):
            with self.subTest(missing=field):
                self.data = deepcopy(self.original)
                self.data["card"]["PR13"][field] = []
                self.reject()

    def check_adoption(self):
        # Simulate a full candidate, preserving a shared older pass on every card.
        head, = eng.git_files("rev-parse", "HEAD")
        old, = eng.git_files("rev-parse", "HEAD^")
        keys = ("LegacyMigration", "LegacyParity", "C16B", "Review16", "C9")
        data = deepcopy(self.original)
        data["adoption"] = dict(commit=head, release="Frozen")
        data["card"]["C17"]["gates"].append("Frozen")
        for gate in ("Earlier", "Frozen", "Other"):
            data["release"][gate] = dict(status="checked", path="docs/build-plan.md")
        for key in (*keys, "PR13", "Adopt14", "Corpus", "NLQ", "C16", "LegacyMap", "LegacyScope", "LegacyPilot"):
            data["card"][key]["status"] = "implemented"
            data["component"]["Sim" + key] = dict(card=key, path="tools/engineering.py")
            data["test"]["Run" + key] = dict(component="Sim" + key, path="tests/engineering_checks.py")
            prior = dict(test="Run" + key, release="Earlier", status="pass", commit=old, path="docs/build-plan.md")
            data["result"]["Old" + key] = prior
            if key in keys:
                data["result"]["Now" + key] = dict(prior, release="Frozen", commit=head)
                data["result"]["Other" + key] = dict(prior, release="Other", commit=head)
        eng.validate(data)
        self.assertIn("Hold C17 (MatrixAcceptance, deferred)", eng.ready(data))
        # Simulate independent acceptance only in this local copy of the manifest.
        data["result"]["MatrixIndependent"].update(status="pass", commit=head)
        data["release"]["MatrixAcceptance"]["status"] = "checked"
        eng.validate(data)
        self.assertIn("Hold C17 (deferred)", eng.ready(data))
        self.assertIn(head, eng.render(data))
        for pin in ({}, [], {"commit": head}, {"release": "Frozen"},
                    dict(commit=old, release="Frozen"), dict(commit=head, release="Other")):
            with self.subTest(pin=pin):
                self.data = dict(data, adoption=pin)
                self.reject()
        for key in ("OldLegacyParity", "OldLegacyPilot"):
            self.data = deepcopy(data)
            self.data["result"]["Extra"] = dict(data["result"][key], release="Frozen",
                                                commit=old if key == "OldLegacyParity" else head)
            self.reject()
        for key in keys:
            for mutation in ("experiment", "missing", "previous", "same-code-other-release", "wrong-owner"):
                with self.subTest(card=key, mutation=mutation):
                    self.data = deepcopy(data)
                    results = self.data["result"]
                    row = results["Now" + key]
                    if mutation == "experiment":
                        self.data["card"][key]["status"] = "experimental"
                    elif mutation == "missing":
                        del results["Now" + key]
                    elif mutation == "previous":
                        row["commit"] = old
                    elif mutation == "same-code-other-release":
                        row["release"] = "Other"
                    else:
                        row["test"] = "RunLegacyPilot"
                    self.reject()

    def test_rejects_wrong_and_unknown_commits(self):
        for sha in ("HEAD", "0" * 40, "123abc", "../.."):
            self.data["result"]["Blind6D"]["commit"] = sha
            self.reject()

    def test_invalid_paths_and_anchors(self):
        for path in ("", "../README.md", "/etc/passwd", "docs/../README.md", ".git/config",
                     "missing.py", "docs", "GOAL.md#no-such-heading", "https://example.org"):
            self.data["card"]["PR11"]["path"] = path
            self.reject()

    def test_fenced_examples_neither_supply_headings_nor_require_links(self):
        for fence in ("```", "~~~~", "````"):
            with self.subTest(fence=fence):
                text = f"  {fence}md\n[example](missing.md)\n~~~\n## Hidden\n{fence}\n## Visible"
                with patch.object(eng, "document", return_value=text):
                    eng.reference("GOAL.md#visible")
                    with self.assertRaisesRegex(ValueError, "missing heading"):
                        eng.reference("GOAL.md#hidden")
                    eng.check_docs()

    def test_historical_test_and_component_paths_stay_bound(self):
        for kind, keys, path in (("test", ("Gate6C", "Gate6D", "Discovery", "Facets", "Index",
                                          "Digests", "CloudChecks"),
                                  "tests/test_pilot.py"),
                                 ("component", ("Witness", "Regression", "Regions", "Originals", "Verify"),
                                  "neat/handlers.py")):
            for key in keys:
                with self.subTest(kind=kind, key=key):
                    self.data = deepcopy(self.original)
                    self.data[kind][key]["path"] = path
                    self.reject()

    def test_project_misses_stay_visible_even_if_gate_remains_blocked(self):
        for key in ("Lumen", "RelayHeld", "OriginalPages", "Separate6B", "RouteRecall"):
            with self.subTest(key=key):
                self.data = deepcopy(self.original)
                self.data["result"][key]["status"] = "pass"
                self.reject()

    def test_historical_pass_cannot_point_to_another_receipt(self):
        self.data["result"]["PilotChecks"]["path"] = "GOAL.md"
        self.reject()

    def test_historically_missing_component(self):
        self.data["component"]["Reader"]["path"] = "tools/engineering.py"
        self.reject()

    def test_spent_gate_cannot_move_to_another_commit_or_receipt(self):
        for field in ("path", "commit"):
            with self.subTest(field=field):
                self.data = deepcopy(self.original)
                self.data["result"]["Blind6D"][field] = self.data["result"]["NativeChecks"][field]
                self.reject()

    def test_linux_error_cannot_be_reclassified_as_a_pass(self):
        self.data["result"]["LinuxDiscovery"]["status"] = "pass"
        self.data["release"]["Linux"]["status"] = "checked"
        self.reject()

    def test_cloud_attempt_keeps_outcomes_and_receipts(self):
        for key in ("PDF12", "CloudA", "Review12", "CI12"):
            for field, replacement in (("status", "error" if key == "CI12" else "pass"),
                                       ("commit", "011bfad5a81125ea60f9dafd522c44598a64e06b"),
                                       ("path", "GOAL.md"), ("test", "Pilot")):
                with self.subTest(key=key, field=field):
                    self.data = deepcopy(self.original)
                    self.data["result"][key][field] = replacement
                    self.reject()

    def corrected_passes(self):
        head, = eng.git_files("rev-parse", "HEAD")
        for key in CORRECTED:
            self.data["result"][key].update(status="pass", commit=head)
        self.data["release"]["CorrectedCloud"]["status"] = "checked"

    def test_corrected_cloud_can_pass_without_rewriting_failures(self):
        self.corrected_passes()
        self.data["card"]["PR12"]["status"] = "implemented"
        eng.validate(self.data)
        self.assertEqual(self.data["release"]["Cloud"]["status"], "blocked")
        self.assertEqual(self.data["result"]["CloudA"]["status"], "error")
        self.assertEqual(self.data["result"]["PDF12"]["status"], "error")
        self.data["result"]["CorrectedPDF"]["status"] = "error"
        self.data["release"]["CorrectedCloud"]["status"] = "blocked"
        self.reject()

    def test_corrected_cloud_requires_all_five_bound_results(self):
        for key in CORRECTED:
            with self.subTest(key=key):
                self.data = deepcopy(self.original)
                self.corrected_passes()
                row = self.data["result"].pop(key)
                self.reject()
                self.data["result"][key] = dict(row, test="Pilot")
                self.reject()

    def test_corrected_cloud_rejects_stale_or_mixed_passes(self):
        self.corrected_passes()
        parent, = eng.git_files("rev-parse", "HEAD^")
        self.data["result"]["CorrectedCI"]["commit"] = parent
        self.reject()
        for old in (FIRST_CLOUD, "43fccfddda24dbb6ca6ff89092d30ddb1fd3ecbd"):
            for key in CORRECTED:
                self.data["result"][key]["commit"] = old
            self.reject()

    def test_built_prerequisite_cannot_hide_an_unmet_gate_or_dependency(self):
        for field, value in (("gates", "Handoff"), ("needs", "Pending")):
            with self.subTest(field=field):
                self.data = deepcopy(self.original)
                self.data["card"]["Pending"] = dict(self.data["card"]["PR12"], status="proposed",
                                                     needs=[], gates=[])
                self.data["card"]["C8A"][field].append(value)
                self.reject()

    def test_gate_cannot_depend_on_its_own_consumer(self):
        self.data["card"]["PR11"]["gates"] = ["Engineering"]
        self.reject()

    def test_review_requires_a_measured_prerequisite(self):
        self.data["card"]["PR11"]["status"] = "review"
        self.data["card"]["PR12"]["status"] = "review"
        self.data["result"]["PendingReview"] = dict(test="Index", status="pending",
                                                    release="Engineering", path="WORKFLOW.md")
        self.data["release"]["Engineering"]["status"] = "pending"
        eng.validate(self.data)
        self.assertIn("Review PR11", eng.ready(self.data))
        self.assertNotIn("Review PR12", eng.ready(self.data))
        self.assertIn("Engineering", eng.ready(self.data))

    def test_cannot_reopen_a_measured_prerequisite(self):
        self.data["result"]["NativeChecks"].pop("commit")
        self.data["result"]["NativeChecks"]["status"] = "pending"
        self.data["release"]["V7"]["status"] = "pending"
        self.reject()

    def test_paths_have_roles(self):
        for kind, key in (("result", "Public6D"), ("test", "Gate6D"), ("component", "Reader")):
            with self.subTest(kind=kind):
                self.data = deepcopy(self.original)
                self.data[kind][key]["path"] = "neat/handlers.py" if kind == "result" else "GOAL.md"
                self.reject()

    def pending_work(self):
        self.data["result"]["PendingWork"] = dict(test="CloudChecks", release="Cloud",
                                                  status="pending", path="docs/cloud.md")
        self.data["card"]["PR12"]["status"] = "review"
        eng.validate(self.data)

    def test_pending_work_cannot_be_marked_built(self):
        self.pending_work()
        self.data["card"]["PR12"]["status"] = "implemented"
        self.reject()

    def test_decision_cannot_claim_a_pending_result(self):
        self.pending_work()
        self.data["decision"]["RepositoryTools"]["result"] = "PendingWork"
        self.data["decision"]["RepositoryTools"]["status"] = "implemented"
        self.reject()

    def test_receipt_and_decision_are_visible(self):
        view = eng.render(self.data)
        self.assertIn("PrintedRoutes", view)
        self.assertIn("HoldHandoff", view)
        self.assertIn("No Lambda candidate or release designated", view)
        self.assertIn("VolumeMiss (missed)", view)
        self.assertIn("VolumeLinux (1dd2c27)", view)
        self.assertEqual(self.data["card"]["Capacity16"]["status"], "experimental")
        self.assertIn(self.data["result"]["Blind6D"]["commit"][:7], view)
