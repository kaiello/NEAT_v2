"""R71. Grade public Search results against case-bound truth. Verify Source separately."""
from collections import Counter
from typing import NamedTuple
from urllib.parse import parse_qs, urlsplit

from neat import core
from neat.core import require


class Line(NamedTuple):
    asset: str
    kind: str
    document: str
    page: int
    label: str | None
    line: int
    quote: str
    method: str = "native"


class Owner(NamedTuple):
    evidence: str
    part_role: str
    origin: str | None = None
    header: str | None = None


class Release(NamedTuple):
    scope: str
    edition: str
    generation: int
    build: str
    sources: dict[str, tuple[str, str]]
    occurrences: dict[Line, str]
    cells: dict[Line, tuple[str, ...]]
    qualified: bool = False
    owners: dict[Line, Owner] | None = None


class Case(NamedTuple):
    question: str
    mode: str
    expected: tuple[str, ...]
    routes: tuple[tuple[str, ...], ...] = ()
    required: tuple[Line, ...] = ()
    context: tuple[Line, ...] = ()
    status: str = ""
    via: tuple[tuple[str, ...], ...] = ()
    release: Release | None = None


def check_identity(build: str, row: dict, qualified: bool) -> None:
    """Bind the issued link to the exact printed segment, even on a shared page."""
    aid = core.identify("asset", build, row["document"], row["asset"], row["kind"])
    require(row.get("asset_id", aid) == aid)
    anchor = {k: row[k] for k in ("page", "label", "line", "method", "quote")}
    if qualified:
        anchor["occurrence"] = row["occurrence"]
        expected = core.identify("qualified-segment", aid, anchor)
    else:
        anchor.update({k: row[k] for k in ("index", "start", "end", "text_sha256", "document")})
        expected = core.identify("evidence", aid, anchor)
    require(row["id"] == expected)


def _pinned(rev: Release, result: dict, rows: list[dict], lines: tuple[Line, ...], indexed: bool) -> bool:
    if type(result.get("generation")) is not int or any(
            result.get(k) != getattr(rev, k) for k in ("scope", "edition", "generation", "build")):
        return False
    docs = {line.document for line in lines}
    if not docs <= rev.sources.keys() or result.get("sources") != {
            k: dict(version=rev.sources[k][0], sha256=rev.sources[k][1]) for k in docs}:
        return False
    for row, line in zip(rows, lines, strict=True):
        if rev.owners is not None:
            owner = rev.owners.get(line)
            if not owner or row.get("id") != owner.evidence:
                return False
            if indexed and (row.get("region") is not None or any(
                    k not in row or row[k] != getattr(owner, k) for k in ("part_role", "origin", "header"))):
                return False
        if indexed:
            if "occurrence" not in row or row["occurrence"] != rev.occurrences.get(line):
                return False
            pair = rev.cells.get(line)
            if row.get("cells") != (list(pair) if pair else None):
                return False
        try:
            check_identity(rev.build, row, rev.qualified)
        except (KeyError, TypeError, ValueError):
            return False
        url = urlsplit(row.get("link") or "")
        if (type(row.get("index")) is not int or row["index"] != line.page-1 or url.scheme or url.netloc
                or url.path != "/pilot/v1/source/" + row["id"] or url.fragment != f"page={line.page}"
                or parse_qs(url.query, keep_blank_values=True) != dict(
                    edition=[rev.edition], generation=[str(rev.generation)], build=[rev.build],
                    document=[line.document], page=[str(line.page)])):
            return False
    return True


def _routes(case: Case, result: dict, rows: list[dict]) -> bool:
    """Map path steps through their evidence IDs, including the incumbent's untagged rows."""
    if result["status"] == "verified":
        if "hits" in result or not isinstance(result.get("path"), list):
            return False
        paths = [result["path"]]
    else:
        if "path" in result or not isinstance(result.get("hits"), list):
            return False
        hits = result["hits"]
        if tuple(hit["seed"] for hit in hits) != case.expected:
            return False
        paths = [hit["path"] for hit in hits]
    if len(paths) != len(case.routes) or tuple(r[0] for r in case.routes) != case.expected:
        return False
    if case.via and tuple(tuple(step.get("via") for step in path) for path in paths) != case.via:
        return False
    # Shared destinations appear once in evidence, but once per path in hits.
    ids = tuple(dict.fromkeys(i for path in paths for step in path for i in step["evidence"]))
    if ids != tuple(row["id"] for row in rows):
        return False
    for path, route in zip(paths, case.routes, strict=True):
        if len(path) != len(route):
            return False
        for step, key in zip(path, route, strict=True):
            parts = [row for row in rows if row["asset"] == key]
            if not parts or step["evidence"] != [p["id"] for p in parts]:
                return False
            if any(p.get("asset_id", step["id"]) != step["id"] for p in parts):
                return False
    return True


def grade(case: Case, result: dict, *, indexed: bool = False) -> dict:
    """Credit optional context once. Compare order independently of link multiplicity."""
    status = result["status"]
    disposition = {"verified": "support", "sources": "support", "candidates": "related",
                   "ambiguous": "ambiguous", "abstained": "abstain"}[status]
    if any(h["relevance"] != "lookup" for h in result.get("hits", [])):
        disposition = "related"
    seeds = tuple(result.get("candidates", [])) == case.expected
    rows = result.get("evidence", [])
    lines = tuple(Line(*(row[field] for field in Line._fields)) for row in rows)
    got, required, allowed = map(Counter, (lines, case.required, case.context))
    missing = (required - got).total()
    optional = (got - required) & allowed
    surplus = (got - required - optional).total()
    delivered = tuple(line for line in lines if line not in allowed)
    # Independent route order across assets, physical reading order within each.
    order = list(dict.fromkeys(k for route in case.routes for k in route))
    expected_rows = case.required + tuple(optional.elements())
    ordered = (delivered == case.required and all(line.asset in order for line in expected_rows)
               and lines == tuple(sorted(expected_rows, key=lambda l: (order.index(l.asset), l.page, l.line))))
    missing_links = sum(not r.get("link") for r in rows)
    if status in ("ambiguous", "abstained"):
        expected = dict(status=status)
        if status == "ambiguous":
            expected["candidates"] = list(case.expected)
        routes = not case.routes and result == expected
        valid = not case.required and not case.context
    else:
        routes = _routes(case, result, rows)
        valid = bool(case.required)
        if case.release:
            valid &= _pinned(case.release, result, rows, lines, indexed)
        for line, row in zip(lines, rows, strict=True):
            role = "context" if line in allowed else "support"
            if indexed:
                valid &= bool(row.get("asset_id")) and row.get("role") == role
            valid &= (bool(row.get("link")) and type(line.page) is int and type(line.line) is int
                      and (row.get("role") == role or "role" not in row and "asset_id" not in row))
    typed = valid and not missing and not surplus
    exact = disposition == case.mode and (not case.status or case.status == status)
    matched = exact and seeds and routes and ordered and typed
    return dict(matched=matched, disposition=disposition, exact=exact, seeds=seeds, routes=routes,
                ordered=ordered, typed=typed, missing=missing, missing_links=missing_links, surplus=surplus, context=optional.total())
