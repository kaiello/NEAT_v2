"""R49 control tests. These use synthetic metadata only, never a sealed pack."""
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "tools"), *sys.path]):
    import check_card6c as check


class Gate(unittest.TestCase):
    def test_review_floor_and_handoff_differ(self):
        lanes = {name: dict(complete=18, support=20, clarified=5, ambiguous=5, abstained=8,
                            negatives=8, extra_links=0, reopened_links=21,
                            revocation_checked=True, passed=False) for name in check.gate.LANES}
        self.assertTrue(check.review(lanes))
        for field, value in (("complete", 17), ("clarified", 4), ("abstained", 7), ("extra_links", 1),
                             ("reopened_links", 0), ("revocation_checked", False)):
            for mode in lanes:
                with self.subTest(mode=mode, field=field), patch.dict(lanes[mode], {field: value}):
                    self.assertEqual(check.review(lanes), mode == "v3_lexical" and field == "complete")

    def test_reservation_exists_or_raced(self):
        with patch.object(check.os.path, "lexists", return_value=True), patch.object(check.kit, "checked") as read:
            with self.assertRaises(ValueError):
                check.sealed({}, Path("cache"), Path("receipt"), "0" * 64)
            read.assert_not_called()
        folder = Mock()
        folder.mkdir.side_effect = FileExistsError
        with patch.object(check, "verify_population") as validation, patch.object(check.gate, "run_lane") as run:
            with self.assertRaises(FileExistsError):
                check.paired({}, folder, None, {})
            folder.mkdir.assert_called_once_with(mode=0o700, exist_ok=False)
            validation.assert_not_called()
            run.assert_not_called()

    def test_interrupted_run_spends_reservation(self):
        stats = dict(commit="a" * 40, public_sha256="b" * 64)
        folder = Path("reserved")
        with patch.object(check, "verify_population"), \
                patch.object(Path, "mkdir") as mkdir, patch.object(check, "save") as save, \
                patch.object(check.kit, "revision", return_value=stats["commit"]), \
                patch.object(check.gate, "read_seal", return_value={}), \
                patch.object(check.gate, "run_lane", side_effect=RuntimeError) as run:
            with self.assertRaises(RuntimeError):
                check.paired(stats, folder, Path("pack"), {})
            mkdir.assert_called_once_with(mode=0o700, exist_ok=False)
            self.assertEqual(save.call_args.args[0], folder / "started.json")
            run.assert_called_once_with(folder, Path("pack"), "v3_lexical")

    def test_offline_build_targets_never_replace_pilot(self):
        with patch.object(check.kit, "run") as run, patch.object(check.kit, "inspect") as inspect:
            for role in ("ingest", "search"):
                check.build(role, Path("cache"), "a" * 32)
                args = run.call_args.args
                self.assertIn("--pull=never", args)
                self.assertIn("--network=none", args)
                self.assertEqual(args[args.index("--target") + 1], role)
                tag = args[args.index("-t") + 1]
                self.assertEqual(tag, "localhost/neat-" + role + ":card6c-" + "a" * 32)
                self.assertEqual("--build-context" in args, role == "search")
                inspect.assert_called_with(role, tag)

    def test_partial_support_records_miss_and_keeps_second_lane(self):
        commit = "a" * 40
        stats = dict(commit=commit, public_sha256="b" * 64)
        pins = {"cases.json": "c" * 64, "manifest.json": "d" * 64}
        calls = []

        def lane(folder, pack, mode):
            calls.append(mode)
            semantic = mode == "v3_e5"
            return 1, dict(stage="done", lane=mode, inputs=pins, model=check.kit.MODELS if semantic else {},
                           revision=dict(commit=commit, dirty=False), support=20, complete=18 if semantic else 12,
                           ambiguous=4, clarified=4, negatives=8, abstained=8, extra_links=0, reopened_links=24,
                           revocation_checked=True, failed_cases=[{}], passed=False)

        with patch.object(check, "verify_population"), \
                patch.object(Path, "mkdir"), patch.object(check, "save"), \
                patch.object(check.kit, "revision", return_value=commit), \
                patch.object(check.gate, "read_seal", return_value=pins), \
                patch.object(check.gate, "run_lane", side_effect=lane):
            self.assertEqual(check.paired(stats, Path("reserved"), Path("pack"), pins), "misses")
        self.assertEqual(calls, ["v3_lexical", "v3_e5"])
        self.assertTrue(stats["review"])

    def test_changed_seal_does_not_reach_second_lane(self):
        stats = dict(commit="a" * 40, public_sha256="b" * 64)
        with patch.object(check, "verify_population"), \
                patch.object(Path, "mkdir"), patch.object(check, "save"), \
                patch.object(check.kit, "revision", return_value=stats["commit"]), \
                patch.object(check.gate, "read_seal", side_effect=[{}, {"changed": True}]), \
                patch.object(check.gate, "run_lane", return_value=(0, {})) as run:
            with self.assertRaises(ValueError):
                check.paired(stats, Path("reserved"), Path("pack"), {})
            self.assertEqual(run.call_count, 1)

    def test_population_binds_both_digests_and_requires_all_three_modes(self):
        inputs = {"manifest.json": "a" * 64, "cases.json": "b" * 64}
        cases = [dict(mode=k) for k in ("support", "ambiguous", "abstain")] * 10

        def read_pack(pack, *, inputs):
            inputs.update(pins)
            return {}, {1: None, 2: None, 3: None}, cases

        pins = inputs.copy()
        with patch.object(check.gate, "read_seal", return_value=inputs), \
                patch.dict(sys.modules, {"verify_handoff": Mock(read_pack=read_pack)}):
            check.verify_population(None, inputs)
            with patch.dict(pins, {"cases.json": "c" * 64}), self.assertRaises(ValueError):
                check.verify_population(None, inputs)
            cases = [dict(mode="support")] * 30
            with self.assertRaises(ValueError):
                check.verify_population(None, inputs)
