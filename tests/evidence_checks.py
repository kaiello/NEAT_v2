"""R69. Exercise the CLI receipt boundary with the standard library alone."""
from hashlib import sha256
import unittest

from tools.cloud_evidence import aggregate, benchmark_mismatch, observe


def pavilion(edition):
    return dict(id="pavilion/manual", edition=edition, size=12345, sha256="a" * 64)


class Evidence(unittest.TestCase):
    def test_observed_input(self):
        raw = b"%PDF-synthetic\n%%EOF"
        self.assertEqual(observe("pavilion/manual", "r1", raw),
                         dict(pavilion("r1"), size=len(raw), sha256=sha256(raw).hexdigest()))
        with self.assertRaises(ValueError):
            observe("unknown", "r1", raw)

    def test_stage_requires_frozen_original_and_separates_mismatch(self):
        source = dict(id="stage", edition="r1", size=23112,
                      sha256="dba1b67b79a2e8e3a16b44d108e7a283cf5e8adc08af082b0c2f2c7d182baaf5")
        row = dict(input=source, passed=True, matches_pin=True, stage="done", cold_us=5, warm_n=20,
                   warm_p50_us=2, warm_p95_us=3, warm_searches_per_second=1.5,
                   process_peak_rss_kib=1000, readbacks=42)
        self.assertEqual(aggregate("benchmark", row)["input"], source)
        for change in (dict(size=23113), dict(sha256="f" * 64)):
            bad = dict(row, input=dict(source, **change))
            with self.assertRaises(ValueError):
                aggregate("benchmark", bad)
            mismatch = benchmark_mismatch(dict(bad, passed=False, matches_pin=False))
            self.assertEqual(mismatch["input"], bad["input"])
            self.assertIs(mismatch["matches_pin"], False)
            with self.assertRaises(ValueError):
                benchmark_mismatch(dict(row, passed=False, matches_pin=False))
        for change in (dict(warm_n=20.0), dict(warm_p95_us=True),
                       dict(warm_searches_per_second=float("inf")), dict(matches_pin=1)):
            with self.assertRaises(ValueError):
                aggregate("benchmark", dict(row, **change))

    def test_synthetic_requires_both_editions_and_filters_unlisted_fields(self):
        editions = {}
        for edition, n in (("r1", 9), ("r2", 10)):
            editions[edition] = dict(input=pavilion(edition), complete=True, coverage_complete=True,
                                     relations_complete=True, pages=n, expected_pages=n, page_pixels=n,
                                     matched=11, discovered=11, expected=11, verified_crops=9,
                                     fallbacks=2, continuations=1, wrong_boxes=0, inventory_ms=50,
                                     verification_ms=55, min_iou=.98, mean_iou=.99, extra="omit")
        row = dict(command="synthetic", complete=True, editions=editions)
        for name in ("synthetic", "synthetic-O"):
            got = aggregate(name, row)["editions"]
            self.assertEqual(got["r2"]["input"], pavilion("r2"))
            self.assertEqual(got["r1"]["verified_crops"], 9)
            self.assertNotIn("extra", got["r1"])
        for change in (dict(input=pavilion("r1")), dict(pages=9), dict(continuations=True),
                       dict(verified_crops=8), dict(complete=1), dict(inventory_ms="bad")):
            with self.assertRaises(ValueError):
                aggregate("synthetic", dict(row, editions=dict(editions, r2=dict(editions["r2"], **change))))

    def test_portable_checks_binding_counts_and_retry(self):
        row = dict(input=pavilion("r1"), command="portable", assets=2, pages=2, relations=3,
                   pointer_bytes=376, validated_retry=True, single_page=True)
        self.assertEqual(aggregate("portable-O", row), row)
        for change in (dict(input=dict(row["input"], id="other")), dict(validated_retry=1),
                       dict(input=dict(row["input"], sha256="bad")), dict(input=dict(row["input"], size=True)),
                       dict(single_page=False), dict(pointer_bytes=2049), dict(relations=2)):
            with self.assertRaises(ValueError):
                aggregate("portable", dict(row, **change))

    def test_reader_and_smoke_reject_bool_integer_substitution(self):
        lane = dict(searches=3, reopened=6, regions=6, scorer_calls=0)
        row = dict(lanes=dict(lexical=lane, e5=dict(lane, scorer_calls=2)),
                   denied=5, rollback=True, revoked=True, command="reader")
        self.assertEqual(aggregate("reader-O", row), row)
        with self.assertRaises(ValueError):
            aggregate("reader", dict(row, rollback=1))
        history = [dict(generation=n, edition=e, pages=p, labels=["B-1", "B-2"])
                   for n, e, p in ((1, "r1", [3, 4]), (2, "r2", [4, 5]), (3, "r1", [3, 4]))]
        verified = dict(SEE_ALSO=2, REFERENCES=3, B16A=1, B16B=1, B16C=1, T4=2, I4=1, marker=1)
        smoke = dict(status="passed", stale_links_withheld=2, graph_off_abstained=2,
                     history=history, verified=verified)
        self.assertEqual(aggregate("smoke", smoke), dict(generations=3, stale_links_withheld=2))
        history[0]["generation"] = True
        with self.assertRaises(ValueError):
            aggregate("smoke", smoke)
