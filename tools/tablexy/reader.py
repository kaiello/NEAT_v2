"""Opt-in qualified member port. No runtime, approval or source path comes from an event."""
from dataclasses import dataclass, replace
from hashlib import sha256
import re

from neat import handlers, query
from neat.core import identify, require
from tools.indexed.normalized import Adapter
from tools.indexed.reader import Reader
from . import graph, question
from .contract import Axes, Review, compile_review


def stage(rt: handlers.Runtime, review: Review, *, operator: str) -> None:
    """Trusted preparation only. Reader attachment and lookups never create graph nodes."""
    reader = rt.indexed
    require(isinstance(reader, Reader) and isinstance(reader.adapter, Adapter))
    head = reader.current(operator)
    require(head["scope"] == rt.scope)
    _, edges = compile_review(review, head, reader.adapter.snapshot(operator))
    reader.adapter._eligible(operator)
    review.check(head["ticket"])
    graph.stage(reader.adapter.engine, operator, review.digest, edges)
    require(reader.current(operator) == head)
    review.check(head["ticket"])


def enable(rt: handlers.Runtime, *, review: Review) -> handlers.Runtime:
    """Bind only the matrix port of one authorized member. Keep rt for ordinary queries."""
    require(isinstance(rt.indexed, Reader) and isinstance(rt.indexed.adapter, Adapter))
    return replace(rt, indexed=Matrix(rt.indexed, review))


def _coordinates(axes: list[Axes], q: dict) -> tuple[list, list]:
    """Resolve physical identities using reviewed axes alone, including empty ones."""
    rows, columns = [], []
    for f in axes:
        if f.table.casefold() != q["table"].casefold() or q["page"] not in (None, f.page):
            continue
        local = [y for y in f.rows.values() if q["ordinal"] in (None, y["position"] + 1)
                 and y["path"][-len(q["y"]):] == q["y"]]
        if local:
            rows.extend(local)
            # Repeated headers on another fragment do not compete for this row.
            columns.extend(x for x in f.columns.values() if q.get("column") in (None, x["position"] + 1)
                           and x["path"][-len(q["x"]):] == q["x"])
    return rows, columns


def _choose(axes: list[Axes], paths: dict, digest: str, text: str, q: dict) -> tuple[str, str | None]:
    # A printed suffix can look exactly like a unit, page or other qualifier.
    # Test longer literals before allowing the shorter parse to choose a cell.
    for probe in question.longer_headers(text, q):
        if all(_coordinates(axes, probe)):
            return "ambiguous", None
    rows, columns = _coordinates(axes, q)
    if not rows or not columns:
        return "absent", None
    if len(rows) != 1 or len(columns) != 1:
        return "ambiguous", None
    row, col = rows[0], columns[0]
    if row["path"] == q["y"] and col["path"] == q["x"]:
        slot = identify("xy-slot", digest, row["id"], col["id"])
        p = paths.get(slot)
        if p and q["unit"] in (None, p["unit"]) and q["condition"] == p["condition"]:
            return p["state"], slot
    return "absent", None


@dataclass(frozen=True)
class Matrix:
    base: Reader
    review: Review

    @property
    def adapter(self) -> Adapter:
        return self.base.adapter

    def current(self, who: str) -> dict:
        return self.base.current(who)

    def _snapshot(self, who: str, head: dict) -> tuple[dict, dict, list[Axes]]:
        self.review.check(head["ticket"])
        index = self.adapter.snapshot(who)
        axes = []
        paths, edges = compile_review(self.review, head, index, axes=axes)
        graph.verify(self.adapter.engine, who, self.review.digest, edges)
        require(self.current(who) == head)
        return index, paths, axes

    def _finish(self, who: str, head: dict) -> None:
        self.review.check(head["ticket"])
        require(self.current(who) == head)

    def lookup(self, who: str, body: dict) -> dict:
        head = self.current(who)
        require(all(body.get(k, head[k]) == head[k] for k in ("edition", "generation")))
        q = question.parse(body["question"])
        if q is None:
            if re.fullmatch(r"(?:show|open) table [\w][\w.()-]*", body["question"].strip(), re.I):
                return self.base.lookup(who, body)
            return dict(status="abstained")
        index, paths, axes = self._snapshot(who, head)
        state, slot = _choose(axes, paths, self.review.digest, body["question"], q)
        if state == "ambiguous":
            result = dict(status="ambiguous", clarification=True,
                          prompt="Use exact X/Y paths, viewer page and row or column ordinals.")
        elif state in ("value", "range"):
            result = self._support(who, head, index, slot, paths[slot])
        else:
            result = dict(status="abstained", disposition=state)
        self._finish(who, head)
        return result

    def _support(self, who: str, head: dict, index: dict, slot: str, p: dict) -> dict:
        anchor = p["anchor"]
        key = anchor["table"]
        mode, keys, path = self.adapter.path(who, index, key)
        if mode != "direct" or keys != [key]:
            return dict(status="abstained")
        asset, = [a for a in index["assets"] if a["key"] == key]
        require(asset["kind"] == "table" and path == [dict(id=asset["id"], via="DIRECT",
                evidence=[v["id"] for v in asset["parts"]])])
        part, = [v for v in asset["parts"] if v["id"] == anchor["caption"]]
        context = self.base._part(index, head, asset, part, "context")
        require(context["occurrence"] == anchor["occurrence"])
        cell = p["cell"]
        proof = {k: v for k, v in p.items() if k != "anchor"}
        proof.update(review=self.review.digest, caption=part["id"], caption_line=part["line"],
                     caption_box=anchor["box"], previous=anchor["previous"])
        row = dict(id=slot, asset=key, asset_id=asset["id"], kind="table", role="support",
                   part_role="cell", line=cell["line"], quote=cell["text"], proof=proof,
                   quote_sha256=sha256(cell["text"].encode()).hexdigest(),
                   **{k: context[k] for k in ("document", "page", "index", "label", "occurrence")})
        row["link"] = query._link(head, row)
        ref = index["sources"][part["document"]]
        result = {k: head[k] for k in ("scope", "edition", "generation", "build")}
        result.update(status="verified", candidates=[key], evidence=[row], view="original_page_only",
                      sources={part["document"]: {k: ref[k] for k in ("version", "sha256")}},
                      path=[dict(id=asset["id"], via="DIRECT", evidence=[slot])])
        return result

    def reopen(self, who: str, eid: str, params: dict) -> tuple[bytes, dict]:
        head = self.current(who)
        if head["ticket"] + ":" + eid in self.adapter.engine.rows:
            # Existing page links remain ordinary qualified citations.
            return self.base.reopen(who, eid, params)
        _, paths, _ = self._snapshot(who, head)
        p = paths[eid]
        require(p["state"] in ("value", "range"))
        data, observed = self.base.reopen(who, p["anchor"]["caption"], params)
        require(observed == head)
        self._finish(who, head)
        return data, head
