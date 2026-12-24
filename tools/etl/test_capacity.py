"""Independent synthetic capacity controls for R01–R04 and R61–R67."""
from collections import Counter
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from .check import prepare_collection

prepare_collection()

from neat.core import canonical, decode
from tests.card8a_occurrences import sheets

from tools.assets8a import contract
from . import capacity as cap, scale_fixture as fixture
from .pipeline import Objects


class Fixture(unittest.TestCase):
    def test_optional_peak_memory(self):
        code = """import sys
sys.modules["resource"] = None
from tools.etl.hybrid import atlas
if atlas.cap._peaks() != (None, None):
    raise ValueError("unavailable process metrics")
"""
        subprocess.run([sys.executable, "-B", *(["-O"] if not __debug__ else []), "-c", code],
                       check=True, timeout=30)
        with patch("sys.platform", "win32"):
            self.assertEqual(cap._peaks(), (None, None))
        resource = Mock(RUSAGE_SELF=0, RUSAGE_CHILDREN=1)
        resource.getrusage.side_effect = [Mock(ru_maxrss=187), Mock(ru_maxrss=314)]
        with patch.dict("sys.modules", resource=resource), patch("sys.platform", "linux"):
            self.assertEqual(cap._peaks(), (187, 314))

    def test_scale(self):
        raw = fixture.pdf()
        self.assertGreater(len(raw), 3 * 1024**2)
        self.assertLess(len(raw), 8 * 1024**2)
        self.assertEqual(raw, fixture.pdf())
        labels = fixture.labels()
        self.assertEqual((len(labels), labels.count(None), labels[0]), (190, 3, None))
        self.assertEqual(len({label for label in labels if label}), 187)
        self.assertEqual(labels, [None]*3 + [f"G-{n}" for n in range(1, 188)])
        captions = fixture.captions()
        self.assertNotIn(1, captions)
        self.assertIn(190, captions)
        parsed = {page: contract.parse(text) for page, text in captions.items()}
        self.assertEqual(Counter((kind, more) for kind, _, more in parsed.values()),
                         {("figure", False): 62, ("figure", True): 24,
                          ("table", False): 11, ("table", True): 5})
        self.assertEqual(parsed[17], ("figure", parsed[16][1], True))
        for n, (kind, name, more) in parsed.items():
            if more:
                self.assertEqual(parsed[n-1][:2], (kind, name))
        self.assertEqual(fixture.terms(1), [])
        terms = [t for n in range(1, 191) for t in fixture.terms(n)]
        self.assertEqual((len(terms), len(set(terms))), (1588, 1588))


