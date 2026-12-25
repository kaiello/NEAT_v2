"""R67. Reject inconsistent observations even under freshly recomputed transport pins."""
from copy import deepcopy
from io import BytesIO
import unittest

from reportlab.pdfgen.canvas import Canvas

from neat import core
from tests.card8a_fixture import fixture
from tests.card8a_portable import BytesStore
from tools.assets8a import portable
from tools.assets8a.inventory import identity, inventory


def repack(store, source, manifest):
    """Independent writer. Make canonical shards and a matching package ID without export."""
    doc = dict(manifest)
    doc.pop("layout", None)
    schema = "portable8a/v1"
    package = core.identify(schema, source, doc)
    prefix = f"asset-packages/v1/pavilion/{package}"
    pages, assets, edges = (doc.pop(k) for k in ("pages", "assets", "relations"))
    shards = []
    for page in pages:
        n = page["page"]
        rows = [a for a in assets if a["page"] == n]
        ids = {a["id"] for a in rows}
        shard = dict(schema=schema, package_id=package, page=page, assets=rows,
                     relations=[e for e in edges if e["source"] in ids])
        ref = store.put(f"{prefix}/pages/{n:04}.json", core.canonical(shard))
        shards.append(dict(page=n, ref=ref))
    root = dict(schema=schema, package_id=package, original=source, header=doc, shards=shards)
    return dict(schema=schema, scope="pavilion", profile=doc["profile"], package_id=package,
                root=store.put(prefix + "/root.json", core.canonical(root)))


def reidentify(doc, item):
    old = item["id"]
    item["id"] = identity(doc, item)
    for edge in doc["relations"]:
        for key in ("source", "target"):
            if edge[key] == old:
                edge[key] = item["id"]


