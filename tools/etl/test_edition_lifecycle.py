"""R04/R07/R11/R17. Synthetic edition restart, state limits and grant-safe rollback."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from neat import core, store
from . import edition_fixture, editions, source_blocks
from .pipeline import Objects


def digest(raw):
    return sha256(raw).hexdigest()


class Lifecycle(unittest.TestCase):
    """Real local receipts, projections and tickets with graph and vector doubles."""

    def setUp(self):
        self.folder = Path(self.enterContext(TemporaryDirectory()))
        self.store = Objects(self.folder)
        self.graph = MagicMock()
        self.tickets = set()
        raw, self.originals = edition_fixture.fixture()
        self.doc = core.decode(raw)
        self.enterContext(patch.object(editions, "preflight"))
        self.enterContext(patch.object(editions.embeddings, "encode", side_effect=lambda lines: dict(
            rows=[dict(sha256=digest(line.encode()), vector=[1.] + [0.]*383) for line in lines])))
        self.build = self.enterContext(patch.object(editions.native.Native, "build", autospec=True,
                                                    side_effect=lambda e: self.tickets.add(e.head["ticket"])))
        self.verify = self.enterContext(patch.object(editions.native.Native, "verify", autospec=True,
                                                     side_effect=self.membership))

    def membership(self, engine):
        self.assertIs(engine.driver, self.graph.driver)
        engine._check_member(engine.operator)
        core.require(engine.head["ticket"] in self.tickets)
        return dict(assets=len(engine.assets), pages=len(engine.pages), passages=len(engine.rows),
                    visuals=0, online=["fulltext", "vector"])

    def stage(self):
        raw = core.canonical(self.doc)
        approved = digest(raw)
        receipts = {}
        for mid, m in editions.parse(raw, approved).members.items():
            opened = edition_fixture.opened(self.originals, m.ref)
            receipts[mid] = source_blocks.freeze(self.store, m.ref, m.size, opened)
        seal = editions.stage(self.store, raw, approved, receipts)
        return raw, approved, seal

    def activate(self, staged, expected=0, change=None):
        access = {digest(core.canonical(m)): dict(read=["reader", "former"], source=["reader", "former"])
                  for m in core.decode(staged[0])["members"]}
        if change:
            change(access)
        return editions.activate(self.store, self.graph, *staged, access, expected=expected, operator="reader")

    def test_state_guard_before_graph(self):
        # Create sixteen distinct, fully staged local originals.
        template = core.canonical(self.doc["members"][0])
        self.doc.update(members=[], links=[])
        for i in range(16):
            m = core.decode(template)
            m["edition"] = f"v{i}"
            doc = m["documents"]["atlas"]
            lines = [[f"Sample {i}."], ["L1: Blue strip."]]
            pdf = edition_fixture._pdf([[f"Page {n}", *text] for n, text in enumerate(lines, 1)], 0)
            ref = dict(key=f"sources/rig/v{i}/atlas.pdf", version="one", sha256=digest(pdf))
            self.originals[ref["key"], "one"] = (ref, pdf)
            transcript = digest(b"".join(core.canonical([n, str(n), "native", [f"Page {n}", *text]]) + b"\n"
                                         for n, text in enumerate(lines, 1)))
            doc.update(source=ref, size=len(pdf), transcript=transcript)
            self.doc["members"].append(m)
        staged = self.stage()
        people = [f"{n:096d}" for n in range(128)]
        members = editions.parse(*staged[:2]).members
        for count in (128, 124, 123):
            self.graph.prepare.reset_mock()
            access = {mid: dict(read=people[:count], source=people[:count]) for mid in members}
            with self.subTest(count=count):
                if count > 123:
                    with self.assertRaisesRegex(ValueError, "invalid state key or size"):
                        editions.activate(self.store, self.graph, *staged, access, expected=0, operator=people[0])
                    self.assertEqual(self.graph.prepare.call_count, 0)
                    self.assertIsNone(self.store.read("EDITIONS#rig"))
                else:
                    live = editions.activate(self.store, self.graph, *staged, access, expected=0, operator=people[0])
                    self.assertEqual(self.store.read("EDITIONS#rig"), live.head)
                    self.assertLessEqual(len(core.canonical(live.head)), store._MAX_STATE)
                    self.assertEqual(self.graph.prepare.call_count, 16)

        # Starting with 123 subjects per list, exercise exactly the serialized
        # state limit and the smallest possible overflow on the next generation.
        grants = list(access.values())
        for grant in grants[:8]:
            grant["read"].append(people[123])
            grant["source"].append(people[123])
        grants[8]["read"].extend([people[123], "ab"])
        exact = editions.activate(self.store, self.graph, *staged, access, expected=1, operator=people[0])
        self.assertEqual(len(core.canonical(exact.head)), store._MAX_STATE)
        grants[8]["read"][-1] += "c"
        self.graph.prepare.reset_mock()
        with self.assertRaisesRegex(ValueError, "invalid state key or size"):
            editions.activate(self.store, self.graph, *staged, access, expected=2, operator=people[0])
        self.graph.prepare.assert_not_called()
        self.assertEqual(self.store.read("EDITIONS#rig"), exact.head)

    def test_read_only_restart_and_missing_index(self):
        live = self.activate(self.stage())
        reopened = Objects.existing(self.folder)
        self.graph.prepare.reset_mock()
        self.build.reset_mock()
        self.verify.reset_mock()
        for name in ("put", "cas", "checkpoint"):
            self.enterContext(patch.object(reopened, name, side_effect=AssertionError(name)))
        again = editions.attach(reopened, self.graph, "rig", "reader")
        self.assertEqual((again.head, again.raw), (live.head, live.raw))
        self.assertEqual(self.verify.call_count, 3)
        for mid, engine in again.engines.items():
            self.assertTrue(engine.read_only)
            self.assertEqual(engine.head, live.engines[mid].head)
        self.tickets.pop()
        with self.assertRaises(ValueError):
            editions.attach(reopened, self.graph, "rig", "reader")
        self.build.assert_not_called()
        self.graph.prepare.assert_not_called()

    def test_restart_rechecks_head_grants_and_every_original(self):
        live = self.activate(self.stage())
        self.graph.prepare.reset_mock()
        with self.assertRaises(ValueError):
            editions.attach(self.store, self.graph, "rig", "unknown")
        read = self.store.read
        for changes in (dict(scope="other"), dict(ticket="0"*64), dict(generation=True)):
            bad = dict(live.head, **changes)
            with patch.object(self.store, "read", lambda k: bad if k == "EDITIONS#rig" else read(k)):
                with self.assertRaises(ValueError):
                    editions.attach(self.store, self.graph, "rig", "reader")
        last = self.doc["members"][-1]["documents"]["guide"]["source"]
        get = self.store.get
        with patch.object(self.store, "get", lambda ref: b"lost" if ref["sha256"] == last["sha256"] else get(ref)):
            with self.assertRaises(ValueError):
                editions.attach(self.store, self.graph, "rig", "reader")
        self.graph.prepare.assert_not_called()

    def test_rollback_retains_grants_by_original_across_changed_member_ids(self):
        original = self.stage()
        first = self.activate(original)
        self.doc["links"] = []
        second = self.stage()
        # A staged-only candidate has no activation history.
        with self.assertRaises(ValueError):
            editions.rollback(self.store, self.graph, "rig", second[1], expected=1, operator="reader")
        self.doc["members"][-1]["documents"]["guide"]["assets"][0]["kind"] = "text"
        new = self.stage()
        guide = digest(core.canonical(self.doc["members"][-1]))
        current = self.activate(new, 1, lambda access: access[guide]["source"].remove("former"))
        self.assertNotIn(guide, first.engines)
        for expected, operator in ((1, "reader"), (2, "former")):
            with self.assertRaises(ValueError):
                editions.rollback(self.store, self.graph, "rig", original[1], expected=expected, operator=operator)
        restored = editions.rollback(self.store, self.graph, "rig", original[1], expected=2, operator="reader")
        self.assertEqual((restored.raw, restored.head["generation"]), (original[0], 3))
        self.assertNotEqual(restored.head["ticket"], first.head["ticket"])
        self.assertEqual(self.store.read("EDITIONS#rig"), restored.head)
        for mid, engine in restored.engines.items():
            with self.assertRaises(ValueError):
                first.current(mid, "reader")
            if engine.head["edition"] == "r3":
                with self.assertRaises(ValueError):
                    restored.current(mid, "former")
            else:
                restored.current(mid, "former")
        with self.assertRaises(ValueError):
            current.current(guide, "reader")

    def test_rollback_cannot_restore_absent_sources_or_cross_scope(self):
        original = self.stage()
        self.activate(original)
        self.doc.update(members=self.doc["members"][:2], links=[])
        live = self.activate(self.stage(), 1)
        self.graph.prepare.reset_mock()
        for scope in ("rig", "other"):
            with self.assertRaises(ValueError):
                editions.rollback(self.store, self.graph, scope, original[1], expected=2, operator="reader")
        self.graph.prepare.assert_not_called()
        self.assertEqual(self.store.read("EDITIONS#rig"), live.head)
