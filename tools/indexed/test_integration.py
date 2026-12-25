"""R03/R71. Qualified v2 controls with distinct synthetic store doubles."""
from dataclasses import replace
from hashlib import sha256
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import MagicMock, Mock, patch

from neat import core, handlers
from neat.local_client import ask
from tools.etl.hybrid.test_bundle import fixture, project
from .normalized import Adapter
from .reader import Reader


class Imported(TestCase):
    def setUp(self):
        self._bind(fixture())

    def _bind(self, doc):
        blobs = {k: b"synthetic " + k.encode() for k in doc["documents"]}
        for key, ref in doc["documents"].items():
            ref["source"]["sha256"] = sha256(blobs[key]).hexdigest()
        index, occurrences, edges = project(doc)
        head = dict(scope="rig", edition="r1", generation=1, build=index["build"],
                    access=dict(read=["reader", "limited"], source=["reader"]))
        head["ticket"] = core.identify("ticket", head)
        engine = SimpleNamespace(head=head, current=lambda who: head, edges=edges,
                                 driver=MagicMock(), _eligible=Mock(), rows={},
                                 nominate=Mock(return_value=["parts", "T8", "drum", "F4"]),
                                 inventory=SimpleNamespace(assets=index["assets"]))
        for asset in index["assets"]:
            for p in asset["parts"]:
                ref = index["sources"][p["document"]]
                engine.rows[head["ticket"] + ":" + p["id"]] = dict(
                    p, evidence=p["id"], kind=asset["kind"], asset=asset["id"], key=asset["key"],
                    occurrence=occurrences[p["id"]], version=ref["version"], source_sha256=ref["sha256"])
        raw = core.canonical(doc)

        def original(who, ref):
            key, = [k for k, value in index["sources"].items() if ref == value]
            return ref, blobs[key]

        adapter = Adapter(engine, sha256(raw).hexdigest(), lambda: raw, lambda m: m == doc, Mock(side_effect=original))
        self.rt = handlers.Runtime(None, "rig", None, "local", "local", indexed=Reader(adapter))
        self.adapter = adapter
        self.index = index
        self.doc = doc

    def test_witnesses(self):
        self.assertEqual(ask(self.rt, "drum"), dict(status="ambiguous", candidates=["F4", "T8"]))
        result = ask(self.rt, "parts")
        self.assertEqual(result["status"], "verified")
        self.assertEqual([r["part_role"] for r in result["evidence"]],
                         ["passage", "caption", "row", "row", "continuation", "row"])
        caption = result["evidence"][1]
        self.assertEqual(caption["role"], "support")
        self.assertNotIn("region", caption)
        original = self.doc["documents"]["atlas"]["assets"][0]["parts"][0]
        self.assertEqual(caption["id"], core.identify("qualified-segment", caption["asset_id"], original))
        row = self.adapter.engine.rows[self.adapter.engine.head["ticket"] + ":" + caption["id"]]
        for change in (dict(region=None), dict(role="row"), dict(occurrence="3"*64)):
            with self.subTest(change=change), patch.dict(row, change):
                self.assertEqual(ask(self.rt, "parts"), dict(status="withheld"))

    def test_explicit_route_and_cell_limits(self):
        for question in ("Which table does parts point to?",
                         "Where does parts from the guide point in the atlas?"):
            result = ask(self.rt, question)
            self.assertEqual(result["status"], "sources")
            self.assertEqual([p["document"] for p in result["evidence"]], ["guide"] + ["atlas"]*5)
        for question in ("Which figure does parts point to?", "Which table does drum point to?",
                         "Where does parts point in the guide?", "How many caps in T8?",
                         "Show T8 caps 3", "Show figure F4 and T8"):
            with self.subTest(question=question):
                self.assertEqual(ask(self.rt, question), dict(status="abstained"))
        self.assertEqual([p["part_role"] for p in ask(self.rt, "Show both pages of T8")["evidence"]],
                         ["caption", "continuation"])
        self.assertEqual(ask(self.rt, "parts", who="limited"), dict(status="withheld"))

    def test_unreviewed_table_details_are_not_choices(self):
        doc = fixture()
        assets = doc["documents"]["atlas"]["assets"]
        parts = [dict(p, page=2, label="18", occurrence="4"*64, quote=p["quote"].replace("T8", "T9"))
                 for p in assets[0]["parts"][:2]]
        assets.append(dict(key="T9", kind="table", parts=parts))
        self._bind(doc)
        self.adapter.engine.nominate.return_value = ["T9", "T8", "drum", "F4"]
        rt = replace(self.rt, indexed=replace(self.rt.indexed, clarification="v1"))
        for query in ("How many caps in the table?", "Which table lists caps?"):
            with self.subTest(query=query):
                self.assertEqual(ask(self.rt, query), dict(status="ambiguous", candidates=["T8", "T9"]))
                self.assertEqual(ask(rt, query), dict(status="abstained"))
                self.assertEqual(ask(rt, query, who="limited"), dict(status="withheld"))
        for key in ("T8", "T9"):
            self.assertEqual(ask(rt, f"How many caps in {key}?"), dict(status="abstained"))
            result = ask(rt, f"Show table {key}")
            self.assertEqual(result, ask(self.rt, f"Show table {key}"))
            self.assertEqual(result["status"], "sources")
            self.assertTrue(all("cells" not in part for part in result["evidence"]))
        self.assertEqual([o["kind"] for o in ask(rt, "drum")["options"]], ["figure", "table"])

    def test_source_boundaries(self):
        self.assertEqual(self.adapter.snapshot("reader"), self.index)
        self.assertEqual(self.adapter.original.call_count, 2)
        self.adapter.original.reset_mock()
        src = self.index["sources"]["guide"]
        asset, = [a for a in self.index["assets"] if a["key"] == "parts"]
        params = dict(edition="r1", generation="1", document="guide", build=self.index["build"], page="1")
        raw, _ = self.adapter.reopen("reader", asset["parts"][0]["id"], params)
        self.assertEqual(raw, b"synthetic guide")
        self.adapter.original.assert_called_once_with("reader", src)
        with self.assertRaises(ValueError):
            self.adapter.reopen("reader", asset["parts"][0]["id"], dict(params, document="atlas"))
        with self.assertRaises(ValueError):
            replace(self.adapter, original=lambda who, ref: (ref, b"replaced")).snapshot("reader")


