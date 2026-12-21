"""R28/R30. External pack checks, including a real graph run with a missed positive."""
from base64 import b64encode
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from neat import core, fixtures, valve

CLI = Path(__file__).resolve().parents[1] / "tools/verify_handoff.py"
spec = spec_from_file_location("verify_handoff", CLI)
verify = module_from_spec(spec)
with patch.object(sys, "path", [str(CLI.parent), *sys.path]):
    spec.loader.exec_module(verify)


def invoke(path, *args):
    run = subprocess.run([sys.executable, "-B", str(CLI), "--pack", str(path), *args],
                         capture_output=True, timeout=420)
    private = (str(path).encode(), b"private-test", b"B16", b"oceans", b"Traceback", b"ValueError")
    if run.stderr or any(token in run.stdout for token in private):
        raise AssertionError("unsanitized report")
    return run.returncode, json.loads(run.stdout)


class Pack(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())) / "private-test"
        self.pdfs = self.root / "pdfs"
        self.pdfs.mkdir(parents=True)
        raw, labels, assets = fixtures.sample("r1")
        self.pdf = self.pdfs / "one.pdf"
        self.pdf.write_bytes(raw)
        self.doc = dict(scope="sample", schema=1, edition="r1",
                        source=sha256(raw).hexdigest(), labels=labels, assets=assets)
        self.cases = [dict(question="Show B16A", mode="support", expected=["B16A"]),
                      dict(question="Show B16", mode="ambiguous", expected=["B16A", "B16B", "B16C"]),
                      dict(question="Crop B16A", mode="abstain", expected=[])]
        self.write()

    def write(self):
        (self.root / "manifest.json").write_bytes(core.canonical(self.doc))
        (self.root / "cases.json").write_bytes(core.canonical(self.cases))

    def inputs(self):
        return {name: sha256((self.root / name).read_bytes()).hexdigest()
                for name in ("manifest.json", "cases.json")}

    def test_schema_one_and_explicit_filename(self):
        for source in (self.doc["source"], {"file": self.pdf.name, "sha256": self.doc["source"]}):
            self.doc["source"] = source
            self.write()
            _, originals, cases = verify.read_pack(self.root)
            self.assertEqual(originals, {None: self.pdf.read_bytes()})
            self.assertEqual(cases, self.cases)

    def test_four_pdf_pins_and_exact_inventory(self):
        self.pdf.unlink()
        docs = {}
        for slug, (raw, labels, assets) in valve.sample().items():
            (self.pdfs / (slug + ".pdf")).write_bytes(raw)
            docs[slug] = dict(labels=labels, assets=assets,
                              source=dict(key=f"sources/valve/r1/{slug}.pdf", version="old",
                                          sha256=sha256(raw).hexdigest()))
        self.doc = dict(scope="valve", schema=2, edition="r1", documents=docs)
        self.cases = [dict(question="Show P8", mode="support", expected=["P8"])]
        self.write()
        _, originals, _ = verify.read_pack(self.root)
        self.assertEqual(originals.keys(), docs.keys())
        self.pdf.write_bytes(b"extra")
        with self.assertRaises(ValueError):
            verify.read_pack(self.root)
        self.pdf.unlink()
        (self.pdfs / "parts.pdf").write_bytes(originals["guide"])
        with self.assertRaises(ValueError):
            verify.read_pack(self.root)

    def test_bad_paths_cases_and_missing_pin_fail_before_launch(self):
        for value in (CLI.parent, CLI.parent.parent):
            with self.assertRaises(ValueError):
                verify.read_pack(value)
        good = self.doc["source"]
        for source in ("one.pdf", "0" * 64, dict(file="../one.pdf", sha256=good)):
            self.doc["source"] = source
            self.write()
            with self.assertRaises(ValueError):
                verify.read_pack(self.root)
        self.doc["source"] = good
        sample = self.cases[0]
        for bad in ([], self.cases[1:], [dict(sample, expected=[])], [dict(sample, expected=["B16A"]*2)],
                    [dict(sample, question="")], [dict(sample, mode="unknown")], [dict(sample, role="admin")]):
            self.cases = bad
            self.write()
            with self.assertRaises(ValueError):
                verify.read_pack(self.root)

    def test_failure_stdout_cannot_disclose_input(self):
        (self.root / "cases.json").write_bytes(b'{"private-test":')
        code, report = invoke(self.root)
        self.assertNotEqual(code, 0)
        self.assertFalse(report["passed"])
        self.assertEqual(report["stage"], "pack")
        self.assertEqual(report["inputs"], {})
        self.assertEqual(report["failed_cases"], [])
        self.assertEqual(report["lane"], "v3_lexical")
        self.assertEqual(report["model"], {})
        revision = report["revision"]
        self.assertEqual(set(revision), {"commit", "dirty"})
        self.assertRegex(revision["commit"], r"^(?:unknown|[0-9a-f]{40})$")
        self.assertIn(type(revision["dirty"]), (bool, type(None)))

    def test_model_preflight_receipts_use_original_bytes(self):
        for name in ("manifest.json", "cases.json"):
            with (self.root / name).open("ab") as stream:
                stream.write(b"\n")
        code, report = invoke(self.root, "--models", str(self.pdfs))
        self.assertNotEqual(code, 0)
        self.assertEqual(report["lane"], "v3_e5")
        self.assertEqual(report["inputs"], self.inputs())
        self.assertEqual(report["model"], {})
        self.assertEqual(report["stage"], "pack")
        code, report = invoke(self.root, "--semantic", "--models", str(self.pdfs))
        self.assertNotEqual(code, 0)
        self.assertEqual(report["stage"], "args")

    def test_clarifications_accept_only_exact_unordered_choices(self):
        expected = self.cases[1]["expected"]
        for choices, ok in ((expected[::-1], True), (expected[:-1], False),
                            (expected + expected[:1], False), (expected[:2] + ["T4"], False)):
            got = dict(status="ambiguous", candidates=choices)
            self.assertEqual(verify.matches_case(self.cases[1], got, set()), ok)

    def test_search_failure_retains_prior_misses_and_suppresses_bad_status(self):
        # Only the receipt logic runs here. The CLI tests below use the real graph.
        rt = verify.handlers.Runtime(None, "sample")
        index = dict(build="test", edition="r1", source={}, assets=self.doc["assets"])
        stats = dict(failed_cases=[], complete=0, clarified=0, abstained=0)
        head = dict(build="test", edition="r1", generation=1)
        replies = [dict(status="abstained"), dict(status="abstained"),
                   dict(status="ambiguous", candidates=["B16A", "B16B"]),
                   dict(status="private-test")]
        events = [dict(statusCode=200, body=json.dumps(body)) for body in replies]
        with patch.object(verify.handlers, "index", return_value=head), \
                patch.object(verify.handlers, "search", side_effect=events), self.assertRaises(ValueError):
            verify.exercise(rt, index, self.cases + self.cases[:1], {}, stats)
        self.assertEqual(stats["stage"], "search")
        self.assertEqual(stats["failed_cases"], [
            dict(n=1, mode="support", status="abstained"),
            dict(n=2, mode="ambiguous", status="abstained"),
            dict(n=3, mode="abstain", status="ambiguous"),
            dict(n=4, mode="support", status="error")])

    def test_revision_fallback_never_reports_git_diagnostics(self):
        with patch.object(verify.subprocess, "run", side_effect=OSError("private-test")):
            self.assertEqual(verify.revision(), {"commit": "unknown", "dirty": None})

    def test_refresh_link_by_field_and_preserve_fragment(self):
        self.assertEqual(verify.next_generation("/source/item?page=2&generation=1#page=2"),
                         "/source/item?page=2&generation=2#page=2")
        with self.assertRaises(ValueError):
            verify.next_generation("/source/item?generation=1&generation=2")

    def test_reject_bad_bytes_range_and_denials(self):
        raw = b"%PDF-example"
        ok = dict(statusCode=200, body=b64encode(raw).decode(), isBase64Encoded=True)
        partial = dict(ok, statusCode=206, body=b64encode(raw[5:]).decode(),
                       headers={"Content-Range": f"bytes 5-{len(raw)-1}/{len(raw)}"})
        invalid = dict(statusCode=416, body="", headers={"Content-Range": f"bytes */{len(raw)}"})
        denial = dict(statusCode=404, body='{"status":"withheld"}')
        replies = [ok, partial, invalid, *([denial] * 4)]
        with patch.object(verify, "open_source", side_effect=replies):
            verify.check_bytes(None, "link", raw)
        for i, reply in enumerate(replies):
            with self.subTest(i=i), patch.object(verify, "open_source", side_effect=[
                    *replies[:i], dict(reply, body="AA=="), *replies[i+1:]]):
                with self.assertRaises(ValueError):
                    verify.check_bytes(None, "link", raw)

    @unittest.skipUnless(os.getenv("NEAT_GRAPH_TEST") == "1", "requires local Neo4j")
    def test_reversed_clarification_is_equivalent(self):
        self.cases[1]["expected"].reverse()
        self.write()
        code, report = invoke(self.root)
        self.assertEqual(code, 0)
        self.assertTrue(report["passed"])
        self.assertEqual((report["complete"], report["abstained"], report["clarified"]), (1, 1, 1))
        self.assertEqual(report["stage"], "done")
        self.assertEqual(report["failed_cases"], [])
        self.assertEqual(report["inputs"], self.inputs())
        self.assertTrue(report["revocation_checked"])

    @unittest.skipUnless(os.getenv("NEAT_GRAPH_TEST") == "1", "requires local Neo4j")
    def test_missing_positive_fails_even_after_good_reopen_and_revocation(self):
        # Issued links are all correct. A second required lookup is unanswered.
        self.cases.append(dict(question="Which oceans contain private-test reefs?",
                               mode="support", expected=["T4"]))
        self.write()
        code, report = invoke(self.root)
        self.assertNotEqual(code, 0)
        self.assertFalse(report["passed"])
        self.assertEqual((report["support"], report["complete"]), (2, 1))
        self.assertEqual((report["abstained"], report["clarified"]), (1, 1))
        self.assertEqual((report["extra_links"], report["reopened_links"]), (0, 1))
        self.assertTrue(report["revocation_checked"])
        self.assertEqual(report["stage"], "done")
        self.assertEqual(report["inputs"], self.inputs())
        self.assertEqual(report["failed_cases"], [dict(n=4, mode="support", status="abstained")])
