"""R67. Versioned, private inventory transport. Only the optional smoke uses a PDF engine."""
from hashlib import sha256
from typing import Protocol, TypedDict

from neat import core
from neat.core import require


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


SCHEMA = "portable8a/v1"
DEFAULT_PROFILE = "docling47-pdfium430-en240-v2"
ROOT_LIMIT = 64 * 1024
PAGE_LIMIT = 2 * 1024 * 1024
PINS = "schema scope edition document version sha256 profile"
HEADER = PINS + " page_count"
STABLE = "page label kind name caption caption_box continued geometry box"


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


def _header(head: dict, scope: str, original: Ref, profile: str) -> None:
    core.shape(head, HEADER)
    require(head["schema"] == "assets8a/v1" and head["scope"] == scope and head["profile"] == profile)
    require(all(core.matches(core.SLUG, head[k]) for k in ("scope", "edition", "document", "profile")))
    require(type(head["page_count"]) is int and 1 <= head["page_count"] <= 1024)
    _ref(original, f"sources/{scope}/{head['edition']}/{head['document']}.pdf")
    require(all(original[k] == head[k] for k in ("version", "sha256")))


def _verify_pdf(store: Store, original: Ref) -> None:
    raw = _read(store, original, 64 * 1024 * 1024)
    require(raw.startswith(b"%PDF-") and raw.rstrip().endswith(b"%%EOF"))


def _numbers(numbers: list[int], head: dict) -> None:
    require(1 <= len(numbers) <= 16 and all(type(n) is int and 1 <= n <= head["page_count"]
                                         for n in numbers) and numbers == sorted(set(numbers)))


def _registry(head: dict, shard: dict, previous: dict | None) -> None:
    """Validate one page. A lone shard can check an edge's shape but cannot resolve its target."""
    page = shard["page"]
    core.shape(page, "page index label method geometry png_sha256 lines placements docling_bitmaps docling_paths")
    n = page["page"]
    require(type(n) is int and type(page["index"]) is int and page["index"] == n - 1
            and page["method"] in ("native", "ocr") and core.matches(core.ID, page["png_sha256"]))
    require(type(page["lines"]) is list and len(page["lines"]) <= 2048
            and type(page["placements"]) is list and len(page["placements"]) <= 8192)
    captions = {}
    for line in page["lines"]:
        core.shape(line, "text box kind ref")
        if line["kind"] == "caption":
            require(core.matches(r"#/texts/[0-9]+", line["ref"]) and line["ref"] not in captions)
            captions[line["ref"]] = (line["text"], line["box"])
    pins = {k: head[k] for k in PINS.split()}
    expected = []
    require(type(shard["assets"]) is list and type(shard["relations"]) is list)
    for a in shard["assets"]:
        core.shape(a, STABLE + " id caption_ref placement reason status" +
                   (" layout_ref" if "layout_ref" in a else ""))
        require(type(a["page"]) is int and a["page"] == n and a["geometry"] == page["geometry"]
                and a["label"] == page["label"] and type(a["continued"]) is bool
                and a["kind"] in ("figure", "table") and type(a["name"]) is str)
        require(captions.pop(a["caption_ref"], None) == (a["caption"], a["caption_box"]))
        # Same portable identity as R61, without importing the layout engine.
        stable = {k: a[k] for k in STABLE.split()}
        require(a["id"] == core.identify("original-asset-v1", pins, stable))
        if a["box"] is not None:
            i = a["placement"]
            require(type(i) is int and 0 <= i < len(page["placements"])
                    and a["box"] and a["box"] == page["placements"][i]["box"])
        if a["status"] == "candidate":
            require(a["reason"] == "unique" and a["box"])
        else:
            require(a["box"] is None or a["reason"] == "missing_predecessor")
            require(a["status"] == "unresolved" and a["reason"] in
                    ("shared_placement", "duplicate_caption", "ambiguous", "unlocated", "missing_predecessor"))
        expected.append(dict(kind="caption", source=a["id"], target=a["caption_ref"]))
        slot = (n-1, a["kind"], a["name"])
        if a["reason"] == "missing_predecessor":
            require(a["continued"] and (previous is None or len(previous.get(slot, [])) != 1))
        elif a["continued"]:
            if previous is not None:
                targets = previous.get(slot, [])
                require(len(targets) == 1)
                target = targets[0]
            else:
                require(len(shard["relations"]) > len(expected))
                target = shard["relations"][len(expected)].get("target")
                require(core.matches(core.ID, target) and target != a["id"])
            expected.append(dict(kind="continues", source=a["id"], target=target))
        if previous is not None and a["reason"] not in ("missing_predecessor", "duplicate_caption"):
            previous.setdefault((n, a["kind"], a["name"]), []).append(a["id"])
    require(not captions and shard["relations"] == expected)


