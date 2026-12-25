"""R03/R11/R51. Normalized, locally verified segments. No extraction or reader authority."""
from graphlib import TopologicalSorter
from hashlib import sha256
import re
from typing import Callable, Literal, TypedDict
from unicodedata import normalize

from neat import core
from neat.core import require
from neat.store import MAX_BYTES, validate_ref
from tools.assets8a.portable import Ref


class Part(TypedDict):
    page: int
    label: str | None
    line: int
    method: Literal["native", "ocr"]
    quote: str
    occurrence: str | None
    role: Literal["passage", "caption", "continuation", "row"]
    region: list[float] | None


class Asset(TypedDict):
    key: str
    kind: Literal["definition", "text", "figure", "image", "table"]
    parts: list[Part]


class Document(TypedDict):
    source: Ref
    pages: int
    assets: list[Asset]


class Link(TypedDict):
    source: str
    target: str
    relation: Literal["redirect", "see_also", "reference"]
    part: int
    start: int


class Bundle(TypedDict):
    schema: Literal["qualified/v2"]
    scope: str
    edition: str
    documents: dict[str, Document]
    links: list[Link]


def _text(value: str, limit: int) -> bool:
    return (type(value) is str and 0 < len(value) <= limit and value.isprintable()
            and value == value.strip())


def _role(kind: str, part: Part, previous: Part | None) -> None:
    role, box = part["role"], part["region"]
    if kind in ("text", "definition"):
        require(role == "passage" and box is None)
    elif role == "row":
        require(kind == "table" and box is None and previous is not None
                and part["page"] == previous["page"] and part["line"] == previous["line"] + 1
                and part["occurrence"] == previous["occurrence"])
    else:
        require(role == ("continuation" if previous else "caption"))
        require(previous is None or part["page"] > previous["page"])
        if box is not None:
            require(type(box) is list and len(box) == 4
                    and all(type(v) in (int, float) and 0 <= v <= 1 for v in box)
                    and box[0] < box[2] and box[1] < box[3])


def _assets(doc: dict, build: str, document: str, typed: bool, seen: set[str],
            part_limit=4096, bindings=None) -> tuple[dict, dict]:
    locations = set()
    assets, occurrences, labels = {}, {}, {}
    for ordinal, item in enumerate(doc["assets"]):
        core.shape(item, "key kind parts")
        key, kind, parts = item["key"], item["kind"], item["parts"]
        require(_text(key, 240) and any(c.isalnum() for c in key))
        require(kind in ("definition", "text", "figure", "image", "table"))
        require(key not in assets and type(parts) is list and 1 <= len(parts) <= part_limit - len(occurrences))
        aid = core.identify("asset", build, document, key, kind)
        asset = dict(key=key, kind=kind, id=aid, document=document, parts=[])
        previous = (0, 0)
        for i, p in enumerate(parts):
            core.shape(p, "page label line method quote occurrence" + (" role region" if typed else ""))
            n, line, label, occ = p["page"], p["line"], p["label"], p["occurrence"]
            require(type(n) is int and 1 <= n <= doc["pages"] and type(line) is int and 1 <= line < 2**31)
            offset = bindings[ordinal]["lines"][0]["start"] if bindings is not None else 0
            require(previous < (n, line) and (n, line, offset) not in locations)
            previous = (n, line)
            locations.add((n, line, offset))
            require((label is None or _text(label, 128)) and labels.setdefault(n, label) == label)
            require(p["method"] in ("ocr", "native") and _text(p["quote"], 2048))
            if typed:
                _role(kind, p, parts[i-1] if i else None)
            if kind in ("figure", "image", "table"):
                if p.get("role") != "row":
                    require(core.matches(core.ID, occ) and occ not in seen)
                    seen.add(occ)
            else:
                require(occ is None)
            eid = core.identify("qualified-segment", aid, p)
            occurrences[eid] = occ
            asset["parts"].append(dict(id=eid, document=document, index=n-1, page=n,
                                       label=label, line=line, method=p["method"], quote=p["quote"],
                                       quote_sha256=sha256(p["quote"].encode()).hexdigest()))
            if typed:
                asset["parts"][-1].update(role=p["role"], region=p["region"])
        assets[key] = asset
    return assets, occurrences


def _edges(assets: dict, links: list[dict], *, bundle: bool = False) -> list[dict]:
    edges, spans, redirects = [], [], {}
    for link in links:
        core.shape(link, "source target relation part start")
        source, target, role = link["source"], link["target"], link["relation"]
        require(type(source) is str and type(target) is str and source in assets and target in assets)
        require(source != target)
        parts, i, start = assets[source]["parts"], link["part"], link["start"]
        require(type(i) is int and 0 <= i < len(parts) and type(start) is int and start >= 0)
        q, eid = parts[i]["quote"], parts[i]["id"]
        end = start + len(target)
        printed = q[start:end]
        variant = (bundle and role == "reference" and printed.isascii() and target.isascii()
                   and printed.lower() == target.lower())
        require((printed == target or variant) and not re.search(r"[\w-]$|\w\.$", q[:start])
                and not re.match(r"[\w(-]|\.\w", q[end:]))
        spans.append((eid, start, end))
        require(role in ("redirect", "see_also", "reference"))
        if role == "redirect":
            require(len(parts) == 1 and assets[source]["kind"] in ("definition", "text"))
            require(q[:start] in ("See ", source + ": See ") and q[end:] in ("", "."))
            redirects[source] = [target]
        elif role == "see_also":
            require(re.search(r"\bsee\s+also\b", q[:start], re.I))
        edges.append(dict(source=source, target=target, relation=role, eid=eid, start=start))
    spans.sort()
    require(all(a != b or end <= start for (a, _, end), (b, start, _) in zip(spans, spans[1:])))
    require(sum(e["source"] in redirects for e in edges) == len(redirects))
    TopologicalSorter(redirects).prepare()  # Reject redirect cycles, allow reciprocal suggestions.
    return edges


