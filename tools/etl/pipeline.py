"""R01–R04, R61–R67. Synthetic input gate, immutable tasks and ordered join."""
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import closing, nullcontext
from hashlib import sha256
from multiprocessing import get_context
from pathlib import Path
import sqlite3
from typing import TypedDict

from neat import core, nlp
from neat.core import canonical, require
from neat.store import LocalStore, _change, _check_size, _decode, _key
from tools.assets8a import catalog, contract, portable
from tools.assets8a.portable import Ref
from . import embeddings, registry


SCOPE = "bench"
SCHEMA = "parallel-ingest/v1"
OWNER = "de000000-0000-4000-8000-000000000001"  # Fictional local catalog team.


class Objects(LocalStore):
    """Content versions in the local simulator. Keep the existing verified get and CAS."""

    @classmethod
    def existing(cls, folder: Path):
        # Skip LocalStore's directory and table creation on inspection.
        store = cls.__new__(cls)
        store.path = folder / "neat.sqlite3"
        require(store.path.is_file() and not store.path.is_symlink())
        return store

    def put(self, key: str, raw: bytes, *, version: str | None = None) -> Ref:
        _key(key)
        _check_size(raw)
        digest = sha256(raw).hexdigest()
        ref = Ref(key=key, version=version or digest, sha256=digest)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT OR IGNORE INTO objects VALUES (?,?,?)", (key, ref["version"], raw))
        require(self.get(ref) == raw)
        return ref

    def checkpoint(self, key: str, ref: Ref) -> None:
        value = dict(generation=1, ref=ref)
        if not self.read(key):
            self.cas(key, 0, value)
        require(self.read(key) == value)

    def prepare_release(self, graph, index: dict, old: dict | None, head: dict) -> None:
        from .release import prepare
        prepare(self, graph, index, old, head)

    def snapshot(self, *keys: str) -> tuple[dict | None, ...]:
        """Observe related state at one SQLite statement boundary."""
        slots = ", ".join("?" for _ in keys)
        with closing(sqlite3.connect(self.path)) as db:
            rows = db.execute(f"SELECT pk, generation, payload FROM state WHERE pk IN ({slots})", keys)
            states = {key: _decode(str(generation), data) for key, generation, data in rows}
        return tuple(states.get(key) for key in keys)

    def complete(self, run: str, build: str, seal: Ref) -> None:
        """Commit both lookup keys or neither. Never fill in a damaged pair."""
        keys = ("SEAL#" + run, "REGISTRY#" + build)
        value = dict(generation=1, ref=seal)
        rows = [(key, 1, _change(key, 0, value)) for key in keys]
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute("SELECT pk, generation, payload FROM state WHERE pk IN (?, ?)", keys)
            prior = existing.fetchall()
            if prior:
                require(sorted(prior) == sorted(rows))  # Identical concurrent winner.
            else:
                db.executemany("INSERT INTO state VALUES (?, ?, ?)", rows)


class Task(TypedDict):
    plan: Ref
    document: str
    page: int
    stage: str
    parent: Ref | None


def _fixture(edition: str) -> dict:
    from neat import bench
    from tests.card8a_occurrences import sheets

    originals = bench.sample(edition)
    captions = ["Figure Q4: Square tile.", "Figure Q4 (continued): Square tile reverse."]
    parts = [dict(index=i, quote=t) for i, t in enumerate(captions)]
    originals["plates"] = (sheets(*captions), [None, None], [dict(key="Q4", kind="figure", parts=parts)])
    return originals


def _completion(store: Objects, run: str, build: str) -> dict | None:
    """Refuse inconsistent state before planning retries as well as at finalization."""
    state, record, head, prior = store.snapshot(
        "SEAL#" + run, "REGISTRY#" + build, "HEAD#" + SCOPE, "PRIOR#" + build)
    require(state == record)
    if state is None:
        require((head is None or head["build"] != build) and prior is None)
    return state


def _pin(store: Objects, run: str, edition: str, expected: int, e5: bool, *, write: bool) -> Ref:
    require(core.matches(core.SLUG, run) and edition in ("r1", "r2") and type(e5) is bool)
    require(type(expected) is int and 0 <= expected < 2**63-1)
    meta = dict(schema=SCHEMA, profile=contract.PROFILE, scope=SCOPE, edition=edition, run=run,
                expected=expected, e5=embeddings.profile() if e5 else None)
    docs, pages = {}, []
    for name, (raw, labels, assets) in sorted(_fixture(edition).items()):
        key = f"sources/{SCOPE}/{edition}/{name}.pdf"
        ref = _object(store, key, raw, write)
        docs[name] = dict(source=ref, labels=labels, assets=assets)
        pages.extend(dict(document=name, index=i, page=i+1, label=label) for i, label in enumerate(labels))
    require(len(pages) <= 16)
    doc = dict(schema=2, scope=SCOPE, edition=edition, documents=docs)
    raw = canonical(doc)
    # A run gets its own immutable manifest version, hence its own reader build.
    manifest = _object(store, f"manifests/{SCOPE}/{edition}.json", raw, write,
                       version=core.identify("etl-manifest", meta, doc))
    _completion(store, run, core._header(doc, manifest, SCOPE))
    return _object(store, f"etl/{run}/plan.json", canonical(dict(meta, pages=pages, manifest=manifest)), write)


