"""R54. Synthetic subprocess, preflight and one-shot controls. Never use an operator pack."""
from hashlib import sha256
import json
from pathlib import Path
from subprocess import CalledProcessError, CompletedProcess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from neat import core, fixtures

TOOLS = Path(__file__).resolve().parents[1] / "tools"
with patch.object(sys, "path", [str(TOOLS), *sys.path]):
    import check_card6d as check
    import cold_replay
    import package

COMMIT = "a" * 40
RUN = "b" * 32
IMAGES = {"ingest": "c" * 64, "search": "d" * 64}
PINS = {"manifest.json": "e" * 64, "cases.json": "f" * 64}
COUNTS = dict(support=20, ambiguous=5, negatives=11)


def grade(n=20):
    return dict(COUNTS, complete=n, clarified=5, abstained=11, reopened_links=25,
                extra_links=0, revocation_checked=True, passed=n == 20)


def evaluation():
    evidence = dict(authorization_checked=True, wrong_evidence=0, wrong_parts=0, unsupported_answers=0,
                    gold_seeds=23, gold_parts=57, candidate_seed_hits=23, candidate_part_hits=57,
                    candidate_seed_complete=18, candidate_part_complete=18,
                    cold_us=750, warm_p50_us=500, warm_p95_us=725)
    rows = {mode: dict(grade(n), support=18, negatives=13, abstained=13, reopened_links=57-(18-n),
                       exact_evidence=n, missing_parts=18-n, **evidence)
            for mode, n in (("v3_lexical", 14), ("v3_e5", 17))}
    return dict(commit=COMMIT, stage="done", review=True,
                lanes=rows)


def regression():
    results = {}
    for scope, splits in check.gate.FROZEN.items():
        for name, (total, minimum, neg, amb) in splits.items():
            row = dict(links=total, abstained=neg, clarified=amb)
            results[f"{scope}/{name}"] = dict(v3_lexical=dict(row, strict=minimum),
                                            v3_e5=dict(row, strict=total))
    return results


