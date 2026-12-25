"""R01/R02/R04/R07/R70. Synthetic native line and projection controls."""
from copy import deepcopy
from io import BytesIO
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from neat import core
from neat.store import MAX_BYTES
from . import editions, local_spans as spans, source_blocks
from .pipeline import Objects
from .test_local_pages import digest, pdf_bytes, source

SHEETS = [["Page 1", "A1: Green strip.", "Second line.", "Figure F3: Leaves."],
          ["Page 2", "Figure F3 (continued): Yellow.", "B1: Red strip."],
          ["Page 3", "Table T8: Count."]]


def bundle(member):
    return core.canonical(dict(schema="editions/spans-v1", members=[member], links=[], discovery=[], scope="rig"))


def archive(store, data, ref):
    return source_blocks.freeze(store, ref, len(data), (ref, BytesIO(data)))


def stage(store, data, member, enabled=True):
    raw = bundle(member)
    refs = {digest(core.canonical(member)): archive(store, data, source(data))}
    return editions.stage(store, raw, digest(raw), refs, local_pages=enabled)


def legacy(ref):
    row = dict(schema="legacy-span/v1", source=ref, id="old-7", page=1, index=0, label="Page 1",
               method="prior-native", line=98, quote="Green strip.\r\nSecond line.")
    return dict(row, sha256=digest(core.canonical(row)))