def _object(store: Objects, key: str, raw: bytes, write: bool, version: str | None = None) -> Ref:
    if write:
        return store.put(key, raw, version=version)
    digest = sha256(raw).hexdigest()
    ref = Ref(key=key, sha256=digest, version=version or digest)
    require(store.get(ref) == raw)
    return ref


def plan(store: Objects, run: str, edition: str, expected: int, e5: bool = False) -> Ref:
    require(core.matches(core.SLUG, run))
    prior, seal = store.snapshot("PLAN#" + run, "SEAL#" + run)
    if prior is None:
        require(seal is None)
        if e5 is True:
            embeddings.runtime()  # Prepare before the fixture imports Docling.
    ref = _pin(store, run, edition, expected, e5, write=prior is None)
    if prior is None:
        store.checkpoint("PLAN#" + run, ref)
    else:
        require(prior == dict(generation=1, ref=ref))
    return ref


def _open(store: Objects, ref: Ref) -> dict:
    core.shape(ref, "key version sha256")
    require(core.matches(r"etl/[a-z][a-z0-9-]{0,47}/plan\.json", ref["key"])
            and ref["version"] == ref["sha256"])
    info = portable._json(store, ref, portable.ROOT_LIMIT)
    require(info["schema"] == SCHEMA and info["profile"] == contract.PROFILE and info["scope"] == SCOPE)
    require(store.read("PLAN#" + info["run"]) == dict(generation=1, ref=ref))
    return info


def planned(store: Objects, run: str, *, replay: bool = False) -> Ref:
    require(core.matches(core.SLUG, run))
    state = store.read("PLAN#" + run)
    require(state)
    ref = state["ref"]
    info = _open(store, ref)
    # Only replay encodes stored passages. A predecessor check validates
    # the sealed vectors and suggestions without loading the old runtime.
    if replay and info["e5"] is not None:
        embeddings.runtime()
    require(ref == _pin(store, run, info["edition"], info["expected"], info["e5"] is not None, write=False))
    return ref


def tasks(store: Objects, plan: Ref) -> list[Task]:
    return [Task(plan=plan, document=p["document"], page=p["page"], stage="page", parent=None)
            for p in _open(store, plan)["pages"]]


def _slot(task: Task) -> str:
    return "TASK#" + core.identify(SCHEMA, task)


def _key_for(task: Task) -> str:
    return f"etl/shards/{_slot(task)[5:]}.json"


def _read(store: Objects, task: Task) -> tuple[Ref, dict]:
    state = store.read(_slot(task))
    require(state and state["ref"])
    ref = state["ref"]
    portable._ref(ref, _key_for(task))
    require(ref["version"] == ref["sha256"])
    row = portable._json(store, ref, portable.PAGE_LIMIT)
    core.shape(row, "task result")
    require(canonical(row["task"]) == canonical(task))
    return ref, row["result"]


def _signals(lines: list[str], manifest: dict) -> dict:
    """Literal signals and tentative targets only. A score cannot grant a relationship."""
    names = sorted(a["key"] for d in manifest["documents"].values() for a in d["assets"])
    terms, links = [], []
    for i, text in enumerate(lines, 1):
        terms.append(dict(line=i, terms=sorted(nlp.words(text))))
        if not text.startswith(("Figure ", "Image ", "Table ")):
            for key in names:
                if core.prose_citation(text, key):
                    links.append(dict(line=i, target=key, status="candidate"))
    return dict(terms=terms, links=links)


def _lines(page: dict) -> list[str]:
    return [line["text"] for line in page["lines"]]