class Public(unittest.TestCase):
    def test_distinct_offline_builds_and_package_closure(self):
        for role in IMAGES:
            with patch.object(check.kit, "run") as runner, patch.object(check.kit, "inspect") as inspect:
                check.build(role, Path("cache"), RUN)
                args = runner.call_args.args
                self.assertTrue({"--pull=never", "--network=none", "--http-proxy=false"} <= set(args))
                self.assertEqual(args[args.index("--target") + 1], role)
                tag = f"localhost/neat-{role}:card6d-{RUN}"
                self.assertEqual(args[args.index("-t") + 1], tag)
                self.assertEqual("--build-context" in args, role == "search")
                inspect.assert_called_once_with(role, tag)
        self.assertEqual(set(package.MODULES), set(check.kit.MODULES))
        self.assertTrue({"plan", "evidence"} <= set(package.MODULES))
        recipe = (check.kit.ROOT / "Containerfile").read_bytes()
        allowed = (check.kit.ROOT / ".containerignore").read_text().splitlines()
        for module in package.MODULES:
            self.assertIn(f"!neat/{module}.py", allowed)
            self.assertEqual(recipe.count(f"neat/{module}.py".encode()), 2)
        with TemporaryDirectory() as tmp:
            (Path(tmp) / "Containerfile").write_bytes(recipe)
            cold_replay.offline_ingest(Path(tmp))
            self.assertIn("--no-download", (Path(tmp) / "Containerfile.ingest").read_text())

    def test_dropped_or_duplicate_test_cannot_hide_in_larger_suite(self):
        old = ["test_old.Prior.test_one", "test_old.Prior.test_two"]
        added = {"test_gate6d.Current.test_three", "test_card6d.Current.test_four"}

        def suite(ids, ending="OK"):
            lines = [f"{name.split('.')[-1]} ({name}) ... ok" for name in ids]
            return CompletedProcess([], 0, stderr=("\n".join(
                lines + [f"Ran {len(ids)} tests in 1.0s", "", ending, ""])).encode())

        digest = sha256("\n".join(old).encode()).hexdigest()
        with patch.object(check, "BASE_TESTS", 2), patch.object(check, "BASE_IDS", digest), \
                patch.object(check, "added_tests", return_value=added), \
                patch.object(check.gate, "suite_count", return_value=4):
            stats = {}
            check.check_suite(stats, suite([*old, *added]))
            self.assertEqual(stats["tests"], 4)
            for ids in ([old[0], old[0], *added], [old[0], "test_other.Other.test_x", *added],
                        [*old, *added][:3] + ["test_gate6d.Current.test_x"]):
                with self.assertRaises(ValueError):
                    check.check_suite({}, suite(ids))

    def test_failed_suite_records_only_known_methods_in_new_file(self):
        suite = CompletedProcess([], 1, stderr=(
            b"ERROR: test_review_e5 (module.Review.test_review_e5) (q='private')\n"
            b"FAIL: test_undisclosed (unknown)\n"))
        with patch.object(check, "save") as save, self.assertRaises(CalledProcessError):
            check.check_suite(dict(commit=COMMIT, run=RUN), suite)
        save.assert_called_once_with(check.kit.OUT / "card6d-graph-failure.json",
                                     dict(commit=COMMIT, run=RUN, returncode=1, failed=["test_review_e5"]))

    def test_public_child_threshold_pins_types_and_totals(self):
        def invoke(report, code=0):
            proc = CompletedProcess([], code, stdout=core.canonical(report), stderr=b"")
            with patch.object(check.gate, "python", return_value=proc) as run:
                result = check.evaluate(COMMIT)
            run.assert_called_once_with("tools/evaluate6d.py")
            return result

        row = evaluation()
        row["lanes"]["v3_e5"]["unapproved"] = "private"
        accepted = invoke(row)
        self.assertNotIn("private", str(accepted))
        self.assertEqual(accepted["lanes"]["v3_e5"]["warm_p95_us"], 725)
        for change in (dict(commit="b"*40), dict(stage="failed"), dict(review=False), dict(review=1)):
            with self.assertRaises(ValueError):
                invoke(dict(row, **change))
        for change in (dict(complete=16), dict(complete=21), dict(passed=True),
                       dict(ambiguous=4), dict(clarified=4), dict(abstained=10), dict(extra_links=1),
                       dict(reopened_links=0), dict(revocation_checked=1), dict(support=20.0),
                       dict(authorization_checked=False), dict(warm_p50_us=True), dict(candidate_part_hits=58),
                       dict(exact_evidence=16), dict(unsupported_answers=1), dict(wrong_parts=1),
                       dict(reopened_links=20), dict(warm_p95_us=490)):
            with self.subTest(change=change), patch.dict(row["lanes"]["v3_e5"], change), \
                    self.assertRaises(ValueError):
                invoke(row)
        row["lanes"]["v3_e5"]["complete"] = 16
        row["lanes"]["v3_e5"]["exact_evidence"] = 16
        row["lanes"]["v3_e5"]["missing_parts"] = 2
        row["lanes"]["v3_e5"]["reopened_links"] = 55
        row["review"] = False
        self.assertFalse(invoke(row, 1)["review"])
        with self.assertRaises(ValueError):
            invoke(row, 0)

    def test_regression_receipt_cannot_drop_split_or_swap_scores(self):
        rows = regression()
        check.regression_floor(rows)
        for lane in check.gate.LANES:
            row = rows["stage/dev"][lane]
            for field in ("strict", "links", "clarified", "abstained"):
                with patch.dict(row, {field: 0}), self.assertRaises(ValueError):
                    check.regression_floor(rows)
        rows.pop("valve/holdout")
        with self.assertRaises(ValueError):
            check.regression_floor(rows)

    def test_bounded_failure_no_private_output_or_second_public_start(self):
        with TemporaryDirectory() as temp, patch.object(check.kit, "OUT", Path(temp)), \
                patch.object(check, "preflight", return_value=Path(temp)), \
                patch.object(check.gate, "python", side_effect=type("private", (Exception,), {})()) as child, \
                patch("builtins.print") as report:
            self.assertEqual(check.main(["--commit", COMMIT]), 2)
            self.assertNotIn("private", str(report.call_args))
            self.assertTrue((Path(temp) / "card6d-started.json").is_file())
            blocked = Path(temp) / "card6d-blocked.json"
            initial = blocked.read_bytes()
            self.assertEqual(set(json.loads(initial)), {"commit", "run", "stage", "error", "result"})
            self.assertNotIn(b"private", initial)
            self.assertEqual(check.main(["--commit", COMMIT]), 2)
            self.assertEqual(blocked.read_bytes(), initial)
            child.assert_called_once()
            self.assertFalse((Path(temp) / "card6d-public.json").exists())