class Sealed(TestCase):
    def test_table_and_image_require_exact_owners(self):
        from .cases import BUNDLE, IMAGE, KIT, OPEN
        self.assertEqual({BUNDLE.occurrences.get(line) for line in KIT}, {BUNDLE.occurrences[KIT[0]]})
        image, = IMAGE
        version, digest = BUNDLE.sources["atlas"]
        ref = dict(key="sources/bench/r1/atlas.pdf", version=version, sha256=digest)
        expected = core.identify("printed-caption", ref, 3, 3, "Image I8: Alignment target.")
        self.assertEqual(BUNDLE.occurrences.get(image), expected)
        self.assertNotEqual(expected, BUNDLE.occurrences[OPEN[0]])

    def test_printed_reference_is_not_a_redirect(self):
        from .reader import Bundle
        from tools.etl.hybrid import bridge

        first = dict(key="note", kind="text", id="a", see="T4",
                     parts=[dict(id="one", quote="See Table T4.")])
        second = dict(key="T4", kind="table", id="b", parts=[dict(id="two", quote="Table T4: Tools.")])
        assets = [first, second]
        edges = [dict(source="note", target="T4", eid="one", start=10, relation="reference")]
        routes = dict(assets=assets)
        routes["projection"] = core.identify("qualified-route", routes, edges)
        self.assertEqual(bridge.route(routes, edges, "note"), ("direct", ["note"]))
        registry = SimpleNamespace(index=routes, edges=edges)
        proof = [dict(id="a", via="DIRECT", evidence=["one"]), dict(id="b", via="REFERENCES", evidence=["two"])]
        adapter = Bundle(Mock(), Mock(), "first")
        with patch.object(Bundle, "current", return_value={}), patch("neat.query.authorized_path",
                return_value=(proof, assets)):
            self.assertEqual(adapter.path("reader", dict(assets=assets, registry=registry), "note"),
                             ("direct", ["note"], proof[:1]))
