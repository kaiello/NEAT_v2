"""R45. Check fail-closed scoring and one-shot orchestration without seeing a sealed pack."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import json
import os
from subprocess import CompletedProcess
import sys
import unittest
from unittest.mock import mock_open, patch

TOOLS = Path(__file__).resolve().parents[1] / "tools"
spec = spec_from_file_location("check_card6b", TOOLS / "check_card6b.py")
gate = module_from_spec(spec)
with patch.object(sys, "path", [str(TOOLS), *sys.path]):
    spec.loader.exec_module(gate)


class PublicChecks(unittest.TestCase):
    def test_strict_support_and_extras_gate_cli_success(self):
        row = dict(strict=7, complete=7, support=10, abstained=5, negatives=5, ambiguous=1,
                   clarified=1, extra_links=0, links=9, extra={})
        gate.check_split(row, "stage", "dev", "v3_lexical")
        for change in (dict(strict=6), dict(negatives=4, abstained=4), dict(abstained=4),
                       dict(clarified=0), dict(extra_links=1), dict(extra={1: ["other"]}),
                       dict(links=0), dict(support=9)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                gate.check_split(dict(row, **change), "stage", "dev", "v3_lexical")
        with self.assertRaises(ValueError):
            gate.check_split(row, "stage", "dev", "v3_e5")

    def test_all_splits_and_primary_modes_required(self):
        from tests.relay_gate import MATRICES

        def response(*command):
            action = command[2]
            if action == "smoke":
                body = dict(status="passed", stale_links_withheld=2, graph_off_abstained=2)
            else:
                scope = "stage" if action == "evaluate" else action.removesuffix("-eval")
                body = dict(corpus=scope, matrix_sha256=MATRICES[scope][1], splits={})
                names = [command[3]] if action == "evaluate" else ["dev", "holdout"]
                for name in names:
                    size, floor, neg, amb = gate.FROZEN[scope][name]
                    row = dict(support=size, links=size, abstained=neg, negatives=neg, ambiguous=amb,
                               clarified=amb, extra_links=0, extra={})
                    body["splits"][name] = dict(v3_e5=dict(row, strict=size, complete=size),
                                                v3_lexical=dict(row, strict=floor, complete=floor))
            return CompletedProcess(command, 0, stdout=json.dumps(body))

        stats = {}
        with patch.object(gate, "python", side_effect=response) as runner:
            gate.regression(stats)
        self.assertEqual(runner.call_count, 6)
        rows = stats["regression"]
        self.assertEqual(len(rows), 8)
        for lane, minimum in (("v3_lexical", 56), ("v3_e5", 83)):
            self.assertEqual(sum(r[lane]["strict"] for r in rows.values()), minimum)

    def test_skipped_or_undiscovered_graph_checks_stop_verification(self):
        ok = (b"test_graph_sample (a.b) ... ok\n"
              b"test_pinned_authorized_paths_and_immutable_replay (a.b) ... ok\n"
              b"test_real_reusable_ranker (a.b) ... ok\n"
              b"test_reversed_clarification_is_equivalent (a.b) ... ok\n"
              b"Ran 4 tests in 1.0s\n\nOK\n")
        self.assertEqual(gate.suite_count(ok), 4)
        for bad in (ok.replace(b"OK", b"OK (skipped=1)"), ok.replace(b"test_graph_sample", b"other"),
                    b"Ran 0 tests in 0s\nOK\n"):
            with self.assertRaises(ValueError):
                gate.suite_count(bad)

    def test_public_failure_leaves_pack_unopened(self):
        args = ["--pack", "unopened", "--manifest-sha256", "a"*64, "--cases-sha256", "b"*64]
        with patch.object(gate, "public_checks", side_effect=ValueError("private")), \
                patch.object(gate, "paired") as paired, patch("builtins.print") as output:
            self.assertEqual(gate.main(args), 2)
        paired.assert_not_called()
        self.assertEqual(json.loads(output.call_args.args[0])["error"], "ValueError")
        self.assertNotIn("private", str(output.call_args))
        self.assertNotIn("unopened", str(output.call_args))

    def test_unknown_error_classes_cannot_expose_input(self):
        with patch.object(gate, "public_checks", side_effect=type("private", (Exception,), {})()), \
                patch("builtins.print") as output:
            self.assertEqual(gate.main([]), 2)
        self.assertEqual(json.loads(output.call_args.args[0])["error"], "Exception")
        self.assertNotIn("private", str(output.call_args))

    def test_worktree_model_override_and_default_are_checked(self):
        for value, expected in (("", gate.kit.OUT / "models"), ("shared", Path("shared"))):
            with self.subTest(value=value), patch.dict(os.environ, NEAT_MODEL_DIR=value), \
                    patch.object(gate.kit, "checked", return_value=expected) as checked:
                self.assertEqual(gate.models_dir(), expected)
                checked.assert_called_once_with(expected, True)
        with patch.dict(os.environ, NEAT_MODEL_DIR="missing"), \
                patch.object(gate.kit, "checked", side_effect=ValueError), self.assertRaises(ValueError):
            gate.models_dir()

    def test_only_semantic_lane_uses_verified_model_override(self):
        result = CompletedProcess([], 0, stdout=b"{}", stderr=b"")
        with patch.object(gate, "models_dir", return_value=Path("shared")) as models, \
                patch.object(gate, "python", return_value=result) as child, \
                patch.object(Path, "open", mock_open()):
            for lane in gate.LANES:
                gate.run_lane(Path("unused"), Path("example"), lane)
        models.assert_called_once_with()
        prefix = ("tools/verify_handoff.py", "--pack", "example")
        self.assertEqual([c.args for c in child.call_args_list], [prefix, (*prefix, "--models", "shared")])

    def test_requires_seals_and_exact_options_before_public_checks(self):
        with patch.object(gate, "public_checks") as checks, patch("builtins.print"):
            for args in (["--pack", "unopened"], ["--manifest-sha256", "a"*64],
                         ["--pack", "x", "--manifest-sha256", "a"*64, "--cases-sha256", "y"*64]):
                self.assertEqual(gate.main(args), 2)
            checks.assert_not_called()


class PairedChecks(unittest.TestCase):
    def setUp(self):
        self.commit = "c"*40
        self.enterContext(patch.object(gate.kit, "revision", return_value=self.commit))
        self.inputs = {"manifest.json": "a"*64, "cases.json": "b"*64}
        self.good = dict(lane="v3_lexical", stage="done", passed=True, support=2, complete=2,
                         ambiguous=1, clarified=1, negatives=1, abstained=1, failed_cases=[],
                         revocation_checked=True, reopened_links=3, extra_links=0,
                         model={}, inputs=self.inputs, revision=dict(commit=self.commit, dirty=False))
        self.e5 = dict(self.good, lane="v3_e5", model=gate.kit.MODELS)

    def test_pass_cannot_hide_a_miss_or_missing_control(self):
        gate.validate(self.good, 0, "v3_lexical", self.commit, self.inputs)
        gate.validate(self.e5, 0, "v3_e5", self.commit, self.inputs)
        for change in (dict(complete=1), dict(negatives=0, abstained=0), dict(clarified=0),
                       dict(ambiguous=0, clarified=0), dict(extra_links=1), dict(abstained=0),
                       dict(revocation_checked=False), dict(reopened_links=0), dict(stage="graph"),
                       dict(failed_cases=[1]), dict(lane="v3_lexical"), dict(model={}),
                       dict(inputs={}), dict(revision=dict(commit=self.commit, dirty=True)),
                       dict(revision=dict(commit="e"*40, dirty=False))):
            with self.subTest(change=change), self.assertRaises(ValueError):
                gate.validate(dict(self.e5, **change), 0, "v3_e5", self.commit, self.inputs)

    def test_completed_miss_preserved_and_second_lane_runs_once(self):
        miss = dict(self.good, complete=1, passed=False,
                    failed_cases=[dict(n=2, mode="support", status="abstained")])
        self.assertFalse(gate.validate(miss, 1, "v3_lexical", self.commit, self.inputs))
        with self.assertRaises(ValueError):
            gate.validate(miss, 0, "v3_lexical", self.commit, self.inputs)
        results = [(1, miss), (0, self.e5)]
        with patch.object(gate, "reserve") as reserve, \
                patch.object(gate, "run_lane", side_effect=results) as invoke:
            stats = {"commit": self.commit}
            self.assertFalse(gate.paired(Path("unused"), self.inputs, stats))
            reserve.assert_called_once()
            self.assertEqual(invoke.call_count, 2)
            self.assertEqual(stats["lanes"]["v3_lexical"]["complete"], 1)
            self.assertEqual(stats["lanes"]["v3_e5"]["complete"], 2)

    def test_different_input_or_population_cannot_pass_pair(self):
        for changed in (dict(inputs={"cases.json": "d"*64}), dict(negatives=2, abstained=2)):
            results = [(0, self.good), (0, dict(self.e5, **changed))]
            with patch.object(gate, "reserve"), patch.object(gate, "run_lane", side_effect=results), \
                    self.assertRaises(ValueError):
                gate.paired(Path("unused"), self.inputs, {"commit": self.commit})

    def test_wrong_seal_blocks_before_reservation(self):
        with patch.object(gate, "read_seal", return_value=dict(self.inputs, **{"cases.json": "e"*64})), \
                patch.object(gate.kit, "checked") as target, self.assertRaises(ValueError):
            gate.reserve(Path("unused"), self.inputs)
        target.assert_not_called()

    def test_refused_reservation_or_operational_failure_stops_pair(self):
        with patch.object(gate, "reserve", side_effect=FileExistsError), \
                patch.object(gate, "run_lane") as invoke, self.assertRaises(FileExistsError):
            gate.paired(Path("unused"), self.inputs, {"commit": self.commit})
        invoke.assert_not_called()
        with patch.object(gate, "reserve"), patch.object(gate, "run_lane",
                return_value=(1, dict(self.good, passed=False, stage="graph"))) as invoke, \
                self.assertRaises(ValueError):
            gate.paired(Path("unused"), self.inputs, {"commit": self.commit})
        self.assertEqual(invoke.call_count, 1)