class Spans(unittest.TestCase):
    def setUp(self):
        self.data = pdf_bytes(lines=SHEETS)
        self.ref = source(self.data)
        self.store = Objects(self.enterContext(TemporaryDirectory()))

    def member(self, **kw):
        return spans.project(self.data, self.ref, 3, edition="r1", **kw)

    def test_raw_inventory_never_selects_an_edition(self):
        data = self.data
        ref = source(data, edition="unverified")
        pin = archive(self.store, data, ref)
        raw = spans.stage_inventory(self.store, ref, len(data), pin, 3)
        self.assertEqual(raw["schema"], "page-inventory/v1")
        self.assertIsNone(raw["edition"])
        self.assertEqual(raw["source"], ref)
        self.assertEqual([p["index"] for p in raw["pages"]], [0, 1, 2])
        self.assertEqual(len({p["id"] for p in raw["pages"]}), 3)
        self.assertEqual(raw, spans.stage_inventory(self.store, ref, len(data), pin, 3))
        self.assertIsNone(self.store.read("EDITIONS#rig"))
        for edition in (None, "unverified", "r2"):
            with self.assertRaises(ValueError):
                spans.project(data, ref, 3, edition=edition)
        with self.assertRaises(ValueError):
            spans.stage_inventory(self.store, dict(ref, version="rev-2"), len(data), pin, 3)
        with self.assertRaises(ValueError):
            editions.parse(bundle(raw), digest(bundle(raw)))

    def test_multiline_legacy_and_caption_navigation(self):
        approved = dict(page=1, line=4, quote=SHEETS[0][3])
        record = legacy(self.ref)
        member = self.member(captions=[approved], legacy=[record])
        doc = member["documents"]["atlas"]
        native, nav, second = doc["assets"]
        self.assertEqual([native["key"], second["key"]], ["A1", "B1"])
        self.assertEqual(native["parts"][0]["quote"], "A1: Green strip. Second line.")
        self.assertEqual((nav["kind"], nav["parts"][0]["quote"]), ("text", approved["quote"]))
        self.assertIsNone(nav["parts"][0]["occurrence"])
        self.assertIsNone(nav["parts"][0]["region"])
        projection = doc["projection"]
        self.assertEqual([p["states"] for p in projection["pages"]], ["mttn", "mct", "mc"])
        self.assertEqual([p["label"] for p in projection["pages"]], ["1", "2", "3"])
        self.assertEqual(sum(len(p["captions"]) for p in projection["pages"]), 3)
        binding, caption, _ = projection["bindings"]
        self.assertEqual(caption["kind"], "caption-navigation")
        self.assertEqual([(p["line"], p["start"], p["stop"]) for p in binding["lines"]],
                         [(2, 0, 16), (3, 0, 12)])
        self.assertEqual(projection["legacy"][0]["record"], record)
        self.assertEqual(projection["legacy"][0]["lines"][0], dict(line=2, start=4, stop=16))
        self.assertEqual(binding["legacy"], ["old-7"])
        self.assertEqual(binding["lines"], self.member()["documents"]["atlas"]["projection"]["bindings"][0]["lines"])
        with self.assertRaises(ValueError):
            stage(self.store, self.data, member, enabled=False)
        self.assertEqual(stage(self.store, self.data, member), stage(self.store, self.data, member))

    def test_no_skipping_held_lines_or_changing_coordinates(self):
        member = self.member(holds=[dict(page=1, line=3)])
        doc = member["documents"]["atlas"]
        self.assertEqual(doc["projection"]["pages"][0]["states"], "mthc")
        self.assertEqual(doc["assets"][0]["parts"][0]["quote"], "A1: Green strip.")
        for change in ("quote", "line", "label", "digest", "states", "removed", "binding"):
            altered = deepcopy(member)
            doc = altered["documents"]["atlas"]
            part = doc["assets"][0]["parts"][0]
            if change in part:
                part[change] = dict(quote="A1: Green strip. Second line.", line=3, label="3")[change]
            elif change == "states":
                doc["projection"]["pages"][0]["states"] = "mttc"
            elif change == "removed":
                doc["assets"].pop()
                doc["projection"]["bindings"].pop()
            elif change == "binding":
                doc["projection"]["bindings"][0]["lines"][0]["stop"] -= 1
            else:
                doc["source"]["sha256"] = "0"*64
            with self.subTest(change=change), self.assertRaises(ValueError):
                stage(self.store, self.data, altered)
        for kw in (dict(legacy=[legacy(self.ref)], holds=[dict(page=1, line=3)]),
                   dict(captions=[dict(page=2, line=2, quote=SHEETS[0][3])]),
                   dict(captions=[dict(page=1, line=3, quote=SHEETS[0][2])])):
            with self.assertRaises(ValueError):
                self.member(**kw)

    def test_independent_order_and_whitespace(self):
        from . import local_pages
        lines = ["Page 1", "A1: Green strip.", "Second line."]
        data = pdf_bytes(lines=[lines])
        with patch.object(local_pages, "_visible", return_value=[lines[0], lines[2], lines[1]]):
            doc = spans.project(data, source(data), 1, edition="r1")["documents"]["atlas"]
            self.assertEqual(len(doc["assets"]), 2)
        with patch.object(local_pages, "_visible", return_value=[*lines[:2], "Second  line."]):
            doc = spans.project(data, source(data), 1, edition="r1")["documents"]["atlas"]
            self.assertEqual([p["parts"][0]["quote"] for p in doc["assets"]], [lines[1]])
            self.assertEqual(doc["projection"]["pages"][0]["states"], "mtx")

    def test_held_or_missing_competitor_cannot_promote_named_support(self):
        from . import local_pages
        lines = ["Page 1", "A1: Green strip.", "A1: Blue strip."]
        data = pdf_bytes(lines=[lines])
        for visible, holds in ((lines, [dict(page=1, line=3)]), (lines[:2], [])):
            with patch.object(local_pages, "_visible", return_value=visible):
                doc = spans.project(data, source(data), 1, edition="r1", holds=holds)["documents"]["atlas"]
                self.assertEqual([a["key"] for a in doc["assets"]], ["page-1-line-2"])
        data = pdf_bytes(lines=[lines[:2]])
        with patch.object(local_pages, "_visible", return_value=lines):
            doc = spans.project(data, source(data), 1, edition="r1")["documents"]["atlas"]
            self.assertEqual([a["key"] for a in doc["assets"]], ["page-1-line-2"])

    def test_split_definition_and_crosswalk_remain_navigation(self):
        text = "A1: " + "red "*508 + "end"
        row = dict(page=1, id="b"*64, label="1", states="t")
        old = dict(record=dict(id="prior"), lines=[dict(line=1, start=0, stop=len(text))])
        records = list(spans._passages(row, [text], [text], [old]))
        self.assertEqual(len(records), 2)
        self.assertEqual(" ".join(a["parts"][0]["quote"] for a, _ in records), text)
        for asset, binding in records:
            self.assertEqual(asset["kind"], "text")
            self.assertEqual(binding["kind"], "fragment-navigation")
            self.assertEqual(binding["legacy"], [])

    def test_any_split_is_navigation_even_without_a_printed_key(self):
        for lines in ([f"Sample strip {n}." for n in range(33)], [" ".join(["red"]*510)],
                      ["x"*1100, "y"*1100]):
            row = dict(page=1, id="b"*64, label="1", states="t"*len(lines))
            with self.subTest(length=len(lines)):
                records = list(spans._passages(row, lines, lines, []))
                self.assertEqual(len(records), 2)
                self.assertEqual(" ".join(a["parts"][0]["quote"] for a, _ in records), " ".join(lines))
                self.assertEqual([b["kind"] for _, b in records], ["fragment-navigation"]*2)

    def test_legacy_projection_policy_cannot_reopen_old_fragment_roles(self):
        member = self.member()
        projection = member["documents"]["atlas"]["projection"]
        with patch.dict(projection, policy="outer-strip-join-space/v1"):
            raw = bundle(member)
            with self.assertRaises(ValueError):
                editions.parse(raw, digest(raw))

    def test_denied_discovery_source_never_discloses_key_presence(self):
        from .edition_reader import Reader
        from types import SimpleNamespace
        from dataclasses import asdict

        raw = bundle(self.member())
        plan = editions.parse(raw, digest(raw))
        found = asdict(next(iter(plan.assets)))
        def reject(mid):
            raise ValueError
        denied = SimpleNamespace(_begin=lambda: ("denied", reject, {}, plan))
        for pin in (found, dict(found, key="absent")):
            self.assertEqual(Reader.discover(denied, pin), dict(status="withheld"))

    def test_one_reader_only_caption_is_held_and_counted(self):
        from . import local_pages
        lines = ["Page 1", "A1: Green strip."]
        data = pdf_bytes(lines=[lines])
        with patch.object(local_pages, "_visible", return_value=[*lines, "Figure F3: Leaves."]):
            doc = spans.project(data, source(data), 1, edition="r1")["documents"]["atlas"]
            page, = doc["projection"]["pages"]
            self.assertEqual(page["extra"], 1)
            self.assertEqual(len(page["unmatched_captions"]), 1)
            self.assertEqual([a["key"] for a in doc["assets"]], ["A1"])

    def test_model_order_and_bounded_crosswalk_work(self):
        with patch.object(spans.embeddings, "initialize", side_effect=RuntimeError("model first")), \
                patch.object(spans.local_pages, "review") as parser:
            with self.assertRaisesRegex(RuntimeError, "model first"):
                self.member()
            parser.assert_not_called()
        with patch.object(spans.local_pages, "review") as parser:
            with self.assertRaises(ValueError):
                self.member(legacy=[legacy(self.ref)]*2049)
            parser.assert_not_called()

    def test_overlong_line_is_split_without_loss(self):
        text = " ".join(["red"]*510)
        chunks = list(spans.chunks([(2, text), (3, "blue")]))
        self.assertGreater(len(chunks), 1)
        self.assertEqual(" ".join(q for q, _ in chunks), text + " blue")
        for quote, parts in chunks:
            self.assertLessEqual(spans.tokens(quote), 512)
            self.assertEqual(quote, " ".join({2: text, 3: "blue"}[i][start:stop] for i, start, stop in parts))
        self.assertEqual(spans.tokens(" ".join(["red"]*508)), 512)


