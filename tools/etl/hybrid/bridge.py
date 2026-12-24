"""R03/R11/R51. Normalized, locally verified segments. No extraction or reader authority."""
from graphlib import TopologicalSorter
from hashlib import sha256
import re
from typing import Callable
from unicodedata import normalize

from neat import core
from neat.core import require
from neat.store import validate_ref


def _text(value: str, limit: int) -> bool:
    return (type(value) is str and 0 < len(value) <= limit and value.isprintable()
            and value == value.strip())


def _assets(doc: dict, build: str) -> tuple[dict, dict]:
    names, locations, seen = set(), set(), set()
    assets, occurrences, labels = {}, {}, {}
    for item in doc["assets"]:
        core.shape(item, "key kind parts")
        key, kind, parts = item["key"], item["kind"], item["parts"]
        require(_text(key, 240) and any(c.isalnum() for c in key))
        require(kind in ("definition", "text", "figure", "image", "table"))
        name = normalize("NFC", key).casefold()
        require(name not in names and type(parts) is list and 1 <= len(parts) <= 4096 - len(occurrences))
        names.add(name)
        aid = core.identify("asset", build, doc["document"], key, kind)
        asset = dict(key=key, kind=kind, id=aid, document=doc["document"], parts=[])
        previous = (0, 0)
        for p in parts:
            core.shape(p, "page label line method quote occurrence")
            n, line, label, occ = p["page"], p["line"], p["label"], p["occurrence"]
            require(type(n) is int and 1 <= n <= doc["pages"] and type(line) is int and 1 <= line < 2**31)
            require(previous < (n, line) and (n, line) not in locations)
            previous = (n, line)
            locations.add(previous)
            require((label is None or _text(label, 128)) and labels.setdefault(n, label) == label)
            require(p["method"] in ("ocr", "native") and _text(p["quote"], 2048))
            if kind in ("figure", "image", "table"):
                require(core.matches(core.ID, occ) and occ not in seen)
                seen.add(occ)
            else:
                require(occ is None)
            eid = core.identify("qualified-segment", aid, p)
            occurrences[eid] = occ
            asset["parts"].append(dict(id=eid, document=doc["document"], index=n-1, page=n,
                                       label=label, line=line, method=p["method"], quote=p["quote"],
                                       quote_sha256=sha256(p["quote"].encode()).hexdigest()))
        assets[key] = asset
    return assets, occurrences


def _edges(assets: dict, links: list[dict]) -> list[dict]:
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
        require(q[start:end] == target and not re.search(r"[\w-]$|\w\.$", q[:start])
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


def project(raw: bytes, expected_sha256: str, verify: Callable[[dict], bool]) -> tuple[dict, dict, list[dict]]:
    """The trusted adapter must check the original, every segment and its anchors."""
    require(type(raw) is bytes and 0 < len(raw) <= 16 * 1024**2 and sha256(raw).hexdigest() == expected_sha256)
    doc = core.decode(raw)
    core.shape(doc, "schema scope edition document source pages assets links")
    require(doc["schema"] == "qualified/v1" and core.canonical(doc) == raw)
    scope, edition, name, ref = doc["scope"], doc["edition"], doc["document"], doc["source"]
    require(all(core.matches(core.SLUG, v) for v in (scope, edition, name)))
    validate_ref(ref)
    require(ref["key"] == f"sources/{scope}/{edition}/{name}.pdf" and len(ref["version"]) <= 128
            and ref["version"].lower() not in ("null", "latest"))
    require(type(doc["pages"]) is int and 1 <= doc["pages"] <= 192)
    require(type(doc["assets"]) is list and 1 <= len(doc["assets"]) <= 2048)
    require(type(doc["links"]) is list and len(doc["links"]) <= 4096)
    build = core.identify("qualified/v1", expected_sha256)
    assets, occurrences = _assets(doc, build)
    edges = _edges(assets, doc["links"])
    require(verify(doc) is True and core.canonical(doc) == raw)
    index = dict(scope=scope, edition=edition, build=build, sources={name: ref}, assets=list(assets.values()))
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
