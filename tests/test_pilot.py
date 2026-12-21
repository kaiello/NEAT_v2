"""Independent expectations for the two fictional editions, using actual handlers."""
from base64 import b64decode
from dataclasses import replace
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from neat import core, handlers
from neat.connection import local_graph
from neat.fixtures import stage
from neat.local_client import ask, open_source, request
from neat.store import LocalStore


class Build(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = LocalStore(folder.name)
        self.rt = handlers.Runtime(self.store, "stage")
        self.ref = stage(self.store)

    def ingest(self, ref):
        return handlers.ingest({"manifest": ref}, None, runtime=self.rt)

    def test_retry_and_no_latest_substitution(self):
        result = self.ingest(self.ref)
        manifest = json.loads(self.store.get(self.ref))
        self.store.put(manifest["source"]["key"], b"new bytes")
        with patch("neat.extract.extract", side_effect=AssertionError):
            self.assertEqual(result, self.ingest(self.ref))
        index, raw = core.load(self.store, "stage", result["build"])
        self.assertTrue(raw.startswith(b"%PDF-"))
        self.assertEqual(index["assets"][-1]["parts"][0]["method"], "ocr")
        for change in [{"version": "null"}, {"version": "missing"}, {"sha256": "0"*64}]:
            with self.assertRaises(ValueError):
                self.ingest({**self.ref, **change})

    def test_untrusted_fields_wrong_locators_and_unsupported_links(self):
        m = json.loads(self.store.get(self.ref))
        build = self.ingest(self.ref)["build"]
        state = self.store.read("BUILD#stage#" + build)
        pages = json.loads(self.store.get(state["artifact"]))["pages"]
        for bad in [
            lambda d: d.update(scope="other"),
            lambda d: d.update(edition="r2"),
            lambda d: d["labels"].__setitem__(2, "B-2"),
            lambda d: d["labels"].__setitem__(0, None),
            lambda d: d["assets"][0].update(see="B16A"),
            lambda d: d["assets"][0].pop("see"),
            lambda d: d["assets"][6]["parts"].reverse(),
            lambda d: d["assets"][6]["parts"].pop(),
            lambda d: d["assets"][-1].update(key="B16D"),
            lambda d: d["assets"][6]["parts"][0].update(index=2, quote="Page B-1"),
            lambda d: d["assets"][6]["parts"][0].update(region=[1, 2, 3, 4]),
            lambda d: d["assets"][1].update(key="pull angle"),
            lambda d: d["assets"][-1]["parts"][0].update(quote="Wrong OCR."),
            lambda d: d["assets"][3]["parts"][0].update(quote="Figure B16B: Open paper wing."),
        ]:
            copy = json.loads(json.dumps(m))
            bad(copy)
            with self.assertRaises(ValueError):
                core.project(copy, pages, self.ref, "stage")
        with self.assertRaises(ValueError):
            core.decode(b'{"k": "1", "k": 2}')


class SearchRuntime(unittest.TestCase):
    """R27. Exercise non-injected handlers without opening remote connections."""
    def setUp(self):
        self.models = Path(self.enterContext(TemporaryDirectory()))
        settings = dict(NEAT_BUCKET="test", NEAT_TABLE="test", NEAT_SCOPE="stage",
                        NEAT_ISSUER="local", NEAT_AUDIENCE="local", NEAT_MODEL_DIR=str(self.models))
        self.enterContext(patch.dict(os.environ, settings, clear=True))
        self.store = self.enterContext(patch.object(handlers, "AWSStore"))
        self.graph = self.enterContext(patch.object(handlers, "remote_graph"))
        self.event = dict(request("reader"), body='{"question":"Where is the blue pen kept?"}')
        handlers._scorer.cache_clear()
        self.addCleanup(handlers._scorer.cache_clear)

    def test_bad_claims_never_initialize_search(self):
        with patch.object(handlers, "_default_ranker", side_effect=ValueError("bad model")) as load:
            for claims in (None, {}, {"sub": "reader"},
                           dict(iss="wrong", aud="local", token_use="id", sub="reader")):
                event = dict(requestContext={"authorizer": {"claims": claims}}, body="{")
                self.assertEqual(handlers.search(event, None)["statusCode"], 404)
            for event in ({}, None, dict(requestContext=None, body=self.event["body"])):
                self.assertEqual(handlers.search(event, None)["statusCode"], 404)
            self.assertEqual(handlers.search(dict(self.event, body="{"), None)["statusCode"], 400)
            load.assert_not_called()
        self.store.assert_not_called()
        self.graph.assert_not_called()

    def test_model_failure_is_operational_only_for_authenticated_requests(self):
        with patch.object(handlers.query, "lookup") as lookup:
            for broken in (None, b"corrupt weights"):
                if broken:
                    for name in ("model.onnx", "tokenizer.json"):
                        (self.models / name).write_bytes(broken)
                result = handlers.search(self.event, None)
                self.assertEqual(result["statusCode"], 503)
                self.assertEqual(json.loads(result["body"]), {"status": "unavailable"})
            with patch.object(handlers, "_default_ranker", side_effect=ValueError("pin mismatch")):
                self.assertEqual(handlers.search(self.event, None)["statusCode"], 503)
            lookup.assert_not_called()

    def test_only_configured_search_loads_ranker(self):
        with patch.object(handlers.query, "lookup", return_value={"status": "abstained"}) as lookup:
            for configured in (False, True):
                if configured:
                    os.environ["NEAT_MODEL_DIR"] = str(self.models)
                else:
                    del os.environ["NEAT_MODEL_DIR"]
                with patch.object(handlers, "_scorer") as load:
                    self.assertEqual(handlers.search(self.event, None)["statusCode"], 200)
                    rt, subject, _ = lookup.call_args.args
                    self.assertEqual(subject, "reader")
                    self.assertIs(rt.ranker, load.return_value if configured else None)
                    if configured:
                        load.assert_called_once_with(self.models.resolve())
                    else:
                        load.assert_not_called()

    def test_index_and_source_never_initialize_search(self):
        with patch.object(handlers, "_default_ranker", side_effect=AssertionError) as load:
            with patch.object(core, "publish", return_value={"generation": 1}):
                self.assertEqual(handlers.index({}, None), {"generation": 1})
            event = dict(request("reader"), pathParameters={"evidence": "0" * 64},
                         queryStringParameters={})
            head = {"generation": 1}
            with patch.object(handlers.query, "reopen", return_value=(b"%PDF-", head)), \
                    patch.object(handlers.query, "current", return_value=head):
                self.assertEqual(handlers.source(event, None)["statusCode"], 200)
            load.assert_not_called()


@unittest.skipUnless(os.getenv("NEAT_GRAPH_TEST") == "1", "requires local Neo4j Community")
class Reader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = cls.enterClassContext(local_graph())

    def setUp(self):
        root = self.enterContext(TemporaryDirectory())
        self.rt = handlers.Runtime(LocalStore(root), "stage", self.graph, "local", "local")
        self.one = self.build("r1")
        self.activate(self.one, 0, ["reader", "limited"], ["reader"])

    def build(self, rel):
        ref = stage(self.rt.store, rel)
        return handlers.ingest({"manifest": ref}, None, runtime=self.rt)["build"]

    def activate(self, build, generation, readers=None, source=None):
        data = {"build": build, "expected": generation}
        if readers is not None:
            data["access"] = {"read": readers, "source": source}
        return handlers.index(data, None, runtime=self.rt)

    def test_truth_and_ablation(self):
        checks = {
            "What is pull angle?": (["DIRECT", "SEE_ALSO"],
                                    ["pull angle: See drag angle.",
                                     "drag angle: the tilt of the paper kite at rest."]),
            "toe temper": (["DIRECT", "REFERENCES"],
                           ["toe temper: See B23(J).", "Figure B23(J): Lantern foot template.",
                            "Figure B23(J) (continued): Lantern foot fastener."]),
            "T4": (["DIRECT"], ["Table T4: Puppet inventory.", "Blue ribbons 3"]),
            "I4": (["DIRECT"], ["Image I4: Stage emblem."]),
            "marker": (["DIRECT"], ["Blue marker inside green tray."]),
        }
        for q, (path, quotes) in checks.items():
            got = ask(self.rt, q)
            self.assertEqual([p["via"] for p in got["path"]], path)
            self.assertEqual([e["quote"] for e in got["evidence"]], quotes)
            self.assertEqual(got["edition"], "r1")
            if len(path) > 1:
                self.assertEqual(ask(replace(self.rt, follow=False), q)["status"], "abstained")
        for variant in "ABC":
            code = "B16" + variant
            self.assertEqual(ask(self.rt, code)["candidates"], [code])
        self.assertEqual(ask(self.rt, "Show B16")["candidates"], ["B16A","B16B","B16C"])
        for q in ["B16D", "Table B16A", "Figure marker", "Explain B23(J)", "What is the moon made of?", "B999"]:
            self.assertEqual(ask(self.rt, q)["status"], "abstained")
        self.assertEqual(ask(self.rt, "green tray")["status"], "candidates")

    def test_route_is_bounded_by_the_question_and_grant(self):
        q = "What is pull angle?"
        expected = ask(self.rt, q)
        for proposal in [dict(status="validated", intent="lookup", term="pull angle"),
                         dict(status="validated", intent="lookup", term="toe temper"),
                         dict(status="fallback")]:
            self.assertEqual(ask(replace(self.rt, proposal=lambda _: proposal), q), expected)
        forbidden = replace(self.rt, proposal=lambda _: self.fail("unauthorized routing"))
        self.assertEqual(ask(forbidden, q, "denied"), {"status": "withheld"})

    def test_pdf_reopen_and_auth(self):
        got = ask(self.rt, "Show B23(J)")
        self.assertEqual([(p["index"], p["page"], p["label"]) for p in got["evidence"]],
                         [(2, 3, "B-1"), (3, 4, "B-2")])
        link = got["evidence"][1]["link"]
        self.assertTrue(link.endswith("#page=4"))
        _, raw = core.load(self.rt.store, "stage", self.one)
        for value, truth in [(None, raw), ("bytes=0-4", b"%PDF-"), ("bytes=-8", raw[-8:]),
                             ("bytes=21-", raw[21:])]:
            response = open_source(self.rt, link, value)
            self.assertEqual(response["statusCode"], 206 if value else 200)
            self.assertEqual(b64decode(response["body"]), truth)
        for invalid in ["bytes=10-1", "bytes=0-1,3-5", "x", "bytes=9999999-"]:
            self.assertEqual(open_source(self.rt, link, invalid)["statusCode"], 416)
        for who in ["limited", "other", ""]:
            for value in [None, "bytes=0-9", "bytes=invalid"]:
                self.assertEqual(open_source(self.rt, link, value, who)["statusCode"], 404)
        self.assertNotIn("link", ask(self.rt, "B16B", "limited")["evidence"][0])
        for field, val in [("page=4", "page=3"), ("edition=r1", "edition=r2"),
                           (got["evidence"][1]["id"], "0"*64)]:
            self.assertEqual(open_source(self.rt, link.replace(field, val))["statusCode"], 404)
        for changes in [{"scope": "other"}, {"role": "admin"}, {"principal": "reader"}]:
            event = request("reader")
            event["body"] = json.dumps(dict(question="B16A", **changes))
            self.assertEqual(handlers.search(event, None, runtime=self.rt)["statusCode"], 400)
        for attr in ["iss", "aud", "token_use", "sub"]:
            event = request("reader")
            event["requestContext"]["authorizer"]["claims"][attr] = "other"
            event["body"] = '{"question":"T4"}'
            self.assertEqual(handlers.search(event, None, runtime=self.rt)["statusCode"], 404)
        self.assertEqual(ask(self.rt, "B16B", edition="r2"), {"status": "withheld"})

    def test_rollback_does_not_restore_access(self):
        old = ask(self.rt, "B23(J)")["evidence"][0]["link"]
        two = self.build("r2")
        self.activate(two, 1)
        with self.assertRaises(ValueError):
            self.activate(self.one, 1)
        self.assertEqual(open_source(self.rt, old)["statusCode"], 404)
        self.assertEqual(ask(self.rt, "T4", generation=1), {"status": "withheld"})
        self.assertEqual(ask(self.rt, "B23(J)")["evidence"][0]["page"], 4)
        self.assertIn("at launch.", ask(self.rt, "pull angle")["evidence"][-1]["quote"])
        self.activate(two, 2, ["limited"], ["limited"])
        self.activate(self.one, 3)
        self.assertEqual(ask(self.rt, "pull angle"), {"status": "withheld"})
        self.assertEqual(open_source(self.rt, old)["statusCode"], 404)
        restored = ask(self.rt, "B23(J)", "limited")
        self.assertEqual(restored["generation"], 4)
        self.assertEqual(restored["evidence"][0]["page"], 3)
        self.assertEqual(open_source(self.rt, restored["evidence"][0]["link"],
                                     who="limited")["statusCode"], 200)
        self.assertEqual(ask(replace(self.rt, scope="other"), "T4", "limited"), {"status": "withheld"})

    def test_mid_read_withdrawal(self):
        link = ask(self.rt, "I4")["evidence"][0]["link"]
        store = self.rt.store
        get = store.get

        def withdraw(ref):
            data = get(ref)
            if ref["key"].endswith(".pdf"):
                head = store.read("HEAD#stage")
                self.assertTrue(store.cas("HEAD#stage", 1, {**head, "generation": 2,
                                                            "access": {"read": [], "source": []}}))
            return data
        with patch.object(store, "get", side_effect=withdraw):
            self.assertEqual(open_source(self.rt, link, "bytes=0-2")["statusCode"], 404)

    def test_missing_proxy_parameters_and_untrusted_selector(self):
        for field, value in (("pathParameters", None), ("queryStringParameters", None),
                             ("multiValueQueryStringParameters", [])):
            event = dict(request("reader"), pathParameters={"evidence": "0" * 64},
                         queryStringParameters={})
            event[field] = value
            self.assertEqual(handlers.source(event, None, runtime=self.rt)["statusCode"], 404)
        event = dict(request("reader"), body='{"question":"T4","selector":"v1"}')
        self.assertEqual(handlers.search(event, None, runtime=self.rt)["statusCode"], 400)

    def test_relay_two_editions_and_rollback(self):
        from neat import relay

        rt = replace(self.rt, scope="relay")
        builds = []
        for edition in ("r1", "r2"):
            ref = relay.stage(rt.store, edition)
            builds.append(handlers.ingest({"manifest": ref}, None, runtime=rt)["build"])
        old = None
        for n, build in enumerate([*builds, builds[0]]):
            data = dict(build=build, expected=n)
            if not n:
                data["access"] = {"read": ["reader", "limited"], "source": ["reader"]}
            handlers.index(data, None, runtime=rt)
            edition = "r2" if n == 1 else "r1"
            result = ask(rt, "lint brush", generation=n+1, edition=edition)
            self.assertEqual([s["via"] for s in result["path"]], ["DIRECT", "REFERENCES"])
            self.assertEqual([p["document"] for p in result["evidence"]], ["manual", "diagrams"])
            self.assertEqual(result["evidence"][-1]["page"], 4 if n == 1 else 3)
            self.assertEqual(ask(replace(rt, follow=False), "lint brush"), {"status": "abstained"})
            link = result["evidence"][-1]["link"]
            self.assertEqual(b64decode(open_source(rt, link)["body"]), relay.sample(edition)["diagrams"][0])
            self.assertEqual(open_source(rt, link, "bytes=1-5", "limited")["statusCode"], 404)
            if old:
                self.assertEqual(open_source(rt, old)["statusCode"], 404)
            old = link
            self.assertEqual(ask(rt, "S5")["evidence"][1]["quote"],
                             "Spring clips 8" if n == 1 else "Spring clips 4")
            stamp = ask(rt, "fault lamp")["evidence"][0]
            self.assertEqual((stamp["label"], stamp["page"], stamp["method"]),
                             ("9", 5 if n == 1 else 4, "ocr"))
            self.assertEqual(ask(rt, "How long does the hold coil take?"), {"status": "abstained"})
            self.assertEqual(ask(rt, "How many seconds for cooldown delay?")["candidates"],
                             ["cooldown delay"])

    def test_valve_edition_scoped_redirects_and_measurements(self):
        from neat import valve

        rt = replace(self.rt, scope="valve")
        builds = []
        for edition in ("r1", "r2"):
            event = {"manifest": valve.stage(rt.store, edition)}
            first = handlers.ingest(event, None, runtime=rt)
            self.assertEqual(first, handlers.ingest(event, None, runtime=rt))
            builds.append(first["build"])
        previous = None
        for n, build in enumerate([*builds, builds[0]]):
            policy = {} if n else dict(access={"read": ["reader", "limited"], "source": ["reader"]})
            handlers.index(dict(build=build, expected=n, **policy), None, runtime=rt)
            edition, offset = ("r2", 1) if n == 1 else ("r1", 0)
            result = ask(rt, "From the guide, where does seat check point in the schematics?",
                         generation=n + 1, edition=edition)
            self.assertEqual([(p["document"], p["page"]) for p in result["evidence"]],
                             [("guide", 1), ("schematics", 1 + offset), ("schematics", 2 + offset)])
            self.assertEqual(ask(rt, "From the schematics, where does seat check point in the guide?"),
                             {"status": "abstained"})
            part = ask(rt, "chamois cloth")["evidence"][-1]
            self.assertEqual((part["asset"], part["page"]), ("V32B", 3 + offset))
            link = part["link"]
            raw = b64decode(open_source(rt, link)["body"], validate=True)
            self.assertEqual(raw, valve.sample(edition)["schematics"][0])
            self.assertEqual(open_source(rt, link, "bytes=0-4", "limited")["statusCode"], 404)
            if previous:
                self.assertEqual(open_source(rt, previous)["statusCode"], 404)
            previous = link
            self.assertEqual(ask(rt, "P8")["evidence"][-1]["quote"],
                             "Wave springs 8" if offset else "Wave springs 6")
            for question in ("What is the quantity of gaskets in P8?",
                             "What current is inspection note rated for?"):
                self.assertEqual(ask(rt, question), {"status": "abstained"})
            self.assertIn("250 mA", ask(rt, "What current for solenoid rating?")["evidence"][0]["quote"])
            stamp = ask(rt, "fault beacon")["evidence"][0]
            self.assertEqual((stamp["method"], stamp["page"], stamp["label"]), ("ocr", 4 + offset, "11"))
