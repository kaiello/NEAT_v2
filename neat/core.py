"""Immutable stage handoff and generation-fenced publication."""
from hashlib import sha256
import json
import re

from .store import validate_ref

PROFILE = "neat-1.docling-4.7.1.eng-240-psm6"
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


def _header(doc, ref, scope):
    shape(doc, "schema scope edition source labels assets")
    require(type(doc["schema"]) is int and doc["schema"] == 1 and doc["scope"] == scope)
    edition = doc["edition"]
    require(matches(SLUG, edition) and ref["key"] == f"manifests/{scope}/{edition}.json")
    validate_ref(doc["source"])
    require(doc["source"]["key"] == f"sources/{scope}/{edition}.pdf")
    require(isinstance(doc["assets"], list) and 1 <= len(doc["assets"]) <= 128)
    require(isinstance(doc["labels"], list) and 1 <= len(doc["labels"]) <= 16)
    return identify("build", PROFILE, scope, edition, ref, doc["source"])


def _check_pages(pages, labels):
    require(isinstance(pages, list) and len(pages) == len(labels))
    for page, label in zip(pages, labels):
        shape(page, "method lines")
        lines = page["lines"]
        require(page["method"] in ("native", "ocr") and isinstance(lines, list) and lines)
        require(all(isinstance(s, str) and s.strip() and s.isprintable() for s in lines))
        require(sum(map(len, lines)) <= 64000)
        require(label is None or (matches(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", label)
                                  and len(label) <= 32 and labels.count(label) == 1))
        markers = [s for s in lines if re.match(r"(?i)page\b", s)]
        require(markers == ([] if label is None else ["Page " + label]))
        require(len(lines) > len(markers))


def _support(part, pages, labels, aid):
    shape(part, "index quote")
    i, quote = part["index"], part["quote"]
    require(type(i) is int and 0 <= i < len(pages))
    lines = pages[i]["lines"]
    require(isinstance(quote, str) and len(quote) <= 1024 and lines.count(quote) == 1)
    require(not re.match(r"(?i)page\b", quote))
    line = lines.index(quote)
    start = sum(len(s) + 1 for s in lines[:line])
    loc = dict(index=i, page=i + 1, label=labels[i], method=pages[i]["method"],
               line=line + 1, start=start, end=start + len(quote), quote=quote,
               text_sha256=sha256("\n".join(lines).encode()).hexdigest())
    return dict(id=identify("evidence", aid, loc), **loc)


def _asset(item, build, pages, labels):
    require(isinstance(item, dict))
    shape(item, "kind key parts" + (" see" if "see" in item else ""))
    key, kind = item["key"], item["kind"]
    require(matches(r"[a-zA-Z0-9]+(?:[ -][a-zA-Z0-9]+)*(?:\([A-Z0-9]+\))?", key)
            and len(key) <= 80)
    require(kind in ("definition", "text", "figure", "image", "table"))
    require(isinstance(item["parts"], list) and 1 <= len(item["parts"]) <= 16)
    aid = identify("asset", build, key, kind)
    parts = [_support(p, pages, labels, aid) for p in item["parts"]]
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
        require("see" not in item)
        if kind == "text":
            require(len(parts) == 1 and re.search(r"\b" + re.escape(key) + r"\b", first, re.I))
            require(not re.match(r"(?:Figure|Image|Table) ", first))
        if kind in ("figure", "image", "table"):
            # Inspect the complete named caption inventory independently of the
            # supplied part count, including continuations omitted by mistake.
            header = re.compile(re.escape(kind.title() + " " + key) + r"(?=:|\s|$)", re.I)
            located = [(i + 1, j + 1) for i, page in enumerate(pages)
                       for j, line in enumerate(page["lines"]) if header.match(line)]
            declared = [(p["page"], p["line"]) for p in parts if header.match(p["quote"])]
            require(located == declared)
            for n, part in enumerate(parts):
                if n and part["page"] == parts[n-1]["page"]:
                    require(kind == "table" and not re.match(r"(?:Table|Figure|Image) ", part["quote"]))
                    # Table rows must follow the previous line without gaps.
                    require(part["line"] == parts[n-1]["line"] + 1)
                    continue
                prefix = kind.title() + " " + key + (" (continued)" if n else "") + ": "
                require(part["quote"].startswith(prefix) and part["quote"][len(prefix):].strip())
    return dict(item, id=aid, parts=parts)


def project(doc, pages, ref, scope):
    build = _header(doc, ref, scope)
    _check_pages(pages, doc["labels"])
    assets = [_asset(a, build, pages, doc["labels"]) for a in doc["assets"]]
    require(len({a["key"].lower() for a in assets}) == len(assets))
    table = {a["key"]: a for a in assets}
    for node in assets:
        seen = set()
        while "see" in node:
            seen.add(node["key"])
            target = node["see"]
            require(target in table and target not in seen and len(seen) <= 2)
            node = table[target]
    return dict(profile=PROFILE, build=build, scope=scope, edition=doc["edition"],
                source=doc["source"], manifest=ref, pages=pages, assets=assets)


def load(store, scope, build):
    require(matches(SLUG, scope) and matches(ID, build))
    state = store.read(f"BUILD#{scope}#{build}")
    shape(state, "generation artifact")
    ref = state["artifact"]
    validate_ref(ref)
    require(state["generation"] == 1 and ref["key"] == f"artifacts/{scope}/{build}.json")
    raw = store.get(ref)
    index = decode(raw)
    shape(index, "profile build scope edition source manifest pages assets")
    doc = _manifest(store, scope, index["manifest"])
    verified = project(doc, index["pages"], index["manifest"], scope)
    require(verified["build"] == build and canonical(verified) == raw)
    return verified, store.get(doc["source"])


def ingest(store, scope, event):
    shape(event, "manifest")
    ref = event["manifest"]
    doc = _manifest(store, scope, ref)
    build = _header(doc, ref, scope)
    pk = f"BUILD#{scope}#{build}"
    if store.read(pk) is None:
        from .extract import extract
        pages = extract(store.get(doc["source"]))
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
    graph.prepare(index, head["ticket"], access["read"])
    require(store.cas(pk, expected, head))
    return {key: head[key] for key in ("build", "generation", "edition")}
