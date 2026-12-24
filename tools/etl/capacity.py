"""R01–R04, R61–R67. Private single-atlas capacity rehearsal, never a reader release."""
import argparse
from functools import partial
from hashlib import sha256
from io import BytesIO
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from typing import TypedDict

from neat import core
from neat.core import canonical, require
from tools.assets8a import contract, portable
from tools.assets8a.portable import Ref
from . import scale_fixture as fixture
from .pipeline import Objects, _object, processes

MIB = 1024**2
SCOPE = "atlas"
EDITION = "r1"
DOCUMENT = "speckle"
SOURCE = f"sources/{SCOPE}/{EDITION}/{DOCUMENT}.pdf"
PLAN, SEAL = "CAPACITY#plan", "CAPACITY#seal"
OCR = {1: ["SAMPLE ATLAS"]}


class Window(TypedDict):
    plan: Ref
    offset: int


class Link(TypedDict):
    seal: Ref
    page: int
    occurrence: str | None


def _save(store: Objects, key: str, data: dict, *, write: bool = True) -> Ref:
    raw = canonical(data)
    require(len(raw) <= portable.ROOT_LIMIT)
    return _object(store, "capacity/" + key + ".json", raw, write)


def _read(store: Objects, ref: Ref, key: str) -> dict:
    portable._ref(ref, "capacity/" + key + ".json")
    require(ref["version"] == ref["sha256"])
    return portable._json(store, ref, portable.ROOT_LIMIT)


def _limits(window: int, max_pages: int, max_mib: int) -> None:
    for value, ceiling in ((window, 16), (max_pages, 192), (max_mib, 16)):
        require(type(value) is int and 1 <= value <= ceiling)


def plan(store: Objects, window: int = 16, max_pages: int = 192, max_mib: int = 16) -> Ref:
    _limits(window, max_pages, max_mib)
    labels = fixture.labels()
    require(1 <= len(labels) <= max_pages)
    raw = fixture.pdf()
    require(0 < len(raw) <= max_mib * MIB)
    digest = sha256(raw).hexdigest()
    source = Ref(key=SOURCE, version=digest, sha256=digest)
    fresh = store.read(PLAN) is None
    require(not fresh or store.read(SEAL) is None)
    parts = [_object(store, f"capacity/parts/{i}", raw[i:i+MIB], fresh)
             for i in range(0, len(raw), MIB)]
    info = dict(schema="synthetic-atlas/v1", profile=contract.PROFILE, run="scale", expected=0,
                scope=SCOPE, edition=EDITION, document=DOCUMENT, source=source, size=len(raw),
                parts=parts, labels=labels, window=window, max_pages=max_pages, max_mib=max_mib)
    pin = _save(store, "plan", info, write=fresh)
    store.checkpoint(PLAN, pin)
    return pin


def _open(store: Objects, pin: Ref) -> dict:
    require(store.read(PLAN) == dict(generation=1, ref=pin))
    info = _read(store, pin, "plan")
    core.shape(info, "schema profile run expected scope edition document source size parts "
                     "labels window max_pages max_mib")
    require(info["schema"] == "synthetic-atlas/v1" and info["run"] == "scale"
            and type(info["expected"]) is int and info["expected"] == 0)
    _limits(info["window"], info["max_pages"], info["max_mib"])
    require(1 <= len(info["labels"]) <= info["max_pages"] and info["labels"] == fixture.labels())
    require(type(info["size"]) is int and 0 < info["size"] <= info["max_mib"] * MIB)
    portable._ref(info["source"], SOURCE)
    require(info["source"]["version"] == info["source"]["sha256"])
    require((info["scope"], info["edition"], info["document"], info["profile"]) ==
            (SCOPE, EDITION, DOCUMENT, contract.PROFILE))
    return info


class Original:
    """Adapt verified local parts to one logical version for random-access PDF engines."""

    def __init__(self, store: Objects, info: dict):
        self.store, self.ref = store, info["source"]
        size = info["size"]
        buf = BytesIO()
        for i, ref in zip(range(0, size, MIB), info["parts"], strict=True):
            portable._ref(ref, f"capacity/parts/{i}")
            chunk = store.get(ref)
            require(len(chunk) == min(MIB, size-i))
            buf.write(chunk)
        self.raw = buf.getvalue()
        require(len(self.raw) == size and sha256(self.raw).hexdigest() == self.ref["sha256"])

    def get(self, ref: Ref) -> bytes:
        return self.raw if ref == self.ref else self.store.get(ref)

    def put(self, key: str, raw: bytes) -> Ref:
        return self.store.put(key, raw)