class Projection(unittest.TestCase):
    def setUp(self):
        self.pack = Path(self.enterContext(TemporaryDirectory())) / "synthetic"
        self.pdfs = self.pack / "pdfs"
        self.pdfs.mkdir(parents=True)
        docs = {}
        for n, title in enumerate(("north", "south", "east"), 1):
            quote = f"Figure K{n}: {title} gantry."
            raw = fixtures._draw([(str(n), [quote])])
            (self.pdfs / f"{title}.pdf").write_bytes(raw)
            asset = dict(key=f"K{n}", kind="figure", parts=[dict(index=0, quote=quote)])
            docs[title] = dict(source=sha256(raw).hexdigest(), labels=[str(n)], assets=[asset])
        self.doc = dict(schema=2, scope="gantry", edition="r1", documents=docs)
        self.cases = [dict(question=f"Find gantry {n}", mode=mode, expected=keys)
                      for n, (mode, keys) in enumerate(
                          [("support", ["K1"])] * 20 + [("ambiguous", ["K1", "K2"])] * 5
                          + [("abstain", [])] * 11)]

    def write(self):
        pins = {}
        for name, obj in (("manifest.json", self.doc), ("cases.json", self.cases)):
            raw = core.canonical(obj)
            (self.pack / name).write_bytes(raw)
            pins[name] = sha256(raw).hexdigest()
        return pins

    def test_real_projection_requires_printed_support_before_reservation(self):
        self.assertEqual(check.project(self.pack, self.write()), COUNTS)
        self.doc["documents"]["east"]["assets"][0]["parts"][0]["quote"] += " fabricated"
        with self.assertRaises(ValueError):
            check.project(self.pack, self.write())

    def test_preflight_rejects_wrong_mode_population_digest_and_inventory(self):
        pins = self.write()
        for name in pins:
            with patch.dict(pins, {name: "0"*64}), self.assertRaises(ValueError):
                check.project(self.pack, pins)
        self.cases[20:25] = self.cases[:5]
        with self.assertRaises(ValueError):
            check.project(self.pack, self.write())
        self.cases[20:25] = [dict(question=f"Choose {i}", mode="ambiguous",
                                  expected=["K1", "K2"]) for i in range(5)]
        (self.pdfs / "extra.pdf").write_bytes(b"unexpected")
        with self.assertRaises(ValueError):
            check.project(self.pack, self.write())


