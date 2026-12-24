"""R67. Versioned, private inventory transport. Only the optional smoke uses a PDF engine."""
from collections import Counter
from hashlib import sha256
from math import ceil
import struct
from sys import float_info
from typing import Protocol, TypedDict

from neat import core
from neat.core import require
from . import contract


class Ref(TypedDict):
    key: str
    version: str
    sha256: str


class Store(Protocol):
    def put(self, key: str, raw: bytes) -> Ref: ...
    def get(self, ref: Ref) -> bytes: ...


class Invocation(TypedDict):
    schema: str
    scope: str
    profile: str
    package_id: str
    root: Ref


class Plan(TypedDict):
    page_count: int
    pages: list[int]


SCHEMA = "portable8a/v1"
DEFAULT_PROFILE = contract.PROFILE
ROOT_LIMIT = 64 * 1024
PAGE_LIMIT = 2 * 1024 * 1024
HEADER = "schema scope edition document version sha256 profile page_count plan"
ASSET = "page label kind name caption caption_box continued geometry box occurrence id caption_ref placement reason status"


def _ref(ref: Ref, key: str) -> None:
    core.shape(ref, "key version sha256")
    require(ref["key"] == key and core.matches(core.ID, ref["sha256"]))
    version = ref["version"]
    require(core.matches(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,127}", version)
            and version.lower() not in ("null", "latest"))


def _read(store: Store, ref: Ref, limit: int) -> bytes:
    raw = store.get(dict(ref))
    require(type(raw) is bytes and 0 < len(raw) <= limit and sha256(raw).hexdigest() == ref["sha256"])
    return raw


def _json(store: Store, ref: Ref, limit: int) -> dict:
    raw = _read(store, ref, limit)
    item = core.decode(raw)
    require(type(item) is dict and core.canonical(item) == raw)
    return item


def _write(store: Store, key: str, raw: bytes) -> Ref:
    ref = store.put(key, raw)
    _ref(ref, key)
    require(_read(store, ref, len(raw)) == raw)
    return dict(ref)


def _plan(plan: Plan) -> None:
    core.shape(plan, "page_count pages")
    count, pages = plan["page_count"], plan["pages"]
    require(type(count) is int and 1 <= count <= 1024)
    require(type(pages) is list and 1 <= len(pages) <= 16
            and all(type(n) is int and 1 <= n <= count for n in pages)
            and pages == sorted(set(pages)))


def _header(head: dict, scope: str, original: Ref, profile: str, plan: Plan | None) -> None:
    core.shape(head, HEADER)
    require(head["schema"] == contract.SCHEMA and head["scope"] == scope
            and head["profile"] == profile == DEFAULT_PROFILE)
    require(all(core.matches(core.SLUG, head[k]) for k in ("scope", "edition", "document", "profile")))
    _plan(head["plan"])
    require(type(head["page_count"]) is int and head["page_count"] == head["plan"]["page_count"])
    if plan is not None:
        _plan(plan)
        require(plan == head["plan"])
    _ref(original, f"sources/{scope}/{head['edition']}/{head['document']}.pdf")
    require(all(original[k] == head[k] for k in ("version", "sha256")))


def _verify_pdf(store: Store, original: Ref) -> None:
    raw = _read(store, original, 64 * 1024 * 1024)
    require(raw.startswith(b"%PDF-") and raw.rstrip().endswith(b"%%EOF"))


def _selection(rows: list[dict], head: dict) -> None:
    require(type(rows) is list and len(rows) == len(head["plan"]["pages"]))
    for row, n in zip(rows, head["plan"]["pages"], strict=True):
        require(type(row) is dict and type(row.get("page")) is int and row["page"] == n)


def _box(box: list, bounds: list | None = None) -> None:
    require(type(box) is list and len(box) == 4
            and all(type(x) in (int, float) and abs(x) <= float_info.max for x in box)
            and box[0] < box[2] and box[1] < box[3])
    if bounds is not None:
        require(bounds[0] <= box[0] and bounds[1] <= box[1]
                and box[2] <= bounds[2] and box[3] <= bounds[3])