def _split(doc: dict, head: dict, package: str) -> list[tuple[int, bytes]]:
    """Validate all shards before writing the first one."""
    pages = doc["pages"]
    require(all(type(doc[k]) is list for k in ("pages", "assets", "relations")))
    _numbers([p["page"] for p in pages], head)
    out, previous, seen = [], {}, set()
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
        _registry(head, shard, previous)
        raw = core.canonical(shard)
        require(len(raw) <= PAGE_LIMIT)
        out.append((n, raw))
    require(len(seen) == len(doc["assets"]) and edge_count == len(doc["relations"]))
    return out


def _prefix(scope: str, package: str) -> str:
    require(core.matches(core.SLUG, scope) and core.matches(core.ID, package))
    return f"asset-packages/v1/{scope}/{package}"


def export(store: Store, manifest: dict, original: Ref, *, previous: Invocation | None = None,
           profile: str = DEFAULT_PROFILE) -> Invocation:
    """Publish no authority. Checkpoint the returned pointer to make a retry write-free."""
    doc = dict(manifest)
    doc.pop("layout", None)
    core.shape(doc, HEADER + " pages assets relations")
    head = {k: doc[k] for k in HEADER.split()}
    scope = head["scope"]
    _header(head, scope, original, profile)
    package = core.identify(SCHEMA, original, doc)
    prefix = _prefix(scope, package)
    if previous is not None:
        require(load(store, previous, scope=scope, original=original, profile=profile) == doc
                and previous["package_id"] == package)
        return core.decode(core.canonical(previous))
    _verify_pdf(store, original)
    parts = _split(doc, head, package)
    shards = [dict(page=n, ref=_write(store, f"{prefix}/pages/{n:04}.json", raw)) for n, raw in parts]
    root = core.canonical(dict(schema=SCHEMA, package_id=package, original=original, header=head, shards=shards))
    require(len(root) <= ROOT_LIMIT)
    pointer = Invocation(schema=SCHEMA, scope=scope, profile=head["profile"], package_id=package,
                         root=_write(store, prefix + "/root.json", root))
    require(load(store, pointer, scope=scope, original=original, profile=profile) == doc)
    return pointer


def _open(store: Store, invocation: Invocation, scope: str, original: Ref, profile: str) -> dict:
    core.shape(invocation, "schema scope profile package_id root")
    require(invocation["schema"] == SCHEMA and invocation["scope"] == scope)
    require(core.matches(core.SLUG, invocation["profile"]) and invocation["profile"] == profile)
    package = invocation["package_id"]
    prefix = _prefix(scope, package)
    _ref(invocation["root"], prefix + "/root.json")
    require(len(core.canonical(invocation)) <= 2048)
    root = _json(store, invocation["root"], ROOT_LIMIT)
    core.shape(root, "schema package_id original header shards")
    require(root["schema"] == SCHEMA and root["package_id"] == package and root["original"] == original)
    head = root["header"]
    _header(head, scope, original, profile)
    _verify_pdf(store, original)
    require(type(root["shards"]) is list)
    _numbers([s["page"] for s in root["shards"]], head)
    for s in root["shards"]:
        core.shape(s, "page ref")
        _ref(s["ref"], f"{prefix}/pages/{s['page']:04}.json")
    return root


def _shard(store: Store, root: dict, entry: dict, previous: dict | None) -> dict:
    shard = _json(store, entry["ref"], PAGE_LIMIT)
    core.shape(shard, "schema package_id page assets relations")
    require(shard["schema"] == SCHEMA and shard["package_id"] == root["package_id"]
            and shard["page"]["page"] == entry["page"])
    _registry(root["header"], shard, previous)
    return shard


def load_page(store: Store, invocation: Invocation, *, scope: str, original: Ref, page: int,
              profile: str = DEFAULT_PROFILE) -> dict:
    """Read an individual shard from a trusted, previously validated root."""
    require(type(page) is int and 1 <= page <= 1024)
    root = _open(store, invocation, scope, original, profile)
    for entry in root["shards"]:
        if entry["page"] == page:
            return _shard(store, root, entry, None)
    raise ValueError("physical page outside inventory")


def load(store: Store, invocation: Invocation, *, scope: str, original: Ref,
         profile: str = DEFAULT_PROFILE) -> dict:
    """Rebuild a detached registry and verify all continuations before returning it."""
    root = _open(store, invocation, scope, original, profile)
    doc = dict(root["header"], pages=[], assets=[], relations=[])
    previous = {}
    for entry in root["shards"]:
        shard = _shard(store, root, entry, previous)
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
    return dict(pages=len(full["pages"]), assets=len(full["assets"]), relations=len(full["relations"]),
                pointer_bytes=len(core.canonical(pointer)), validated_retry=True, single_page=True)