class Guard(unittest.TestCase):
    def setUp(self):
        self.cache = Path(self.enterContext(TemporaryDirectory()))
        self.out = self.cache / "checkout" / "out"
        self.pack = self.out / "operator6d"
        self.pack.mkdir(parents=True)
        self.folder = self.cache / "card6d-sealed"
        self.enterContext(patch.object(check.kit, "OUT", self.out))
        self.enterContext(patch.object(check, "preflight", return_value=self.cache))
        self.enterContext(patch.object(check.kit, "revision", return_value=COMMIT))
        self.enterContext(patch.object(check.kit, "inspect", side_effect=lambda role, tag: IMAGES[role]))
        self.enterContext(patch.object(check.kit, "check_reader"))
        self.project = self.enterContext(patch.object(check, "project", return_value=COUNTS))
        self.verify = self.enterContext(patch.object(check, "population", return_value=COUNTS))
        self.lane = self.enterContext(patch.object(check.gate, "run_lane", side_effect=self.run_lane))
        self.report = self.enterContext(patch("builtins.print"))
        reader = self.out / "reader.zip"
        reader.write_bytes(b"reader")
        self.prior = dict(commit=COMMIT, stage="done", result="public_only", run=RUN, images=IMAGES,
                          reader_sha256=check.kit.digest(reader), tests=234 + len(check.added_tests()),
                          regression=regression(), evaluation=evaluation())
        self.freeze()

    def freeze(self):
        public = self.out / "card6d-public.json"
        public.write_bytes(core.canonical(self.prior))
        seal = self.out / "card6d-author.json"
        seal.write_bytes(core.canonical(dict(commit=COMMIT, public_sha256=check.kit.digest(public),
                                             manifest=PINS["manifest.json"], cases=PINS["cases.json"])))
        self.digest = check.kit.digest(seal)

    def run_lane(self, folder, pack, lane):
        self.assertTrue((folder / "started.json").is_file())
        self.assertEqual(folder, self.folder)
        self.assertEqual(pack, self.pack)
        return 0, dict(grade(), lane=lane, stage="done", inputs=PINS,
                       model=check.kit.MODELS if lane == "v3_e5" else {},
                       revision=dict(commit=COMMIT, dirty=False), failed_cases=[])

    def invoke(self, mode):
        return check.main(["--commit", COMMIT, mode, self.digest])

    def test_public_miss_bad_seal_or_image_blocks_before_pack_access(self):
        for change in (dict(commit="b"*40), dict(result="misses"), dict(tests=234),
                       dict(reader_sha256="0"*64), dict(images=dict(IMAGES, search="0"*64)),
                       dict(evaluation=dict(evaluation(), review=False))):
            with self.subTest(change=change), patch.dict(self.prior, change):
                self.freeze()
                self.assertEqual(self.invoke("--preflight"), 2)
        self.freeze()
        self.digest = "0"*64
        self.assertEqual(self.invoke("--preflight"), 2)
        self.project.assert_not_called()
        self.assertFalse(self.folder.exists())

    def test_projection_error_or_missing_preflight_never_reserves(self):
        self.assertEqual(self.invoke("--seal-sha256"), 2)
        self.project.side_effect = ValueError("private")
        self.assertEqual(self.invoke("--preflight"), 2)
        self.assertNotIn("private", str(self.report.call_args))
        self.lane.assert_not_called()
        self.assertFalse(self.folder.exists())

    def test_preflight_bound_to_receipt_and_population_rechecked_before_spending(self):
        self.assertEqual(self.invoke("--preflight"), 0)
        self.assertFalse(self.folder.exists())
        self.lane.assert_not_called()
        self.assertTrue((self.out / "card6d-preflight.json").is_file())
        self.project.return_value = dict(COUNTS, support=19)
        self.assertEqual(self.invoke("--seal-sha256"), 2)
        self.assertFalse(self.folder.exists())
        self.project.return_value = COUNTS
        self.prior["run"] = "e"*32
        self.freeze()
        self.assertEqual(self.invoke("--seal-sha256"), 2)
        self.assertFalse(self.folder.exists())

    def test_only_two_perfect_lanes_can_pass(self):
        self.assertEqual(self.invoke("--preflight"), 0)
        self.assertEqual(self.invoke("--seal-sha256"), 0)
        self.assertEqual(self.lane.call_count, 2)
        self.assertTrue((self.folder / "result.json").is_file())
        self.assertEqual(self.invoke("--seal-sha256"), 2)
        self.assertEqual(self.lane.call_count, 2)

    def test_miss_does_not_skip_other_mode_or_permit_repeat(self):
        def lane(folder, pack, mode):
            _, report = self.run_lane(folder, pack, mode)
            if mode == "v3_lexical":
                report.update(complete=19, passed=False,
                              failed_cases=[dict(n=1, mode="support", status="abstained")])
                return 1, report
            return 0, report

        self.lane.side_effect = lane
        self.assertEqual(self.invoke("--preflight"), 0)
        self.assertEqual(self.invoke("--seal-sha256"), 1)
        self.assertEqual([call.args[2] for call in self.lane.call_args_list], list(check.gate.LANES))
        stored = json.loads((self.folder / "result.json").read_bytes())
        self.assertTrue(stored["review"])
        self.assertEqual(stored["result"], "misses")
        self.assertEqual(self.invoke("--seal-sha256"), 2)
        self.assertEqual(self.lane.call_count, 2)

    def test_interruption_spends_reservation_even_before_any_lane_receipt(self):
        self.assertEqual(self.invoke("--preflight"), 0)
        self.lane.side_effect = KeyboardInterrupt()
        self.assertEqual(self.invoke("--seal-sha256"), 2)
        self.assertTrue((self.folder / "started.json").is_file())
        self.assertEqual(self.invoke("--seal-sha256"), 2)
        self.lane.assert_called_once()

    def test_changed_input_between_lanes_stops_without_retry(self):
        self.assertEqual(self.invoke("--preflight"), 0)
        self.verify.side_effect = [COUNTS, ValueError("changed")]
        self.assertEqual(self.invoke("--seal-sha256"), 2)
        self.lane.assert_called_once()
        self.assertEqual(self.invoke("--seal-sha256"), 2)
        self.lane.assert_called_once()