def _same(actual, expected) -> bool:
    # JSON alone normalizes Python tuples. Python equality alone aliases True and 1.
    return actual == expected and core.canonical(actual) == core.canonical(expected)


def _frame(g: dict) -> None:
    core.shape(g, "media crop visible rotation units origin pixel_origin pixel_size "
                  "scale device_rotation device_transform corner_pixels")
    for key in ("media", "crop", "visible"):
        _box(g[key])
    m, c = g["media"], g["crop"]
    require(g["visible"] == [max(m[0], c[0]), max(m[1], c[1]), min(m[2], c[2]), min(m[3], c[3])])
    require(g["units"] == "pdf_user_space" and g["origin"] == "bottom_left"
            and g["pixel_origin"] == "top_left" and g["device_transform"] == "FPDF_PageToDevice"
            and type(g["device_rotation"]) is int and g["device_rotation"] == 0
            and type(g["scale"]) is int and g["scale"] == 2)
    angle, size = g["rotation"], g["pixel_size"]
    require(type(angle) is int and angle in (0, 90, 180, 270))
    require(type(size) is list and len(size) == 2 and all(type(x) is int and 0 < x <= 4800 for x in size))
    w, h = size
    x, y, r, t = g["visible"]
    # FPDF_GetPageWidthF/HeightF round the extent to a C float before rendering.
    require(w*h <= 16_000_000 and max(r-x, t-y) < 2401)
    extents = struct.unpack("ff", struct.pack("ff", r-x, t-y))
    expected = [ceil(side*2) for side in extents]
    require(size == (expected[::-1] if angle in (90, 270) else expected))
    corners = [[0, h], [w, h], [w, 0], [0, 0]]
    offset = angle // 90
    require(_same(g["corner_pixels"], corners[-offset:] + corners[:-offset]))


def _pixels(g: dict, box: list, rect: list) -> None:
    """Check both diagonal endpoints in the recorded right-angle display frame."""
    _box(rect, [0, 0, *g["pixel_size"]])
    require(all(type(v) is int for v in rect))
    l, b, r, t = g["visible"]
    bl, br, _, tl = g["corner_pixels"]
    for axis in (0, 1):
        dx, dy = (br[axis]-bl[axis])/(r-l), (tl[axis]-bl[axis])/(t-b)
        projected = [bl[axis] + dx*(x-l) + dy*(y-b) for x, y in (box[:2], box[2:])]
        require(abs(rect[axis]-min(projected)) <= 1 and abs(rect[axis+2]-max(projected)) <= 1)


def _band(page: dict, band: dict, i: int) -> None:
    shapes, carrier = page["placements"], band["carrier"]
    require(type(carrier) is int and 0 <= carrier < i and band["pixels"])
    body = shapes[carrier]
    require(body["pixels"] and body["kind"] == ("vector" if page["method"] == "native" else "raster"))
    l, t, r, b = band["pixels"]
    x, y, right, bottom = body["pixels"]
    require(min(r, right)-max(l, x) >= .8*(r-l) and min(b, bottom)-max(t, y) >= .65*(b-t))
    if "members" in band:
        members = band["members"]
        require(body["kind"] == "vector" and type(members) is list and 2 <= len(members) < i
                and all(type(j) is int and 0 <= j < i for j in members)
                and carrier not in members and members == sorted(set(members)))
        for j in members:
            require(shapes[j]["kind"] == "vector")
            _box(shapes[j]["pixels"], [l-2, t-2, r+2, b+2])


def _placements(page: dict) -> None:
    shapes, g = page["placements"], page["geometry"]
    require(type(shapes) is list and len(shapes) <= 8192)
    for i, s in enumerate(shapes):
        require(type(s) is dict and s.get("kind") in ("raster", "form", "vector", "foreground"))
        extra = ""
        if s["kind"] == "vector":
            extra = " components"
        elif s["kind"] == "foreground":
            extra = " carrier members" if "members" in s else " carrier"
        core.shape(s, "kind box pixels" + extra)
        _box(s["box"], g["visible"] if s["pixels"] is not None else None)
        if s["pixels"] is not None:
            _pixels(g, s["box"], s["pixels"])
        if s["kind"] == "vector":
            parts = s["components"]
            require(type(parts) is list and 1 <= len(parts) <= 8192)
            for part in parts:
                _box(part, s["box"])
            x, y, r, t = zip(*parts)
            require(s["box"] == [min(x), min(y), max(r), max(t)])
        elif s["kind"] == "foreground":
            _band(page, s, i)