def tasks(store: Objects, pin: Ref) -> list[Window]:
    info = _open(store, pin)
    return [Window(plan=pin, offset=i) for i in range(0, len(info["labels"]), info["window"])]


def _selection(info: dict, offset: int) -> portable.Plan:
    count, width = len(info["labels"]), info["window"]
    require(type(offset) is int and offset in range(0, count, width))
    return portable.Plan(page_count=count, pages=list(range(offset+1, min(count, offset+width)+1)))


def _pointer(store: Objects, job: Window, ref: Ref) -> portable.Invocation:
    offset = job["offset"]
    require(store.read(f"CAPACITY#{offset}") == dict(generation=1, ref=ref))
    result = _read(store, ref, f"windows/{offset}")
    core.shape(result, "job pointer")
    require(canonical(result["job"]) == canonical(job))
    return result["pointer"]


def worker(event: Window, context, *, store: Objects) -> Ref:
    core.shape(event, "plan offset")
    require(len(canonical(event)) <= 2048)
    info = _open(store, event["plan"])
    offset = event["offset"]
    selection = _selection(info, offset)
    original = Original(store, info)
    key = f"CAPACITY#{offset}"
    prior = store.read(key)
    if prior:
        pointer = _pointer(store, event, prior["ref"])
        portable.load(original, pointer, scope=SCOPE, original=original.ref, plan=selection)
        return prior["ref"]
    require(store.read(SEAL) is None)
    from tools.assets8a.inventory import inventory
    doc = inventory(original.raw, SCOPE, EDITION, DOCUMENT, original.ref["version"], selection["pages"])
    pointer = portable.export(original, doc, original.ref, plan=selection)
    ref = _save(store, f"windows/{offset}", dict(job=event, pointer=pointer))
    require(len(canonical(ref)) <= 2048)
    store.checkpoint(key, ref)
    return ref


def _check_page(page: dict, label: str | None, captions: dict[int, str]) -> int:
    n = page["page"]
    terms = fixture.terms(n)
    expected = (["Page " + label] if label else []) + terms
    if n in captions:
        expected.append(captions[n])
    require(page["label"] == label and page["method"] == ("ocr" if n in OCR else "native"))
    require([line["text"] for line in page["lines"]] == OCR.get(n, expected))
    return len(terms)


def assemble(store: Objects, pin: Ref, refs: list[Ref]) -> Ref:
    """Read back every immutable window. Only a complete result gets a private seal."""
    info = _open(store, pin)
    jobs = tasks(store, pin)
    require(type(refs) is list and len(refs) == len(jobs))
    original = Original(store, info)
    captions = fixture.captions()
    rows, previous = [], []
    pages = terms = ocr = 0
    for job, ref in zip(jobs, refs, strict=True):
        pointer = _pointer(store, job, ref)
        selection = _selection(info, job["offset"])
        doc = portable.load(original, pointer, scope=SCOPE, original=original.ref, plan=selection)
        for page in doc["pages"]:
            require(page["page"] == pages+1 and page["index"] == pages)
            terms += _check_page(page, info["labels"][pages], captions)
            ocr += page["method"] == "ocr"
            pages += 1
        for item in doc["assets"]:
            require(item["box"] and item["caption"] == captions.get(item["page"]))
            # The atlas has at most one caption per page. The shared predicate
            # checks adjacency, name, kind, geometry and predecessor status.
            prior = contract.predecessor(previous, item)
            require(item["continued"] == bool(prior))
            rows.append(dict(page=item["page"], id=item["id"], previous=prior["id"] if prior else None))
            # Only carry the resolved decision forward. Never alter the stored package.
            previous = [dict(item, reason="unique", status="candidate")]
    require(pages == len(info["labels"]) and [r["page"] for r in rows] == sorted(captions))
    require(len({r["id"] for r in rows}) == len(rows))
    fresh = store.read(SEAL) is None
    assets = _save(store, "assets", dict(plan=pin, rows=rows), write=fresh)
    counts = dict(pages=pages, printed=pages-info["labels"].count(None), terms=terms, ocr=ocr,
                  assets=len(rows), continuations=sum(bool(r["previous"]) for r in rows))
    seal = _save(store, "seal", dict(plan=pin, windows=refs, assets=assets, counts=counts), write=fresh)
    store.checkpoint(SEAL, seal)
    return seal