def dense(count):
    """Genuine pages with one separately addressable printed key per line."""
    from reportlab.pdfgen.canvas import Canvas

    buf = BytesIO()
    canvas = Canvas(buf, pagesize=(1600, 840), invariant=1)
    for start in range(0, count, 48):
        canvas.setFont("Helvetica", 8)
        canvas.drawString(12, 820, f"Page {start//48+1}")
        for i in range(start, min(start+48, count)):
            canvas.drawString(12, 804-(i-start)*16, f"K{i}: " + "green " * 64 + "tile.")
        canvas.showPage()
    canvas.save()
    return buf.getvalue()


class Capacity(unittest.TestCase):
    def test_real_dense_manifest_and_replay(self):
        data = dense(4097)
        member = spans.project(data, source(data), 86, edition="r1")
        doc = member["documents"]["atlas"]
        self.assertEqual(len(doc["assets"]), 4097)
        self.assertEqual([a["key"] for a in doc["assets"]], [f"K{i}" for i in range(4097)])
        raw = bundle(member)
        self.assertGreater(len(raw), MAX_BYTES)
        store = Objects(self.enterContext(TemporaryDirectory()))
        seal = stage(store, data, member)
        self.assertEqual(seal, stage(store, data, member))
        revived, plan = editions._sealed(store, "rig", digest(raw), seal)
        self.assertEqual(revived, raw)
        self.assertEqual(len(plan.assets), 4097)
        self.assertLessEqual(editions.preflight(plan), 512)
        with self.assertRaises(ValueError):
            old = core.canonical(dict(schema="editions/v1", members=[member], links=[], scope="rig"))
            editions.parse(old, digest(old))
        doc["assets"] *= 2
        oversized = bundle(member)
        with self.assertRaises(ValueError):
            editions.parse(oversized, digest(oversized))
