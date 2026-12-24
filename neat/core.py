"""Immutable stage handoff and generation-fenced publication."""
from hashlib import sha256
import json
import re
from sys import float_info
from typing import TypedDict

from .store import validate_ref

PROFILE = "neat-1.docling-4.7.1.eng-240-psm6"
BUNDLE_PROFILE = "neat-2.docling-4.7.1.eng-240-psm6"
SLUG = r"[a-z][a-z0-9-]{0,47}"
ID = r"[a-f0-9]{64}"


def require(value):
    if not value:
        raise ValueError("unsupported input or inconsistent evidence")


def shape(obj, names):
    require(isinstance(obj, dict) and set(obj) == set(names.split()))


def matches(pattern, value):
    return isinstance(value, str) and re.fullmatch(pattern, value, re.ASCII)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True,
                      separators=(",", ":")).encode()


def identify(domain, *parts):
    return sha256(canonical([domain, *parts])).hexdigest()


def decode(raw):
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs))
        return obj

    obj = json.loads(raw.decode("utf8"), object_pairs_hook=unique)
    canonical(obj)
    return obj


def _manifest(store, scope, ref):
    validate_ref(ref)
    require(matches(SLUG, scope) and ref["key"].startswith(f"manifests/{scope}/"))
    doc = decode(store.get(ref))
    _header(doc, ref, scope)
    return doc


def _pdf(document, key):
    validate_ref(document["source"])
    require(document["source"]["key"] == key)
    require(isinstance(document["assets"], list) and 1 <= len(document["assets"]) <= 128)
    require(isinstance(document["labels"], list) and 1 <= len(document["labels"]) <= 16)


def _header(doc, ref, scope):
    require(isinstance(doc, dict) and type(doc.get("schema")) is int and doc["schema"] in (1, 2))
    single = doc["schema"] == 1
    shape(doc, "schema scope edition " + ("source labels assets" if single else "documents"))
    edition = doc["edition"]
    require(matches(SLUG, scope) and doc["scope"] == scope)
    require(matches(SLUG, edition) and ref["key"] == f"manifests/{scope}/{edition}.json")
    if single:
        _pdf(doc, f"sources/{scope}/{edition}.pdf")
        return identify("build", PROFILE, scope, edition, ref, doc["source"])

    documents = doc["documents"]
    require(isinstance(documents, dict) and 2 <= len(documents) <= 4)
    for name, item in documents.items():
        require(matches(SLUG, name))
        shape(item, "source labels assets")
        _pdf(item, f"sources/{scope}/{edition}/{name}.pdf")
    require(sum(len(d["assets"]) for d in documents.values()) <= 128)
    sources = {name: item["source"] for name, item in documents.items()}
    return identify("build", BUNDLE_PROFILE, scope, edition, ref, sources)


def _originals(store, doc):
    if doc["schema"] == 1:
        return store.get(doc["source"])
    return {name: store.get(item["source"]) for name, item in doc["documents"].items()}


class Footer(TypedDict):
    """Inventory evidence for an isolated printed folio in a schema 2 bundle."""
    line: int
    box: list[float]
    visible: list[float]
    rotation: int


def outer_footer(box: list[float], visible: list[float]) -> bool:
    """Match the unrotated outer margin used by the inventory's folio check."""
    x, y, right, top = box
    l, b, r, t = visible
    return (0 < r-l < 2401 and 0 < t-b < 2401
            and l <= x < right <= r and b <= y < top <= b + .10*(t-b)
            and (right < l + .2*(r-l) or x > r - .2*(r-l)))


def _check_footer(footer: Footer, lines: list[str], label: str) -> None:
    shape(footer, "line box visible rotation")
    require(type(footer["rotation"]) is int and footer["rotation"] == 0)
    require(matches(r"[0-9]{1,5}", label) and lines.count(label) == 1)
    require(type(footer["line"]) is int and footer["line"] == lines.index(label) + 1)
    for rect in (footer["box"], footer["visible"]):
        require(type(rect) is list and len(rect) == 4
                and all(type(v) in (int, float) and abs(v) <= float_info.max for v in rect))
    require(outer_footer(footer["box"], footer["visible"]))