def worker(event: Task, context, *, store: Objects) -> Ref:
    """An internal pointer event, with trusted store injection outside JSON."""
    core.shape(event, "plan document page stage parent")
    require(len(canonical(event)) <= 2048 and type(event["page"]) is int)
    info = _open(store, event["plan"])
    page = Task(plan=event["plan"], document=event["document"], page=event["page"], stage="page", parent=None)
    require(any(p["document"] == page["document"] and p["page"] == page["page"]
                for p in info["pages"]))
    stage = event["stage"]
    require(stage in ("page", "signals") or (stage == "e5" and info["e5"] == embeddings.profile()))
    if stage == "page":
        require(event == page)
    else:
        parent, part = _read(store, page)
        require(event["parent"] == parent)
        lines = _lines(part["pages"][0])
    slot = _slot(event)
    state, seal = store.snapshot(slot, "SEAL#" + info["run"])
    if state and state["ref"]:
        return _read(store, event)[0]
    require(seal is None)
    generation = state["generation"] if state else 0
    try:
        doc = core._manifest(store, SCOPE, info["manifest"])
        name = event["document"]
        if stage == "page":
            # A spawned page worker can later receive a vector task.
            if info["e5"] is not None:
                embeddings.runtime()
            from tools.assets8a.inventory import inventory
            source = doc["documents"][name]["source"]
            result = inventory(store.get(source), SCOPE, info["edition"], name, source["version"], [event["page"]])
            result.pop("layout")
        else:
            result = _signals(lines, doc) if stage == "signals" else embeddings.encode(lines)
        raw = canonical(dict(task=event, result=result))
        require(len(raw) <= portable.PAGE_LIMIT)
        ref = store.put(_key_for(event), raw)
    except Exception:
        if generation == 0:
            store.cas(slot, 0, dict(generation=1, ref=None))
        if store.read(slot)["ref"]:
            return _read(store, event)[0]
        raise ValueError("quarantined task") from None
    if not store.cas(slot, generation, dict(generation=generation+1, ref=ref)):
        # A concurrent first-attempt failure may have won the empty slot.
        if store.read(slot) == dict(generation=1, ref=None):
            store.cas(slot, 1, dict(generation=2, ref=ref))
    require(_read(store, event)[0] == ref)
    return ref


def _children(task: Task, parent: Ref, e5: bool) -> list[Task]:
    return [dict(task, stage=s, parent=parent) for s in (("signals", "e5") if e5 else ("signals",))]


def processes(workers: int) -> ProcessPoolExecutor:
    require(type(workers) is int and workers in (1, 2, 4))
    return ProcessPoolExecutor(max_workers=workers, mp_context=get_context("spawn"))


def work(store: Objects, run: str, workers: int, *, reuse: ProcessPoolExecutor | None = None) -> list[Ref]:
    require(type(workers) is int and workers in (1, 2, 4))
    pin = planned(store, run)
    enabled = _open(store, pin)["e5"] is not None
    pages = tasks(store, pin)
    results = {}
    with nullcontext(reuse) if reuse else processes(workers) as pool:
        jobs = {pool.submit(worker, t, None, store=store): i for i, t in enumerate(pages)}
        tail = []
        for job in as_completed(jobs):
            i = jobs[job]
            parent = job.result()
            results[i, 0] = parent
            for j, t in enumerate(_children(pages[i], parent, enabled), 1):
                tail.append((i, j, pool.submit(worker, t, None, store=store)))
        for i, j, job in tail:
            results[i, j] = job.result()
    return [results[key] for key in sorted(results)]


def incomplete(store: Objects, run: str) -> dict:
    pin = planned(store, run)
    enabled = _open(store, pin)["e5"] is not None
    missing = quarantined = 0
    for page in tasks(store, pin):
        queue = [page]
        for task in queue:
            state = store.read(_slot(task))
            try:
                ref, _ = _read(store, task)
            except (ValueError, KeyError, TypeError):
                quarantined += int(bool(state))
                missing += int(not state)
                if task is page:
                    missing += 1 + int(enabled)
            else:
                if task is page:
                    queue.extend(_children(task, ref, enabled))
    return dict(missing=missing, quarantined=quarantined)


def _entries(index: dict, physical: dict, vectors: dict) -> dict:
    """Crosswalk every trusted evidence part to zero or one physical occurrence."""
    entries, passages = {}, {}
    for asset in index["assets"]:
        for part in asset["parts"]:
            name, n, eid = part["document"], part["page"], part["id"]
            candidates = [a for a in physical[name]
                          if a["page"] == n and a["kind"] == asset["kind"] and a["name"] == asset["key"]
                          and a["caption"] == part["quote"]]
            require(eid not in entries and len(candidates) <= 1)
            obj = candidates[0] if candidates else None
            entries[eid] = dict(asset=asset["id"], kind=asset["kind"], document=name,
                                page=n, label=part["label"], line=part["line"],
                                occurrence=obj["id"] if obj else None,
                                box_candidate=bool(obj and obj["status"] == "candidate"))
            if vectors:
                passages[eid] = vectors[name, n][part["line"]-1]["vector"]
    if passages:
        embeddings.suggest(entries, passages)
    return entries


