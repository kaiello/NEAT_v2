"""R71. Grade public Search results against case-bound truth. Verify Source separately."""
from collections import Counter
from typing import NamedTuple


class Line(NamedTuple):
    asset: str
    kind: str
    document: str
    page: int
    label: str | None
    line: int
    quote: str
    method: str = "native"


class Case(NamedTuple):
    question: str
    mode: str
    expected: tuple[str, ...]
    routes: tuple[tuple[str, ...], ...] = ()
    required: tuple[Line, ...] = ()
    context: tuple[Line, ...] = ()


def _routes(case: Case, result: dict, rows: list[dict]) -> bool:
    """Map path steps through their evidence IDs, including the incumbent's untagged rows."""
    if result["status"] == "verified":
        paths = [result["path"]]
    else:
        hits = result["hits"]
        if tuple(hit["seed"] for hit in hits) != case.expected:
            return False
        paths = [hit["path"] for hit in hits]
    if len(paths) != len(case.routes) or tuple(r[0] for r in case.routes) != case.expected:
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
    ordered = delivered == case.required
    if status in ("ambiguous", "abstained"):
        expected = dict(status=status)
        if status == "ambiguous":
            expected["candidates"] = list(case.expected)
        routes = not case.routes and result == expected
        valid = not case.required and not case.context
    else:
        routes = _routes(case, result, rows)
        valid = bool(case.required)
        for line, row in zip(lines, rows, strict=True):
            role = "context" if line in allowed else "support"
            if indexed:
                valid &= bool(row.get("asset_id")) and row.get("role") == role
            valid &= (bool(row.get("link")) and type(line.page) is int and type(line.line) is int
                      and (row.get("role") == role or "role" not in row and "asset_id" not in row))
    typed = valid and not missing and not surplus
    matched = (disposition == case.mode and seeds and routes and ordered and typed)
    return dict(matched=matched, disposition=disposition, seeds=seeds, routes=routes, ordered=ordered, typed=typed,
                missing=missing, surplus=surplus, context=optional.total())