class _Window:
    """Docling refs are consecutive per collection. A lone later shard has unknown offsets."""

    def __init__(self, partial: bool = False):
        self.indices = {} if partial else dict(texts=0, pictures=0, tables=0)
        self.previous: list[dict] | None = None if partial else []

    def claim(self, ref: str, collection: str) -> None:
        require(core.matches(rf"#/{collection}/(0|[1-9][0-9]{{0,4}})", ref))
        index = int(ref.rsplit("/", 1)[1])
        require(index < 16*2048 and index == self.indices.get(collection, index))
        self.indices[collection] = index + 1


def _captions(page: dict, window: _Window) -> list:
    require(type(page["lines"]) is list and len(page["lines"]) <= 2048)
    captions = []
    length = 0
    for line in page["lines"]:
        core.shape(line, "text box kind ref")
        window.claim(line["ref"], "texts")
        require(type(line["text"]) is str and line["text"].strip()
                and line["kind"] in ("caption", "section_header", "text"))
        length += len(line["text"])
        require(length <= 64000)
        if line["box"] is not None:
            _box(line["box"], page["geometry"]["visible"])
        parsed = contract.parse(line["text"])
        require((parsed is not None) == (line["kind"] == "caption"))
        if parsed:
            captions.append((line, parsed))
    return captions


def _observations(head: dict, page: dict, rows: list[dict], window: _Window) -> None:
    captions = _captions(page, window)
    require(type(rows) is list and len(rows) == len(captions))
    names, placements = Counter(), Counter()
    for ordinal, (row, (line, parsed)) in enumerate(zip(rows, captions, strict=True)):
        require(type(row) is dict)
        core.shape(row, ASSET + (" layout_ref" if row.get("box") is not None else ""))
        require(type(row["page"]) is int and row["page"] == page["page"] and row["label"] == page["label"]
                and type(row["occurrence"]) is int and row["occurrence"] == ordinal
                and type(row["continued"]) is bool and (row["kind"], row["name"], row["continued"]) == parsed)
        require(row["caption_ref"] == line["ref"] and row["caption"] == line["text"]
                and _same(row["caption_box"], line["box"]) and _same(row["geometry"], page["geometry"])
                and row["id"] == contract.identity(head, row))
        names[row["kind"], row["name"]] += 1
        i = row["placement"]
        if i is not None:
            require(type(i) is int and 0 <= i < len(page["placements"]) and row["caption_box"])
            shape = page["placements"][i]
            require(shape["pixels"])
            placements[i] += 1
            if row["box"] is not None:
                require(_same(row["box"], shape["box"]))
                window.claim(row["layout_ref"], "tables" if row["kind"] == "table" else "pictures")
    for row in rows:
        i, reason = row["placement"], row["reason"]
        if names[row["kind"], row["name"]] > 1:
            require(reason == "duplicate_caption")
        elif i is None:
            require(reason in ("ambiguous", "unlocated"))
        elif placements[i] > 1:
            require(reason == "shared_placement")
        else:
            require(reason == "unique" or (reason == "missing_predecessor" and row["continued"]))
        require((row["box"] is not None) == (reason in ("unique", "missing_predecessor")))
        require(row["status"] == ("candidate" if reason == "unique" else "unresolved"))


