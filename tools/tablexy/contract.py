"""R03/R42. Compile an independently approved, sparse matrix into typed edges."""
from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
import re
from typing import Callable

from neat import core
from neat.core import require
from tools.assets8a.contract import parse as caption

SCHEMA = "reviewed-table/v1"


@dataclass(frozen=True)
class Review:
    """Trusted configuration. Approval is external to the immutable data and caller."""
    digest: str
    read: Callable[[], bytes]
    approved: Callable[[str, str], bool]  # release ticket, review digest

    def check(self, ticket: str) -> None:
        require(core.matches(core.ID, self.digest) and self.approved(ticket, self.digest) is True)

    def open(self, head: dict, index: dict) -> dict:
        self.check(head["ticket"])
        raw = self.read()
        require(type(raw) is bytes and 0 < len(raw) <= 8 * 1024**2
                and sha256(raw).hexdigest() == self.digest)
        doc = core.decode(raw)
        core.shape(doc, "schema scope edition build fragments")
        require(doc["schema"] == SCHEMA and core.canonical(doc) == raw and "projection" in index)
        require(all(doc[k] == index[k] == head[k] for k in ("scope", "edition", "build")))
        require(type(doc["fragments"]) is list and 1 <= len(doc["fragments"]) <= 192)
        return doc


def _text(s) -> bool:
    return type(s) is str and s.isprintable() and 0 < len(s) <= 240 and s == s.strip()


def _int(n, low=0, high=4096) -> bool:
    return type(n) is int and low <= n <= high


def _box(box: list, size: list) -> None:
    require(type(box) is list and len(box) == 4 and all(type(v) in (int, float) for v in box))
    l, t, r, b = box
    require(0 <= l < r <= size[0] and 0 <= t < b <= size[1])


def _evidence(node: dict, size: list) -> None:
    _box(node["box"], size)
    require(_int(node["line"], 1, 2**31-1))


def _cells(f: dict) -> dict:
    """Local addresses refer only to original printed rectangles, never filler slots."""
    cells, taken = {}, set()
    require(type(f["cells"]) is dict and 1 <= len(f["cells"]) <= 4096)
    for ref, c in f["cells"].items():
        core.shape(c, "role span box line text state")
        require(_text(ref) and c["role"] in ("row_header", "column_header", "corner", "body"))
        _evidence(c, f["size"])
        require(type(c["span"]) is list and len(c["span"]) == 4 and all(map(_int, c["span"])))
        i, r, j, k = c["span"]
        require(i < r and j < k and len(taken) + (r-i)*(k-j) <= 65536)
        for y in range(i, r):
            for x in range(j, k):
                require((y, x) not in taken)
                taken.add((y, x))
        state, text = c["state"], c["text"]
        require(state in ("value", "range", "blank", "dash", "blocked", "unresolved"))
        require(_text(text) or text == "")
        if state in ("value", "range", "blank", "dash"):
            require((state == "blank") == (text == "") and (state == "dash") == (text in ("-", "–", "—")))
            require(c["role"] == "body" or state == "value")
        cells[ref] = dict(c, id=core.identify("xy-cell", f["anchor"], c))
    return cells


def _axes(f: dict, cells: dict, kind: str) -> dict:
    axes = {}
    other = 2 if kind == "row" else 0
    seq = f[kind + "s"]
    require(type(seq) is list and 1 <= len(seq) <= 4096)
    for axis in seq:
        core.shape(axis, "position headers")
        p, refs = axis["position"], axis["headers"]
        require(_int(p) and p not in axes and type(refs) is list and 1 <= len(refs) <= 8)
        headers = [cells[k] for k in refs]
        end = 0
        for h in headers:
            s = h["span"]
            require(h["role"] == kind + "_header" and s[2-other] <= p < s[3-other]
                    and s[other] >= end and _text(h["text"]))
            end = s[other+1]
        ids = [h["id"] for h in headers]
        axes[p] = dict(id=core.identify("xy-" + kind, f["anchor"], p, ids), position=p,
                       path=[h["text"] for h in headers], headers=headers)
    return axes