def source(store: Objects, link: Link, *, grants: set[str]) -> tuple[bytes, str]:
    """Private local readback of one exact original. Never a crop or extracted PDF."""
    require(type(grants) is set and SCOPE in grants)
    core.shape(link, "seal page occurrence")
    require(store.read(SEAL) == dict(generation=1, ref=link["seal"]))
    root = _read(store, link["seal"], "seal")
    pin, n = root["plan"], link["page"]
    info = _open(store, pin)
    require(type(n) is int and 1 <= n <= len(info["labels"]))
    index = _read(store, root["assets"], "assets")
    require(index["plan"] == pin)
    ids = [row["id"] for row in index["rows"] if row["page"] == n]
    require(ids == ([link["occurrence"]] if link["occurrence"] is not None else []))
    slot = (n-1) // info["window"]
    job = Window(plan=pin, offset=slot*info["window"])
    pointer = _pointer(store, job, root["windows"][slot])
    original = Original(store, info)
    shard = portable.load_page(original, pointer, scope=SCOPE, original=original.ref,
                               plan=_selection(info, job["offset"]), page=n)
    require(ids == [a["id"] for a in shard["assets"]])
    return original.raw, f"#page={n}"


def _peaks() -> tuple[int | None, int | None]:
    """Linux ru_maxrss reports KiB. Do not assume other platforms use those units."""
    if sys.platform == "linux":
        try:
            import resource
            return (resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
        except (ImportError, OSError):
            pass
    return None, None


def trial(workers: int, window: int, max_pages: int, max_mib: int) -> dict:
    with TemporaryDirectory() as directory:
        store = Objects(directory)
        start = perf_counter()
        pin = plan(store, window, max_pages, max_mib)
        jobs = tasks(store, pin)
        ready = perf_counter()
        with processes(workers) as pool:
            refs = list(pool.map(partial(worker, context=None, store=store), jobs))
        done = perf_counter()
        seal = assemble(store, pin, refs)
        sealed = perf_counter()
        info = _open(store, pin)
        root = _read(store, seal, "seal")
        rows = _read(store, root["assets"], "assets")["rows"]
        by_page = {r["page"]: r["id"] for r in rows}
        expected = fixture.pdf()
        for n in range(1, len(info["labels"])+1):
            link = Link(seal=seal, page=n, occurrence=by_page.get(n))
            require(source(store, link, grants={SCOPE}) == (expected, f"#page={n}"))
        end = perf_counter()
        parent, child = _peaks()
        return dict(root["counts"], workers=workers, window=window, windows=len(jobs),
                    source_bytes=info["size"], source_sha256=info["source"]["sha256"],
                    occurrences_sha256=sha256(canonical(rows)).hexdigest(),
                    parts=len(info["parts"]), max_event_bytes=max(len(canonical(job)) for job in jobs),
                    max_reply_bytes=max(len(canonical(ref)) for ref in refs),
                    seal_bytes=len(canonical(root)), seal_sha256=seal["sha256"], reads=len(info["labels"]),
                    cross_window=sum(bool(r["previous"]) and (r["page"]-1) % window == 0 for r in rows),
                    plan_s=round(ready-start, 3), work_s=round(done-ready, 3), join_s=round(sealed-done, 3),
                    pages_per_s=round(len(info["labels"])/(sealed-start), 3), readback_s=round(end-sealed, 3),
                    total_s=round(end-start, 3), parent_peak_kib=parent, child_peak_kib=child)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--workers", type=int, choices=(1, 2, 4), default=2)
    parser.add_argument("--window", type=int, default=16)
    parser.add_argument("--max-pages", type=int, default=192)
    parser.add_argument("--max-mib", type=int, default=16)
    args = parser.parse_args()
    try:
        print(canonical(trial(**vars(args))).decode())
    except ValueError:
        print('{"status":"blocked"}')
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