def schemas(volume: bool) -> tuple[str, ...]:
    """The capacity experiment requires a separate trusted caller opt-in."""
    require(type(volume) is bool)
    return ("qualified/v3",) if volume else ("qualified/v1", "qualified/v2")


def _documents(doc: dict) -> dict:
    if doc["schema"] == "qualified/v1":
        core.shape(doc, "schema scope edition document source pages assets links")
        require(core.matches(core.SLUG, doc["document"]))
        return {doc["document"]: {k: doc[k] for k in ("source", "pages", "assets")}}
    core.shape(doc, "schema scope edition documents links")
    documents = doc["documents"]
    require(type(documents) is dict and 1 <= len(documents) <= (16 if doc["schema"] == "qualified/v3" else 4))
    return documents


def project(raw: bytes, expected_sha256: str, verify: Callable[[dict], bool], *,
            volume: bool = False) -> tuple[dict, dict, list[dict]]:
    """The trusted adapter must check every original, segment, reviewed region and anchor."""
    if volume:
        from .. import local_manifest, local_spans
    limit = local_manifest.LIMIT if volume else 16 * 1024**2
    require(type(raw) is bytes and 0 < len(raw) <= limit and sha256(raw).hexdigest() == expected_sha256)
    doc = core.decode(raw)
    require(type(doc) is dict and doc.get("schema") in schemas(volume) and core.canonical(doc) == raw)
    typed = doc["schema"] != "qualified/v1"
    documents = _documents(doc)
    spans = volume and any(type(d) is dict and "projection" in d for d in documents.values())
    require(not volume or spans or len(raw) <= MAX_BYTES)
    require(not spans or len(documents) == 1 and doc["links"] == [])
    asset_limit, part_limit = (local_spans.MEMBER, local_spans.MEMBER) if spans else (2048, 4096)
    scope, edition = doc["scope"], doc["edition"]
    require(core.matches(core.SLUG, scope) and core.matches(core.SLUG, edition))
    require(type(doc["links"]) is list and len(doc["links"]) <= 4096)
    build = core.identify(doc["schema"], expected_sha256)
    assets, occurrences, sources = {}, {}, {}
    pages, seen = 0, set()
    for name, item in documents.items():
        page_only = volume and isinstance(item, dict) and "page_proof" in item
        core.shape(item, "source pages assets" + (" size transcript" if volume else "")
                   + (" page_proof" if page_only or spans else "") + (" projection" if spans else ""))
        ref = item["source"]
        validate_ref(ref)
        require(core.matches(core.SLUG, name) and ref["key"] == f"sources/{scope}/{edition}/{name}.pdf"
                and len(ref["version"]) <= 128 and ref["version"].lower() not in ("null", "latest"))
        if volume:
            require(type(item["size"]) is int and 1 <= item["size"] <= 64 * 1024**2
                    and core.matches(core.ID, item["transcript"]))
            require(all(other["sha256"] != ref["sha256"] for other in sources.values()))
        remaining = min(1024, 2048 - pages) if volume else 192 - pages
        require(type(item["pages"]) is int and 1 <= item["pages"] <= remaining)
        require(type(item["assets"]) is list and 1 <= len(item["assets"]) <= asset_limit - len(assets))
        pages += item["pages"]
        sources[name] = ref
        if spans:
            local_spans.profile(item, edition)
        group, parts = _assets(item, build, name, typed, seen, part_limit,
                               item["projection"]["bindings"] if spans else None)
        if page_only and not spans:
            from ..local_pages import profile
            profile(item)
        require(assets.keys().isdisjoint(group) and len(parts) <= part_limit - len(occurrences))
        assets.update(group)
        occurrences.update(parts)
    require(len({normalize("NFC", key).casefold() for key in assets}) == len(assets))
    edges = _edges(assets, doc["links"], bundle=typed)
    require(verify(doc) is True and core.canonical(doc) == raw)
    index = dict(scope=scope, edition=edition, build=build, sources=sources, assets=list(assets.values()))
    if spans:
        index["page_inventory"] = next(iter(documents.values()))["projection"]["pages"]
    index["projection"] = core.identify("qualified-route", index, edges)
    return index, occurrences, edges


def route(index: dict, edges: list[dict], key: str) -> tuple[str, list[str]]:
    """Preserve direct lookup for suggestions. Never rank multiple printed targets."""
    body = {k: v for k, v in index.items() if k != "projection"}
    require(index.get("projection") == core.identify("qualified-route", body, edges))
    if not any(a["key"] == key for a in index["assets"]):
        return "abstained", []
    outgoing = {}
    for edge in edges:
        outgoing.setdefault(edge["source"], []).append(edge)
    path = [key]
    while True:
        require(len(path) <= len(index["assets"]))
        choices = outgoing.get(path[-1], [])
        targets = {e["target"] for e in choices}
        if len(targets) > 3:
            return "abstained", []
        if len(targets) > 1:
            return "ambiguous", sorted(targets)
        if not choices or choices[0]["relation"] != "redirect":
            return ("direct" if len(path) == 1 else "redirect"), path
        path.append(choices[0]["target"])