def _binding(f: dict, item: dict, rows: dict, columns: dict, cells: dict) -> dict:
    core.shape(item, "row column cell unit note condition scope")
    y, x = item["row"], item["column"]
    require(_int(y) and _int(x))
    row, col, cell = rows[y], columns[x], cells[item["cell"]]
    i, r, j, k = cell["span"]
    require(cell["role"] == "body" and i <= y < r and j <= x < k)
    require(row["headers"][-1]["span"][3] <= j and col["headers"][-1]["span"][1] <= i)
    state = cell["state"]
    if any(h["state"] != "value" for h in row["headers"] + col["headers"]):
        state = "unresolved"
    unit, note, cond, scope = (item[q] for q in ("unit", "note", "condition", "scope"))
    for n in (scope, note):
        if n is not None:
            core.shape(n, "line box text")
            require(_text(n["text"]))
            _evidence(n, f["size"])
    if state not in ("blocked", "unresolved"):
        require((scope is not None) == (r-i > 1 or k-j > 1))
        require(unit is None or _text(unit) and any(
            unit == s or "(" + unit + ")" in s for s in col["path"] + row["path"]))
        require((note is not None) == cell["text"].endswith("*"))
        if note:
            require(note["text"].startswith("* ") and _text(cond) and cond in note["text"])
        else:
            require(cond is None)
    return dict(anchor=f["anchor"], row=row, column=col, cell=cell, state=state,
                unit=unit, footnote=note, condition=cond, span_scope=scope)


def _anchor(a: dict, asset: dict, part: dict, index: dict, prior: str | None) -> None:
    core.shape(a, "table document source caption occurrence page label line box previous")
    require(a["caption"] == part["id"] and a["previous"] == prior)
    require(_int(a["page"], 1) and _int(a["line"], 1, 2**31-1))
    require(all(a[k] == part[k] for k in ("page", "label", "line", "document")))
    require(a["source"] == index["sources"][asset["document"]] and core.matches(core.ID, a["occurrence"]))
    require(caption(part["quote"]) == ("table", asset["key"], prior is not None))
    require(part["role"] == ("continuation" if prior else "caption"))
    original = {k: part[k] for k in ("page", "label", "line", "quote", "method", "role", "region")}
    original["occurrence"] = a["occurrence"]
    require(part["id"] == core.identify("qualified-segment", asset["id"], original))


@dataclass(frozen=True)
class Axes:
    table: str
    page: int
    rows: dict
    columns: dict


def compile_review(review: Review, head: dict, index: dict, *,
                   axes: list[Axes] | None = None) -> tuple[dict, list[dict]]:
    doc = review.open(head, index)
    tables = {a["key"]: a for a in index["assets"] if a["kind"] == "table"}
    fragments = defaultdict(list)
    for f in doc["fragments"]:
        core.shape(f, "anchor size rows columns cells bindings")
        fragments[f["anchor"]["table"]].append(f)
    paths, edges = {}, []
    for key, parts in fragments.items():
        asset = tables[key]
        captions = [p for p in asset["parts"] if p.get("role") in ("caption", "continuation")]
        prior = None
        for f, part in zip(parts, captions, strict=True):
            _anchor(f["anchor"], asset, part, index, prior)
            prior = part["id"]
            require(type(f["size"]) is list and len(f["size"]) == 2 and
                    all(type(p) in (int, float) and 0 < p <= 4800 for p in f["size"]))
            _box(f["anchor"]["box"], f["size"])
            cells = _cells(f)
            rows, columns = (_axes(f, cells, kind) for kind in ("row", "column"))
            if axes is not None:
                # Retain identities even when an entire axis has no declared intersections.
                axes.append(Axes(key, part["page"], rows, columns))
            require(type(f["bindings"]) is list and len(paths) + len(f["bindings"]) <= 16384)
            covered = set()
            for item in f["bindings"]:
                path = _binding(f, item, rows, columns, cells)
                row, col = path["row"], path["column"]
                slot = core.identify("xy-slot", review.digest, row["id"], col["id"])
                require(slot not in paths)
                paths[slot] = path
                covered.add(item["cell"])
                edges.append(dict(asset=asset["id"], caption=prior, slot=slot, row=row["id"],
                                  column=col["id"], cell=path["cell"]["id"],
                                  row_headers=[h["id"] for h in row["headers"]],
                                  column_headers=[h["id"] for h in col["headers"]],
                                  proof=core.identify("xy-proof", path)))
            require(covered == {k for k, v in cells.items() if v["role"] == "body"})
    require(paths)
    return paths, edges