def _collect(store: Objects, pin: Ref, doc: dict, e5: bool, replay: bool) -> tuple[dict, list[Ref], dict, dict]:
    refs, parts, passages = [], {}, {}
    links = vectors = 0
    for task in tasks(store, pin):
        ref, part = _read(store, task)
        refs.append(ref)
        parts.setdefault(task["document"], []).append(part)
        lines = _lines(part["pages"][0])
        for child in _children(task, ref, e5):
            child_ref, data = _read(store, child)
            refs.append(child_ref)
            if child["stage"] == "signals":
                require(canonical(data) == canonical(_signals(lines, doc)))
                links += len(data["links"])
            else:
                embeddings.validate(lines, data)
                if replay:
                    require(canonical(data) == canonical(embeddings.encode(lines)))
                vectors += len(data["rows"])
                passages[task["document"], task["page"]] = data["rows"]
    return parts, refs, dict(shards=len(refs), links=links, vectors=vectors, quarantined=0), passages


def _build(store: Objects, run: str, submitted: list[Ref] | None, *, replay: bool = False) -> tuple[Ref, dict]:
    """On review reopen every version without writing objects, state or graph."""
    pin = planned(store, run, replay=replay)
    info = _open(store, pin)
    doc = core._manifest(store, SCOPE, info["manifest"])
    build = core._header(doc, info["manifest"], SCOPE)
    completion = _completion(store, run, build)
    write = submitted is not None and completion is None
    parts, refs, counts, passages = _collect(store, pin, doc, info["e5"] is not None, replay)
    require(submitted is None or canonical(refs) == canonical(submitted))
    previous = {} if write else portable._json(store, sealed(store, run), portable.ROOT_LIMIT)["registry"]
    packages, pages, physical = {}, {}, {}
    boxes = ocr = 0
    for name, item in sorted(doc["documents"].items()):
        source = item["source"]
        joined = registry.join(parts[name])
        require(joined["document"] == name and joined["edition"] == doc["edition"]
                and joined["scope"] == SCOPE and joined["sha256"] == source["sha256"]
                and joined["version"] == source["version"])
        require([p["label"] for p in joined["pages"]] == item["labels"])
        if replay:
            from tools.assets8a.inventory import inventory
            direct = inventory(store.get(source), SCOPE, doc["edition"], name, source["version"])
            direct.pop("layout")
            require(canonical(direct) == canonical(joined))
        pointer = portable.export(store, joined, source) if write else previous[name]["pointer"]
        checked = portable.load(store, pointer, scope=SCOPE, original=source, plan=joined["plan"])
        require(canonical(checked) == canonical(joined))
        entry = catalog.project(checked, OWNER, lambda scope: scope == SCOPE)
        require(entry)
        packages[name] = dict(source=source, pointer=pointer, catalog=entry)
        pages[name] = registry.reader_pages(checked)
        physical[name] = checked["assets"]
        ocr += sum(p["method"] == "ocr" for p in checked["pages"])
        boxes += sum(a["status"] == "candidate" for a in checked["assets"])
    index = core.project(doc, pages, info["manifest"], SCOPE)
    require(build == index["build"])
    assets = index["assets"]
    counts.update(documents=len(pages), pages=len(info["pages"]), ocr=ocr, boxes=boxes,
                  assets=len(assets), evidence=sum(len(a["parts"]) for a in assets))
    entries = _entries(index, physical, passages)
    counts.update(entries=len(entries), neighbors=sum("candidate" in e for e in entries.values()))
    entry_ref = _object(store, f"etl/{run}/entries.json", canonical(entries), write)
    artifact = _object(store, f"artifacts/{SCOPE}/{build}.json", canonical(index), write)
    if write:
        store.cas(f"BUILD#{SCOPE}#{build}", 0, dict(generation=1, artifact=artifact))
    require(store.read(f"BUILD#{SCOPE}#{build}") == dict(generation=1, artifact=artifact))
    loaded, _ = core.load(store, SCOPE, build)
    require(canonical(loaded) == canonical(index))
    root = dict(schema=SCHEMA, plan=pin, build=build, artifact=artifact, shards=refs,
                registry=packages, counts=counts, entries=entry_ref)
    raw = canonical(root)
    require(len(raw) <= portable.ROOT_LIMIT)
    seal = _object(store, f"etl/{run}/release.json", raw, write)
    if write:
        store.complete(run, build, seal)
    require(_completion(store, run, build) == dict(generation=1, ref=seal))
    return seal, root


def sealed(store: Objects, run: str) -> Ref:
    state = store.read("SEAL#" + run)
    core.shape(state, "generation ref")
    require(type(state["generation"]) is int and state["generation"] == 1)
    ref = state["ref"]
    portable._ref(ref, f"etl/{run}/release.json")
    require(ref["version"] == ref["sha256"])
    return ref


def assemble(store: Objects, run: str, submitted: list[Ref]) -> Ref:
    require(type(submitted) is list)
    return _build(store, run, submitted)[0]