def _check_pages(pages, labels, *, footers=False):
    require(isinstance(pages, list) and len(pages) == len(labels))
    for page, label in zip(pages, labels):
        has_footer = footers and isinstance(page, dict) and "footer" in page
        shape(page, "method lines footer" if has_footer else "method lines")
        lines = page["lines"]
        require(page["method"] in ("native", "ocr") and isinstance(lines, list) and lines)
        require(all(isinstance(s, str) and s.strip() and s.isprintable() for s in lines))
        require(sum(map(len, lines)) <= 64000)
        require(label is None or (matches(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", label)
                                  and len(label) <= 32 and labels.count(label) == 1))
        markers = [s for s in lines if re.match(r"(?i)page\b", s)]
        if has_footer:
            require(page["method"] == "native" and not markers and len(lines) > 1)
            _check_footer(page["footer"], lines, label)
        else:
            require(markers == ([] if label is None else ["Page " + label]))
            require(len(lines) > len(markers))


def _support(part, pages, labels, aid, document=None):
    shape(part, "index quote")
    i, quote = part["index"], part["quote"]
    require(type(i) is int and 0 <= i < len(pages))
    lines = pages[i]["lines"]
    require(isinstance(quote, str) and len(quote) <= 1024 and lines.count(quote) == 1)
    require(not re.match(r"(?i)page\b", quote))
    line = lines.index(quote)
    require("footer" not in pages[i] or pages[i]["footer"]["line"] != line + 1)
    start = sum(len(s) + 1 for s in lines[:line])
    loc = dict(index=i, page=i + 1, label=labels[i], method=pages[i]["method"],
               line=line + 1, start=start, end=start + len(quote), quote=quote,
               text_sha256=sha256("\n".join(lines).encode()).hexdigest())
    if document is not None:
        loc["document"] = document
    return dict(id=identify("evidence", aid, loc), **loc)


def prose_citation(quote, target, kind=None):
    """Match the complete printed target, including any variant suffix."""
    if (not isinstance(quote, str) or not isinstance(target, str) or not 1 <= len(target) <= 80
            or kind not in (None, "figure", "image", "table")):
        return False
    cues = re.findall(r"(?<![\w-])(figure|image|table|see)\s+" + re.escape(target)
                      + r"(?=$|[\s,;:!?]|\.(?:\s|$))", quote, re.I)
    return bool(cues) and (kind is None or all(c.lower() in ("see", kind) for c in cues))


def _asset(item, build, pages, labels, document=None):
    require(isinstance(item, dict))
    shape(item, "kind key parts" + (" see" if "see" in item else ""))
    key, kind = item["key"], item["kind"]
    require(matches(r"[a-zA-Z0-9]+(?:[ -][a-zA-Z0-9]+)*(?:\([A-Z0-9]+\))?", key)
            and len(key) <= 80)
    require(kind in ("definition", "text", "figure", "image", "table"))
    require(isinstance(item["parts"], list) and 1 <= len(item["parts"]) <= 16)
    if document is None:
        aid = identify("asset", build, key, kind)
    else:
        aid = identify("asset", build, document, key, kind)
        item = dict(item, document=document)
    parts = [_support(p, pages, labels, aid, document) for p in item["parts"]]
    positions = [(p["page"], p["line"]) for p in parts]
    require(positions == sorted(set(positions)))
    first = parts[0]["quote"]
    if kind == "definition":
        prefix = key + ": "
        require(len(parts) == 1 and first.startswith(prefix) and first[len(prefix):].strip())
        if "see" in item:
            require(isinstance(item["see"], str) and first == prefix + "See " + item["see"] + ".")
        else:
            require(not re.match(r"(?i)\s*see\b", first[len(prefix):]))
    else:
        if kind == "text":
            require(len(parts) == 1 and re.search(r"\b" + re.escape(key) + r"\b", first, re.I))
            require(not re.match(r"(?:Figure|Image|Table) ", first))
            if "see" in item:
                require(prose_citation(first, item["see"]))
        else:
            require("see" not in item)
            # Inspect the complete named caption inventory independently of the
            # supplied part count, including continuations omitted by mistake.
            header = re.compile(re.escape(kind.title() + " " + key) + r"(?=:|\s|$)", re.I)
            located = [(i + 1, j + 1) for i, page in enumerate(pages)
                       for j, line in enumerate(page["lines"]) if header.match(line)]
            declared = [(p["page"], p["line"]) for p in parts if header.match(p["quote"])]
            require(located == declared)
            for n, part in enumerate(parts):
                if n and part["page"] == parts[n-1]["page"]:
                    require(kind == "table")
                    # A counted item can start with a caption noun. Keep this
                    # exception narrow so headers and continuations stay distinct.
                    row = part["quote"]
                    if re.match(r"(?i)(?:Table|Figure|Image) ", row):
                        require(re.fullmatch(r"(?:Table|Figure|Image) [a-z]+(?:[ -][a-z]+)* \d+\.?", row))
                    # Table rows must follow the previous line without gaps.
                    require(part["line"] == parts[n-1]["line"] + 1)
                    continue
                prefix = kind.title() + " " + key + (" (continued)" if n else "") + ": "
                require(part["quote"].startswith(prefix) and part["quote"][len(prefix):].strip())
    return dict(item, id=aid, parts=parts)


def project(doc, pages, ref, scope):
    build = _header(doc, ref, scope)
    index = dict(build=build, scope=scope, edition=doc["edition"], manifest=ref, pages=pages)
    if doc["schema"] == 1:
        index.update(profile=PROFILE, source=doc["source"])
        _check_pages(pages, doc["labels"])
        assets = [_asset(a, build, pages, doc["labels"]) for a in doc["assets"]]
    else:
        documents = doc["documents"]
        require(isinstance(pages, dict) and pages.keys() == documents.keys())
        index.update(profile=BUNDLE_PROFILE, sources={k: d["source"] for k, d in documents.items()})
        assets = []
        for name in sorted(documents):
            item = documents[name]
            _check_pages(pages[name], item["labels"], footers=True)
            assets.extend(_asset(a, build, pages[name], item["labels"], name) for a in item["assets"])

    # Validate links only after assembling the entire pinned edition.
    require(len({a["key"].lower() for a in assets}) == len(assets))
    table = {a["key"]: a for a in assets}
    for node in assets:
        seen = set()
        while "see" in node:
            seen.add(node["key"])
            target = node["see"]
            require(target in table and target not in seen and len(seen) <= 2)
            if node["kind"] == "text":
                require(prose_citation(node["parts"][0]["quote"], target, table[target]["kind"]))
            node = table[target]
    return dict(index, assets=assets)


def load(store, scope, build):
    require(matches(SLUG, scope) and matches(ID, build))
    state = store.read(f"BUILD#{scope}#{build}")
    shape(state, "generation artifact")
    ref = state["artifact"]
    validate_ref(ref)
    require(state["generation"] == 1 and ref["key"] == f"artifacts/{scope}/{build}.json")
    raw = store.get(ref)
    index = decode(raw)
    require(isinstance(index, dict))
    shape(index, "profile build scope edition manifest pages assets " +
          ("sources" if "sources" in index else "source"))
    doc = _manifest(store, scope, index["manifest"])
    verified = project(doc, index["pages"], index["manifest"], scope)
    require(verified["build"] == build and canonical(verified) == raw)
    return verified, _originals(store, doc)


def ingest(store, scope, event):
    shape(event, "manifest")
    ref = event["manifest"]
    doc = _manifest(store, scope, ref)
    build = _header(doc, ref, scope)
    pk = f"BUILD#{scope}#{build}"
    if store.read(pk) is None:
        from .extract import extract
        raw = _originals(store, doc)
        pages = extract(raw) if doc["schema"] == 1 else {k: extract(v) for k, v in raw.items()}
        index = project(doc, pages, ref, scope)
        artifact = store.put(f"artifacts/{scope}/{build}.json", canonical(index))
        # A concurrent winner owns the only completion. Always reopen its version.
        store.cas(pk, 0, dict(generation=1, artifact=artifact))
    checked, _ = load(store, scope, build)
    return dict(build=build, edition=checked["edition"])


def grants(access):
    shape(access, "read source")
    for subjects in access.values():
        require(isinstance(subjects, list) and len(subjects) <= 128)
        require(all(matches(r"[A-Za-z0-9-]{1,96}", sub) for sub in subjects))
        require(len(set(subjects)) == len(subjects))
    require(set(access["source"]) <= set(access["read"]))
    return {key: sorted(subs) for key, subs in access.items()}


def publish(store, scope, graph, event):
    shape(event, "build expected" + (" access" if "access" in event else ""))
    pk = "HEAD#" + scope
    old = store.read(pk)
    expected = event["expected"]
    require(type(expected) is int and 0 <= expected < 2**63 - 1
            and expected == (old["generation"] if old else 0))
    if "access" in event:
        require(not old or old["build"] == event["build"])
        access = grants(event["access"])
    else:
        require(old)
        access = grants(old["access"])
    index, _ = load(store, scope, event["build"])
    head = dict(scope=scope, build=index["build"], edition=index["edition"],
                generation=expected + 1, access=access)
    head["ticket"] = identify("ticket", head)
    # A local release store can gate every ticket, including grant-only updates.
    if hasattr(type(store), "prepare_release"):
        store.prepare_release(graph, index, old, head)
    else:
        graph.prepare(index, head["ticket"], access["read"])
    require(store.cas(pk, expected, head))
    return {key: head[key] for key in ("build", "generation", "edition")}