class Windows(unittest.TestCase):
    def setUp(self):
        self.store = Objects(self.enterContext(TemporaryDirectory()))
        titles = ["Figure A1: Front.", "Figure A1 (continued): Back.",
                  "Table T1: Front.", "Table T1 (continued): Back."]
        self.raw = sheets(*titles)
        self.enterContext(patch.object(cap, "OCR", {}))
        self.enterContext(patch.multiple(fixture, pdf=lambda: self.raw, labels=lambda: [None]*4,
                                         terms=lambda n: [], captions=lambda: dict(enumerate(titles, 1))))

    def dispatch(self):
        self.pin = cap.plan(self.store, window=1)
        self.jobs = cap.tasks(self.store, self.pin)
        self.results = [cap.worker(task, None, store=self.store) for task in self.jobs]

    def test_limits_and_offsets(self):
        for opts in [dict(window=0), dict(window=17), dict(window=True), dict(max_mib=0),
                     dict(max_mib=17), dict(max_pages=193), dict(max_pages=3)]:
            with self.subTest(opts=opts), self.assertRaises(ValueError):
                cap.plan(self.store, **opts)
        with patch.object(fixture, "pdf", return_value=b"x" * (1024**2 + 1)), self.assertRaises(ValueError):
            cap.plan(self.store, max_mib=1)
        pin = cap.plan(self.store, window=3)
        jobs = cap.tasks(self.store, pin)
        self.assertEqual(jobs, [dict(plan=pin, offset=i) for i in (0, 3)])
        for i in (-1, 1, 4, True):
            with self.assertRaises(ValueError):
                cap.worker(dict(plan=pin, offset=i), None, store=self.store)
        with self.assertRaises(ValueError):
            cap.plan(self.store, window=2)

    def test_different_part_or_map_cannot_start_a_window(self):
        pin = cap.plan(self.store)
        job, = cap.tasks(self.store, pin)
        with patch.object(fixture, "labels", return_value=["G-1"]*4), self.assertRaises(ValueError):
            cap.worker(job, None, store=self.store)
        get = self.store.get

        def read(ref):
            if ref["key"].startswith("capacity/parts/"):
                return b"x" * len(self.raw)
            return get(ref)

        with patch.object(self.store, "get", side_effect=read), self.assertRaises(ValueError):
            cap.worker(job, None, store=self.store)
        self.assertIsNone(self.store.read(cap.SEAL))

    def test_no_partial_or_foreign_seal(self):
        self.dispatch()
        a, b, c, d = self.results
        other = Objects(self.enterContext(TemporaryDirectory()))
        pin = cap.plan(other, window=2)
        foreign = cap.worker(cap.tasks(other, pin)[0], None, store=other)
        for refs in ([a, b, c], [a, b, c, d, d], [a, b, b, d], [b, a, c, d], [foreign, b, c, d]):
            with self.subTest(refs=refs), self.assertRaises(ValueError):
                cap.assemble(self.store, self.pin, refs)
            self.assertIsNone(self.store.read(cap.SEAL))
        with patch.object(fixture, "captions", return_value={}), self.assertRaises(ValueError):
            cap.assemble(self.store, self.pin, self.results)
        self.assertIsNone(self.store.read(cap.SEAL))

    def test_join_retry_and_exact_original(self):
        self.dispatch()
        seal = cap.assemble(self.store, self.pin, self.results)
        self.assertEqual(self.store.read(cap.SEAL), dict(generation=1, ref=seal))
        root = decode(self.store.get(seal))
        rows = decode(self.store.get(root["assets"]))["rows"]
        self.assertEqual([r["page"] for r in rows], [1, 2, 3, 4])
        self.assertEqual([r["previous"] for r in rows], [None, rows[0]["id"], None, rows[2]["id"]])
        self.assertEqual(len({r["id"] for r in rows}), 4)
        for task, ref in zip(self.jobs, self.results, strict=True):
            self.assertLessEqual(max(len(canonical(task)), len(canonical(ref))), 2048)
            self.assertEqual(cap.worker(task, None, store=self.store), ref)
        link = dict(seal=seal, page=2, occurrence=rows[1]["id"])
        with patch.object(self.store, "get") as get, self.assertRaises(ValueError):
            cap.source(self.store, link, grants=set())
        get.assert_not_called()
        for wrong in (dict(page=1), dict(occurrence=rows[3]["id"]), dict(seal=self.pin)):
            with self.assertRaises(ValueError):
                cap.source(self.store, dict(link, **wrong), grants={cap.SCOPE})
        self.assertEqual(cap.source(self.store, link, grants={cap.SCOPE}), (self.raw, "#page=2"))
        with patch.object(self.store, "get", side_effect=ValueError), patch.object(self.store, "put") as put:
            with self.assertRaises(ValueError):
                cap.worker(self.jobs[0], None, store=self.store)
            with self.assertRaises(ValueError):
                cap.plan(self.store, window=1)
            put.assert_not_called()

    def test_unavailable_successful_window_cannot_be_recreated(self):
        self.dispatch()
        first = decode(self.store.get(self.results[0]))
        root = decode(self.store.get(first["pointer"]["root"]))
        missing = root["shards"][0]["ref"]
        get = self.store.get

        def read(ref):
            if ref == missing:
                raise ValueError("missing page")
            return get(ref)

        with patch.object(self.store, "get", side_effect=read), patch.object(self.store, "put") as put:
            with self.assertRaises(ValueError):
                cap.worker(self.jobs[0], None, store=self.store)
            with self.assertRaises(ValueError):
                cap.assemble(self.store, self.pin, self.results)
            put.assert_not_called()
        self.assertIsNone(self.store.read(cap.SEAL))


class AtlasCLI(unittest.TestCase):
    def test_serial_parallel_complete_and_identical(self):
        baseline = None
        for workers in (1, 4):
            command = [sys.executable, "-B", *(["-O"] if not __debug__ else []),
                       "-m", "tools.etl.capacity", "--workers", str(workers)]
            result = decode(subprocess.check_output(command, timeout=180))
            expected = dict(workers=workers, window=16, windows=12, pages=190, printed=187,
                            assets=102, terms=1588, continuations=29, cross_window=4, ocr=1, reads=190)
            self.assertEqual({k: result[k] for k in expected}, expected)
            self.assertLessEqual(max(result["max_event_bytes"], result["max_reply_bytes"]), 2048)
            self.assertLessEqual(result["seal_bytes"], 64 * 1024)
            self.assertGreater(result["source_bytes"], 3 * 1024**2)
            pair = result["source_sha256"], result["seal_sha256"], result["occurrences_sha256"]
            if baseline is None:
                baseline = pair
            self.assertEqual(pair, baseline)
