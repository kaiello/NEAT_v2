"""R49 control tests. These use synthetic metadata only, never a sealed pack."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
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

    def test_diagnostics_are_bounded(self):
        for exc, label in ((ValueError("private"), "ValueError"),
                           (FileExistsError("private"), "FileExistsError"),
                           (type("private", (Exception,), {})(), "Exception")):
            with patch.object(sys, "argv", ["check", "--commit", "a" * 40]), \
                    patch.object(check, "preflight", side_effect=exc), patch("builtins.print") as out:
                self.assertEqual(check.main(), 2)
                self.assertEqual(json.loads(out.call_args.args[0]),
                                 dict(stage="checkout", result="blocked", error=label))

    def test_suite_failure_keeps_only_public_test_names(self):
        stats = dict(commit="a" * 40, run="b" * 32)
        errors = (b"ERROR: test_wind_e5 (module.Selection.test_wind_e5) (question='private')\r\n"
                  b"ERROR: test_wind_e5 (module.Selection.test_wind_e5)\n"
                  b"FAIL: test_review_e5 (module.Review.test_review_e5)\n"
                  b"ERROR: test_private (unknown)\nRuntimeError: private\n")
        suite = subprocess.CompletedProcess(["worker"], 1, stderr=errors)
        with patch.object(check, "save") as save, self.assertRaises(subprocess.CalledProcessError):
            check.check_suite(stats, suite)
        save.assert_called_once_with(check.kit.OUT / "card6c-graph-failure.json",
                                     dict(stats, returncode=1, failed=["test_review_e5", "test_wind_e5"]))

    def test_suite_failure_preserves_primary_error_and_prior_record(self):
        stats = dict(commit="a" * 40, run="b" * 32)
        suite = subprocess.CompletedProcess(["worker"], 3, stderr=b"unrecognized failure")
        with patch.object(check, "save", side_effect=FileExistsError) as save, \
                self.assertRaises(subprocess.CalledProcessError) as caught:
            check.check_suite(stats, suite)
        self.assertEqual(caught.exception.returncode, 3)
        self.assertEqual(save.call_args.args[1]["failed"], [])
        with patch.object(check, "save") as save, self.assertRaises(ValueError):
            check.check_suite(stats, subprocess.CompletedProcess(["worker"], 0, stderr=b"OK (skipped=1)"))
        save.assert_not_called()

    def test_inventory_lock_and_complete_digest_path_pairs(self):
        kit = check.kit
        root = Path("cache")
        pins = {"debs/a.deb": "f" * 64, "debs/b.deb": "2" * 64, "wheels/c.whl": "b" * 64}
        rows = kit.sums(pins).splitlines(keepends=True)
        first, second, third = rows

        def inventory(folder, suffix):
            return {Path(k).name: v for k, v in pins.items() if k.endswith("." + suffix)}

        def verify(raw, expected=None):
            lock = expected or sha256(raw).hexdigest()
            with patch.object(kit, "inventory", side_effect=inventory), \
                    patch.object(kit, "checked", side_effect=lambda p: p), \
                    patch.object(kit, "digest", return_value=sha256(raw).hexdigest()), \
                    patch.object(Path, "read_bytes", return_value=raw):
                return kit.ingest_files(root, lock)

        for raw in (b"".join(rows), b"".join(reversed(rows))):
            self.assertEqual(verify(raw), {"SHA256SUMS": sha256(raw).hexdigest(), **pins})
        with self.assertRaises(ValueError):
            verify(b"".join(rows), sha256(b"".join(reversed(rows))).hexdigest())
        for raw in (first + second, first + first + third, first + second + third + first,
                    first[:64] + second[64:] + second[:64] + first[64:] + third):
            with self.assertRaises(ValueError):
                verify(raw)
