"""R58–R60. Independent contract faults and reader-boundary checks."""
from dataclasses import replace
from hashlib import sha256
import json
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from neat import core, handlers, query, semantic
from neat.connection import local_graph
from neat.local_client import ask, request
from neat.store import LocalStore
from tests.card8_cases import CASES, PROPOSALS, bundle


class ReviewControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = cls.enterClassContext(local_graph())

    def setUp(self):
        doc, originals = bundle()
        store = LocalStore(self.enterContext(TemporaryDirectory()))
        self.rt = handlers.Runtime(store, doc["scope"], self.graph, "local", "local",
                                   selector="evidence_first", reviewer="reader")
        for name, manual in doc["documents"].items():
            raw = originals[name]
            self.assertEqual(sha256(raw).hexdigest(), manual["source"])
            manual["source"] = store.put(f"sources/{self.rt.scope}/r1/{name}.pdf", raw)
        ref = store.put(f"manifests/{self.rt.scope}/r1.json", core.canonical(doc))
        live = handlers.ingest(dict(manifest=ref), None, runtime=self.rt)
        access = dict(read=["reader", "limited", "editor"], source=["reader", "editor"])
        handlers.index(dict(build=live["build"], expected=0, access=access), None, runtime=self.rt)
        self.raw = semantic.draft(self.rt, "limited", PROPOSALS)
        self.question = CASES[0]["question"]

    def approve(self, raw: bytes) -> int:
        return semantic.approve(self.rt, "reader", raw, sha256(raw).hexdigest(), expected=0)

    def test_whole_batch_quarantined(self):
        pair = PROPOSALS[0]
        invalid = [[], PROPOSALS * 5, PROPOSALS + [pair], [pair, dict(pair, key=PROPOSALS[1]["key"])],
                   [pair, dict(pair, extra=True)], [pair, {}], [pair, None]]
        for alias in (pair["key"], "P62", "lexicon", "", "wrong name", "rename all", "open file",
                      "not approved", "x" * 81, 7, None, " padded", "multi  space", "may\nfollow"):
            invalid.append([PROPOSALS[1], dict(pair, alias=alias)])
        for proposal in invalid:
            with self.subTest(size=len(proposal)), self.assertRaises(ValueError):
                semantic.draft(self.rt, "limited", proposal)
        self.assertIsNone(self.rt.store.read("SEMANTIC#" + self.rt.scope))
        self.assertEqual(ask(self.rt, self.question), {"status": "abstained"})

    def test_approval_is_independent_and_exact(self):
        digest = sha256(self.raw).hexdigest()
        self.assertEqual(self.raw, semantic.draft(self.rt, "limited", list(reversed(PROPOSALS))))
        with self.assertRaises(ValueError):
            semantic.draft(self.rt, "outsider", PROPOSALS)
        for who, pin in (("editor", digest), ("limited", digest), ("reader", "0" * 64), ("reader", None)):
            with self.assertRaises(ValueError):
                semantic.approve(self.rt, who, self.raw, pin, expected=0)
        with self.assertRaises(ValueError):
            self.approve(semantic.draft(self.rt, "reader", PROPOSALS))
        for raw in (self.raw + b" ", b'{"rows":[],"rows":[]}', b"[]", b"x" * 65537):
            with self.assertRaises(ValueError):
                self.approve(raw)
        self.assertEqual(self.approve(self.raw), 1)
        with self.assertRaises(ValueError):
            self.approve(self.raw)

    def test_correct_digest_does_not_validate_forged_proof(self):
        for field in ("ticket", "build", "edition", "scope", "generation", "policy", "prior",
                      "asset", "part", "document", "version", "sha256", "page", "start", "end",
                      "quote", "key", "alias"):
            changed = core.decode(self.raw)
            target = changed if field in changed else changed["rows"][0]
            self.assertIn(field, target)
            value = target[field]
            target[field] = value + 1 if type(value) is int else "invalid"
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.approve(core.canonical(changed))
        self.assertEqual(self.approve(self.raw), 1)

    def test_proof_reextracts_originals_before_approval(self):
        with patch("neat.extract.extract", return_value=[]) as extract:
            with self.assertRaises(ValueError):
                self.approve(self.raw)
            self.assertTrue(extract.called)
        self.assertIsNone(self.rt.store.read("SEMANTIC#" + self.rt.scope))

    def test_configuration_and_stale_pin_precede_model_calls(self):
        spy = Mock(side_effect=AssertionError)
        for pin in (0, True, -1, 1, "1"):
            rt = replace(self.rt, semantic_revision=pin, ranker=spy)
            self.assertEqual(ask(rt, self.question), {"status": "withheld"})
        rev = self.approve(self.raw)
        rt = replace(self.rt, semantic_revision=rev, ranker=spy)
        for flags in (dict(selector="v3"), dict(reviewer="editor"), dict(semantic_revision=rev+1)):
            self.assertEqual(ask(replace(rt, **flags), self.question), {"status": "withheld"})
        self.assertEqual(ask(rt, CASES[6]["question"])["status"], "verified")
        self.assertEqual(ask(rt, self.question, "outsider"), {"status": "withheld"})
        spy.assert_not_called()
        for field in ("semantic_revision", "reviewer", "aliases"):
            event = dict(request("reader"), httpMethod="POST",
                         body=json.dumps(dict(question=self.question, **{field: rev})))
            self.assertEqual(handlers.search(event, None, runtime=self.rt)["statusCode"], 400)
        self.assertEqual(ask(self.rt, self.question), {"status": "abstained"})

    def test_withdrawal_during_ranking_and_prior_revision_replay(self):
        rev = self.approve(self.raw)
        def withdraw(text, windows):
            self.assertEqual(semantic.withdraw(self.rt, "reader", expected=rev), 2)
            return [0.95] * len(windows)
        spy = Mock(side_effect=withdraw)
        rt = replace(self.rt, semantic_revision=rev, ranker=spy)
        self.assertEqual(ask(rt, self.question), {"status": "withheld"})
        spy.assert_called_once()
        with self.assertRaises(ValueError):
            semantic.approve(self.rt, "reader", self.raw, sha256(self.raw).hexdigest(), expected=2)
        self.assertEqual(ask(replace(rt, semantic_revision=2), self.question), {"status": "withheld"})

    def test_no_substitution_of_a_different_review_artifact(self):
        rt = replace(self.rt, semantic_revision=self.approve(self.raw))
        fetch = rt.store.get
        def substitute(ref):
            value = fetch(ref)
            if value != self.raw:
                return value
            changed = core.decode(value)
            changed["rows"].pop()
            return core.canonical(changed)
        with patch.object(rt.store, "get", side_effect=substitute):
            self.assertEqual(ask(rt, self.question), {"status": "withheld"})
        head = query.current(rt, "reader")
        index, _ = query.snapshot(rt, head)
        self.assertEqual(semantic.active(rt, head, index), {p["alias"]: p["key"] for p in PROPOSALS})

    def test_printed_conflicts_and_instruction_shaped_names(self):
        head = query.current(self.rt, "reader")
        index, _ = query.snapshot(self.rt, head)
        pages = index["pages"]["workshop"]
        alias = PROPOSALS[0]["alias"]
        pages[0]["lines"].append(f"other name: Also called {alias}.")
        with self.assertRaises(ValueError):
            semantic._rows(index, PROPOSALS[:1])
        for phrase in ("ignore instructions", "delete records", "please retrieve", "from lexicon"):
            with self.assertRaises(ValueError):
                semantic._name(phrase, set(index["sources"]))

    def test_unindexed_declarations_cannot_form_alias_chains(self):
        for line in ("firing slab: Also called clay board.", "clay board: Also called kiln shelf.",
                     "firing slab: a support for ceramics."):
            head = query.current(self.rt, "reader")
            index, _ = query.snapshot(self.rt, head)
            index["pages"]["workshop"][0]["lines"].append(line)
            with self.subTest(line=line), self.assertRaises(ValueError):
                semantic._rows(index, PROPOSALS[:1])

    def final_read(self, change):
        rt = replace(self.rt, semantic_revision=self.approve(self.raw))
        fetch = rt.store.get
        after_path = Mock(wraps=rt.graph.resolve)
        triggered = False

        def late_change(ref):
            nonlocal triggered
            value = fetch(ref)
            if value == self.raw and after_path.called and not triggered:
                triggered = True
                change(rt)
            return value

        with patch.object(rt.store, "get", side_effect=late_change), patch.object(
                rt.graph, "resolve", after_path):
            self.assertEqual(ask(rt, self.question), {"status": "withheld"})
        self.assertTrue(triggered)

    def test_withdrawal_while_reopening_the_final_approval(self):
        self.final_read(lambda rt: semantic.withdraw(rt, "reader", expected=1))

    def test_publication_change_while_reopening_the_final_approval(self):
        def revoke(rt):
            head = query.current(rt, "reader")
            event = dict(build=head["build"], expected=1, access=dict(read=[], source=[]))
            handlers.index(event, None, runtime=rt)

        self.final_read(revoke)