def _registry(head: dict, shard: dict, window: _Window) -> None:
    page, rows, edges = shard["page"], shard["assets"], shard["relations"]
    core.shape(page, "page index label method geometry png_sha256 lines placements docling_bitmaps docling_paths")
    n = page["page"]
    require(type(n) is int and type(page["index"]) is int and page["index"] == n - 1
            and page["method"] in ("native", "ocr") and core.matches(core.ID, page["png_sha256"]))
    require(page["label"] is None or core.matches(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", page["label"]))
    require(all(type(page[k]) is int and page[k] >= 0 for k in ("docling_bitmaps", "docling_paths")))
    _frame(page["geometry"])
    _placements(page)
    _observations(head, page, rows, window)
    require(type(edges) is list)
    expected = []
    ids = {row["id"] for row in rows}
    for row in rows:
        expected.append(dict(kind="caption", source=row["id"], target=row["caption_ref"]))
        if not (row["continued"] and row["box"]):
            continue
        if window.previous is None:
            # An individual shard cannot verify an adjacent shard's target.
            if row["reason"] == "missing_predecessor":
                continue
            require(n-1 in head["plan"]["pages"] and len(edges) > len(expected))
            edge = edges[len(expected)]
            core.shape(edge, "kind source target")
            target = edge["target"]
            require(core.matches(core.ID, target) and target not in ids)
        else:
            prior = contract.predecessor(window.previous, row)
            require((prior is None) == (row["reason"] == "missing_predecessor"))
            if prior is None:
                continue
            target = prior["id"]
        expected.append(dict(kind="continues", source=row["id"], target=target))
    require(edges == expected)
    window.previous = rows


def _split(doc: dict, head: dict, package: str) -> list[tuple[int, bytes]]:
    """Validate all shards before writing the first one."""
    pages = doc["pages"]
    require(all(type(doc[k]) is list for k in ("pages", "assets", "relations")))
    _selection(pages, head)
    require(all(type(a) is dict and type(a.get("page")) is int and core.matches(core.ID, a.get("id"))
                for a in doc["assets"]))
    require(all(type(r) is dict and core.matches(core.ID, r.get("source")) for r in doc["relations"]))
    out, window, seen = [], _Window(), set()
    edge_count = 0
    for page in pages:
        n = page["page"]
        assets = [a for a in doc["assets"] if a["page"] == n]
        ids = {a["id"] for a in assets}
        require(len(ids) == len(assets) and seen.isdisjoint(ids))
        seen.update(ids)
        relations = [r for r in doc["relations"] if r["source"] in ids]
        require(doc["assets"][len(seen)-len(ids):len(seen)] == assets)
        require(doc["relations"][edge_count:edge_count+len(relations)] == relations)
        edge_count += len(relations)
        shard = dict(schema=SCHEMA, package_id=package, page=page, assets=assets, relations=relations)
        _registry(head, shard, window)
        raw = core.canonical(shard)
        require(len(raw) <= PAGE_LIMIT)
        out.append((n, raw))
    require(len(seen) == len(doc["assets"]) and edge_count == len(doc["relations"]))
    return out


def _prefix(scope: str, package: str) -> str:
    require(core.matches(core.SLUG, scope) and core.matches(core.ID, package))
    return f"asset-packages/v1/{scope}/{package}"


def export(store: Store, manifest: dict, original: Ref, *, previous: Invocation | None = None,
           profile: str = DEFAULT_PROFILE, plan: Plan | None = None) -> Invocation:
    """Publish no authority. Checkpoint the returned pointer to make a retry write-free."""
    doc = dict(manifest)
    doc.pop("layout", None)
    core.shape(doc, HEADER + " pages assets relations")
    head = {k: doc[k] for k in HEADER.split()}
    scope = head["scope"]
    _header(head, scope, original, profile, plan)
    package = core.identify(SCHEMA, original, doc)
    prefix = _prefix(scope, package)
    if previous is not None:
        require(load(store, previous, scope=scope, original=original, profile=profile, plan=plan) == doc
                and previous["package_id"] == package)
        return core.decode(core.canonical(previous))
    _verify_pdf(store, original)
    parts = _split(doc, head, package)
    shards = [dict(page=n, ref=_write(store, f"{prefix}/pages/{n:04}.json", raw)) for n, raw in parts]
    root = core.canonical(dict(schema=SCHEMA, package_id=package, original=original, header=head, shards=shards))
    require(len(root) <= ROOT_LIMIT)
    pointer = Invocation(schema=SCHEMA, scope=scope, profile=head["profile"], package_id=package,
                         root=_write(store, prefix + "/root.json", root))
    require(load(store, pointer, scope=scope, original=original, profile=profile, plan=plan) == doc)
    return pointer


def _open(store: Store, invocation: Invocation, scope: str, original: Ref, profile: str,
          plan: Plan | None) -> dict:
    core.shape(invocation, "schema scope profile package_id root")
    require(invocation["schema"] == SCHEMA and invocation["scope"] == scope)
    require(invocation["profile"] == profile == DEFAULT_PROFILE)
    package = invocation["package_id"]
    prefix = _prefix(scope, package)
    _ref(invocation["root"], prefix + "/root.json")
    require(len(core.canonical(invocation)) <= 2048)
    root = _json(store, invocation["root"], ROOT_LIMIT)
    core.shape(root, "schema package_id original header shards")
    require(root["schema"] == SCHEMA and root["package_id"] == package and root["original"] == original)
    head = root["header"]
    _header(head, scope, original, profile, plan)
    _selection(root["shards"], head)
    _verify_pdf(store, original)
    for s in root["shards"]:
        core.shape(s, "page ref")
        _ref(s["ref"], f"{prefix}/pages/{s['page']:04}.json")
    return root


def _shard(store: Store, root: dict, entry: dict, window: _Window) -> dict:
    shard = _json(store, entry["ref"], PAGE_LIMIT)
    core.shape(shard, "schema package_id page assets relations")
    require(shard["schema"] == SCHEMA and shard["package_id"] == root["package_id"]
            and type(shard["page"]) is dict and shard["page"].get("page") == entry["page"])
    _registry(root["header"], shard, window)
    return shard


def load_page(store: Store, invocation: Invocation, *, scope: str, original: Ref, page: int,
              profile: str = DEFAULT_PROFILE, plan: Plan | None = None) -> dict:
    """Read an individual shard from a trusted, previously validated root."""
    require(type(page) is int and 1 <= page <= 1024)
    root = _open(store, invocation, scope, original, profile, plan)
    for i, entry in enumerate(root["shards"]):
        if entry["page"] == page:
            return _shard(store, root, entry, _Window(partial=i > 0))
    raise ValueError("physical page outside inventory")


def load(store: Store, invocation: Invocation, *, scope: str, original: Ref,
         profile: str = DEFAULT_PROFILE, plan: Plan | None = None) -> dict:
    """Rebuild a detached registry and verify all continuations before returning it."""
    root = _open(store, invocation, scope, original, profile, plan)
    doc = dict(root["header"], pages=[], assets=[], relations=[])
    window = _Window()
    for entry in root["shards"]:
        shard = _shard(store, root, entry, window)
        doc["pages"].append(shard["page"])
        doc["assets"].extend(shard["assets"])
        doc["relations"].extend(shard["relations"])
    require(len(doc["assets"]) == len({a["id"] for a in doc["assets"]}))
    require(core.identify(SCHEMA, original, doc) == root["package_id"])
    return doc


def smoke() -> dict:
    """Optional CLI probe. Only the producer needs the research layout stack."""
    from tests.card8a_fixture import fixture
    from tests.card8a_portable import BytesStore
    from tools.cloud_evidence import observe
    from .inventory import inventory

    store = BytesStore()
    raw = fixture()
    source = store.put("sources/pavilion/r1/manual.pdf", raw)
    doc = inventory(raw, "pavilion", "r1", "manual", source["version"], pages=[1, 2])
    pointer = export(store, doc, source)
    count = len(store.objects)
    require(export(store, doc, source, previous=pointer) == pointer and len(store.objects) == count)
    args = dict(scope="pavilion", original=source)
    full = load(store, pointer, **args)
    second = load_page(store, pointer, page=2, **args)
    require(second["assets"] == full["assets"][1:])
    item = observe(full["scope"] + "/" + full["document"], full["edition"], raw)
    return dict(input=item, pages=len(full["pages"]), assets=len(full["assets"]), relations=len(full["relations"]),
                pointer_bytes=len(core.canonical(pointer)), validated_retry=True, single_page=True)