class Registry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = fixture()
        cls.base = inventory(cls.raw, "pavilion", "r1", "manual", "v1", [1, 2])

    def setUp(self):
        self.store = BytesStore()
        self.source = self.store.put("sources/pavilion/r1/manual.pdf", self.raw)
        self.args = dict(scope="pavilion", original=self.source)

    def reject(self, doc, page=1, **kwargs):
        before = len(self.store.objects)
        with self.assertRaises(ValueError):
            portable.export(self.store, doc, self.source, **kwargs)
        self.assertEqual(len(self.store.objects), before)
        pointer = repack(self.store, self.source, doc)
        with self.assertRaises(ValueError):
            portable.load(self.store, pointer, **self.args, **kwargs)
        if page is not None:
            with self.assertRaises(ValueError):
                portable.load_page(self.store, pointer, page=page, **self.args, **kwargs)

    def test_sparse_plan_and_independent_reader_control(self):
        plan = dict(page_count=9, pages=[3, 4, 7, 8])
        doc = inventory(self.raw, "pavilion", "r1", "manual", "v1", plan["pages"])
        self.assertEqual(doc["profile"], "docling47-pdfium430-en240-v7")
        self.assertEqual(doc["plan"], plan)
        self.assertEqual([a["occurrence"] for a in doc["assets"][:2]], [0, 1])
        pointer = repack(self.store, self.source, doc)
        doc.pop("layout")
        self.assertEqual(portable.load(self.store, pointer, **self.args, plan=plan), doc)
        self.assertEqual(portable.load_page(self.store, pointer, page=7, **self.args, plan=plan)["page"],
                         doc["pages"][2])
        self.reject(doc, page=3, plan=dict(page_count=9, pages=[3, 4, 7]))
        first, second = doc["assets"][:2]
        second.update(box=first["box"], placement=first["placement"])
        reidentify(doc, second)
        self.reject(doc, page=3)

    def test_count_and_selection_cannot_replace_trusted_plan(self):
        self.reject(dict(self.base, page_count=2))
        for pages in ([1], [2, 1], [True, 2], [1, 3]):
            with self.subTest(pages=pages):
                self.reject(dict(self.base, plan=dict(page_count=9, pages=pages)))
        forged = dict(self.base, page_count=2, plan=dict(page_count=2, pages=[1, 2]))
        self.reject(forged, plan=dict(page_count=9, pages=[1, 2]))
        self.reject(self.base, plan=dict(page_count=9, pages=[True, 2]))

    def test_old_profile_cannot_be_selected_even_explicitly(self):
        for old in ("docling47-pdfium430-en240-v3", "docling47-pdfium430-en240-v4",
                    "docling47-pdfium430-en240-v5", "docling47-pdfium430-en240-v6"):
            with self.subTest(profile=old):
                reads = self.store.reads
                self.reject(dict(self.base, profile=old), profile=old)
                self.assertEqual(self.store.reads, reads)

    def test_line_and_caption_ownership(self):
        for change in (dict(ref=self.base["assets"][0]["caption_ref"]), dict(ref="#/texts/00"),
                       dict(text=5), dict(text=""), dict(kind="debug"), dict(box=[-1, 0, 10, 10]),
                       dict(box=[20, 10, 5, 15]), dict(box=[0, False, 10, 10])):
            with self.subTest(change=change):
                doc = deepcopy(self.base)
                doc["pages"][0]["lines"][0].update(change)
                self.reject(doc)
        for change in (dict(occurrence=1), dict(occurrence=False), dict(name="A2"),
                       dict(layout_ref="#/tables/0")):
            with self.subTest(change=change):
                doc = deepcopy(self.base)
                doc["assets"][0].update(change)
                reidentify(doc, doc["assets"][0])
                self.reject(doc)

    def test_window_references_cannot_alias(self):
        doc = deepcopy(self.base)
        first, second = doc["assets"]
        ref = first["caption_ref"]
        for line in doc["pages"][1]["lines"]:
            if line["ref"] == second["caption_ref"]:
                line["ref"] = ref
        second["caption_ref"] = doc["relations"][1]["target"] = ref
        self.reject(doc, page=2)
        doc = deepcopy(self.base)
        doc["assets"][1]["layout_ref"] = doc["assets"][0]["layout_ref"]
        self.reject(doc, page=None)  # A single shard cannot see sibling picture references.

    def test_typed_geometry_and_counts(self):
        for change in (dict(rotation=True), dict(rotation=45), dict(origin="top_left"),
                       dict(pixel_size=[960, 801]), dict(device_rotation=False), dict(debug=True),
                       dict(visible=[0, 0, 481, 400]), dict(corner_pixels=[[0, 0]] * 4)):
            with self.subTest(change=change):
                doc = deepcopy(self.base)
                doc["pages"][0]["geometry"].update(change)
                reidentify(doc, doc["assets"][0])
                self.reject(doc)
        for change in (dict(docling_paths=-1), dict(docling_bitmaps=True)):
            self.reject(dict(self.base, pages=[self.base["pages"][0] | change, self.base["pages"][1]]))

    def test_fractional_crop_origin_preserves_the_actual_device_size(self):
        raw = BytesIO()
        pdf = Canvas(raw, pagesize=(500, 500), invariant=1)
        for right in (470.1, 470.25):
            for angle in (0, 90, 180, 270):
                pdf.setPageRotation(angle)
                pdf.setCropBox((10.1, 10.1, right, 480.1))
                pdf.drawString(70, 70, "Plain baseline.")
                pdf.showPage()
        pdf.save()
        self.store = BytesStore()
        self.source = self.args["original"] = self.store.put(self.source["key"], raw.getvalue())
        doc = inventory(raw.getvalue(), "pavilion", "r1", "manual", "v1")
        pointer = portable.export(self.store, doc, self.source)
        pages = portable.load(self.store, pointer, **self.args)["pages"]
        self.assertEqual([p["geometry"]["pixel_size"] for p in pages],
                         [[920, 940], [940, 920]] * 2 + [[921, 940], [940, 921]] * 2)
        for field in ("pixel_size", "corner_pixels"):
            doc["pages"][4]["geometry"][field] = doc["pages"][0]["geometry"][field]
        self.reject(doc, page=5)

    def test_unrelated_in_frame_pixels_and_carrier(self):
        doc = inventory(self.raw, "pavilion", "r1", "manual", "v1", [4])
        doc["pages"][0]["placements"][doc["assets"][0]["placement"]]["pixels"] = [1, 1, 100, 100]
        with self.subTest("vector pixels"):
            self.reject(doc, page=4)
        doc = deepcopy(self.base)
        shapes = doc["pages"][0]["placements"]
        # A valid vector that only touches a corner of the band cannot carry it.
        box = [50, 285, 80, 315]
        shapes.insert(-1, dict(kind="vector", box=box, components=[box], pixels=[100, 170, 160, 230]))
        shapes[-1]["carrier"] = len(shapes)-2
        doc["assets"][0]["placement"] = len(shapes)-1
        with self.subTest("unrelated carrier"):
            self.reject(doc)

    def test_invalid_placement_carrier_and_components(self):
        for change in (dict(pixels=[24, 15, 5, 7]), dict(pixels=[0, 0, 961, 1]), dict(pixels=None),
                       dict(pixels=[0.0, 1, 3, 4]), dict(carrier=-1), dict(carrier=999),
                       dict(carrier=True), dict(carrier=0), dict(debug={"raw": 1})):
            with self.subTest(change=change):
                doc = deepcopy(self.base)
                doc["pages"][0]["placements"][doc["assets"][0]["placement"]].update(change)
                self.reject(doc)
        for change in (dict(components=[]), dict(components=[[1, 1, 2, 2]]),
                       dict(components=[[2, 2, 1, 1]]), dict(carrier=0)):
            with self.subTest(change=change):
                doc = deepcopy(self.base)
                next(s for s in doc["pages"][0]["placements"] if s["kind"] == "vector").update(change)
                self.reject(doc)

    def test_foreground_members(self):
        raw = BytesIO()
        page = Canvas(raw, pagesize=(400, 500), invariant=1)
        for rect in ((35, 196, 330, 230), (120, 187, 160, 6), (64, 123, 105, 60), (221, 123, 105, 60)):
            page.rect(*rect, fill=1, stroke=0)
        page.drawCentredString(200, 84, "Figure M45: Diptych.")
        page.showPage()
        page.save()
        self.store = BytesStore()
        self.source = self.args["original"] = self.store.put(self.source["key"], raw.getvalue())
        doc = inventory(raw.getvalue(), "pavilion", "r1", "manual", "v1")
        pointer = portable.export(self.store, doc, self.source)
        idx = doc["assets"][0]["placement"]
        band = portable.load(self.store, pointer, **self.args)["pages"][0]["placements"][idx]
        first, last = band["members"]
        for members in ([], [first, first], [band["carrier"], last], [first, idx],
                        [first, 999], [first, True], [first, -1]):
            with self.subTest(members=members):
                bad = deepcopy(doc)
                bad["pages"][0]["placements"][idx]["members"] = members
                self.reject(bad)
