"""R71. Exercise explicit ambiguity through the ordinary indexed Search boundary."""
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, Mock, patch

from neat import core, handlers
from neat.local_client import ask, open_source
from tools.etl.hybrid import bridge
from tools.etl.hybrid.test_import import fixture
from .normalized import Adapter
from .reader import Reader


class Clarification(unittest.TestCase):
    def setUp(self):
        doc = fixture()
        raw = b"%PDF-1.4\nsynthetic original"
        doc["source"]["sha256"] = sha256(raw).hexdigest()
        for line, key in enumerate(("B8A", "B8B", "B8C"), 5):
            part = dict(doc["assets"][-1]["parts"][0], line=line, quote=f"Figure {key}: Plate.",
                        occurrence=core.identify("synthetic", line))
            doc["assets"].append(dict(key=key, kind="figure", parts=[part]))
        manifest = core.canonical(doc)
        digest = sha256(manifest).hexdigest()
        verify = lambda value: value == doc
        index, occurrences, links = bridge.project(manifest, digest, verify)
        head = dict(scope="test", edition="r1", generation=1, build=index["build"],
                    access=dict(read=["reader", "limited"], source=["reader"]))
        head["ticket"] = core.identify("ticket", head)
        self.active = deepcopy(head)
        self.keys = [item["key"] for item in index["assets"]]
        self.ids = {k: core.identify("asset", head["build"], "book", k, "figure")
                    for k in self.keys[2:]}
        self.engine = SimpleNamespace(head=head, current=lambda who: deepcopy(self.active),
                                      driver=MagicMock(), edges=links, _eligible=Mock(),
                                      inventory=SimpleNamespace(assets=index["assets"]),
                                      nominate=Mock(return_value=self.keys), rows={})
        session = self.engine.driver.session.return_value.__enter__.return_value
        session.execute_read.side_effect = lambda fn, *args: fn(object(), *args)
        for item in index["assets"]:
            for p in item["parts"]:
                self.engine.rows[head["ticket"] + ":" + p["id"]] = dict(
                    p, evidence=p["id"], asset=item["id"], key=item["key"], kind=item["kind"],
                    occurrence=occurrences[p["id"]], version="v1", source_sha256=doc["source"]["sha256"])
        self.adapter = Adapter(self.engine, digest, lambda: manifest, verify,
                               lambda who, ref: (doc["source"], raw))
        self.old = handlers.Runtime(None, "test", None, "local", "local", indexed=Reader(self.adapter))
        self.rt = replace(self.old, indexed=Reader(self.adapter, clarification="v1"))

    def test_family_and_printed_branch_have_only_explicit_safe_choices(self):
        with patch.object(handlers, "source", side_effect=AssertionError("unexpected delivery")):
            for question, keys in (("B8", ["B8A", "B8B", "B8C"]), ("switch", ["A1", "A2"])):
                with self.subTest(question=question):
                    self.assertEqual(ask(self.old, question), dict(status="ambiguous", candidates=keys))
                    self.assertEqual(ask(self.rt, question), dict(
                        status="ambiguous", clarification=True,
                        prompt="Please specify the full identifier or qualified name.",
                        options=[dict(id=self.ids[k], kind="figure") for k in keys]))

    def test_supported_description_requires_every_choice(self):
        question = "Find the plate figure"
        self.assertEqual(ask(self.rt, question), ask(self.rt, "B8"))
        original = Adapter.path

        def redirect(adapter, who, index, key):
            if key == "B8C":
                return "redirect", ["B8C", "A2"], [original(adapter, who, index, k)[2][0]
                                                    for k in ("B8C", "A2")]
            return original(adapter, who, index, key)

        with patch.object(Adapter, "path", redirect):
            self.assertEqual(ask(self.rt, question), dict(status="abstained"))
        row = next(r for r in self.engine.rows.values() if r["key"] == "B8C")
        with patch.dict(row, version="stale"):
            self.assertEqual(ask(self.rt, question), dict(status="withheld"))

    def test_non_choices_and_incomplete_inventory(self):
        for text in ("...", "B8D", "Which figure does switch point to?"):
            self.assertEqual(ask(self.rt, text), dict(status="abstained"))
        self.engine.nominate.return_value = ["B8A", "B8B"]
        self.assertEqual(ask(self.rt, "B8"), dict(status="abstained"))
        for keys in ([], ["B8A"], ["B8A", "B8A"], ["B8A", "B8B", "B8C", "A1"]):
            with patch("tools.indexed.selection.select", return_value=("ambiguous", keys)):
                self.assertEqual(ask(self.rt, "B8"), dict(status="abstained"))

    def test_no_client_opt_in_or_disclosure_after_denial(self):
        self.assertEqual(ask(self.old, "switch", clarification="v1"), dict(status="invalid"))
        for params in (dict(edition="wrong"), dict(generation=2), dict(who="limited"), dict(who="other")):
            self.assertEqual(ask(self.rt, "switch", **params), dict(status="withheld"))
        self.assertEqual(ask(replace(self.rt, scope="other"), "B8"), dict(status="withheld"))
        self.engine.nominate.assert_not_called()
        with self.assertRaises(ValueError):
            Reader(self.adapter, clarification="unknown")

    def test_grant_changes_during_branch_target_check(self):
        def rotate(tx, who):
            if self.engine._eligible.call_count == 2:
                self.active["generation"] += 1
        self.engine._eligible.side_effect = rotate
        self.assertEqual(ask(self.rt, "switch"), dict(status="withheld"))

    def test_unavailable_alternative_blocks_entire_branch(self):
        original = Adapter.path

        def guarded(adapter, who, index, key):
            if key == "A2":
                return "abstained", [], []
            return original(adapter, who, index, key)
        with patch.object(Adapter, "path", guarded):
            self.assertEqual(ask(self.rt, "switch"), dict(status="abstained"))

    def test_identity_change_cannot_supply_a_choice(self):
        original = Adapter.path

        def corrupted(adapter, who, index, key):
            result = original(adapter, who, index, key)
            if key == "A1":
                result[2][0]["id"] = self.ids["A2"]
            return result
        with patch.object(Adapter, "path", corrupted):
            self.assertEqual(ask(self.rt, "switch"), dict(status="withheld"))

    def test_cli_requests_explicit_choices_without_reopening(self):
        from contextlib import redirect_stdout
        from io import StringIO
        import json
        from . import __main__ as cli

        out = StringIO()
        with (redirect_stdout(out), patch.object(cli, "session") as session,
              patch.object(cli, "open_source", side_effect=AssertionError("unexpected source request"))):
            session.return_value.__enter__.return_value = self.old
            self.assertEqual(cli.main(["--clarification-v1", "--question", "switch", "--reopen"]), 0)
        self.assertEqual(json.loads(out.getvalue()), dict(result=ask(self.rt, "switch"), reopened=[]))
        self.assertIsNone(self.old.indexed.clarification)

    def test_support_and_source_unchanged(self):
        for text in ("A2", "Show the blue figure"):
            result = ask(self.rt, text)
            self.assertEqual(result, ask(self.old, text))
            self.assertIn(result["status"], ("verified", "sources"))
            self.assertNotIn("clarification", result)
            link = result["evidence"][0]["link"]
            for span, status in ((None, 200), ("bytes=0-2", 206)):
                response = open_source(self.rt, link, span)
                self.assertEqual(response["statusCode"], status)
                self.assertEqual(response, open_source(self.old, link, span))
        self.assertEqual(open_source(self.rt, link, who="limited")["statusCode"], 404)
