"""Opt-in qualified member port. No runtime, approval or source path comes from an event."""
from dataclasses import dataclass, replace
from hashlib import sha256
import re

from neat import handlers, query
from neat.core import require
from tools.indexed.normalized import Adapter
from tools.indexed.reader import Reader
from . import graph, question
from .contract import Review, compile_review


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


def _choose(paths: dict, q: dict) -> tuple[str, str | None]:
    # Keep blocked and unresolved competitors until ambiguity has been decided.
    found = []
    for uid, p in paths.items():
        a, col, row = p["anchor"], p["column"], p["row"]
        if (a["table"].casefold() == q["table"].casefold()
                and q["page"] in (None, a["page"])
                and q["ordinal"] in (None, row["position"] + 1)
                and col["path"][-len(q["x"]):] == q["x"]
                and row["path"][-len(q["y"]):] == q["y"]):
            found.append(uid)
    if len(found) > 1:
        return "ambiguous", None
    if found:
        p = paths[found[0]]
        if (p["column"]["path"] == q["x"] and p["row"]["path"] == q["y"]
                and q["unit"] in (None, p["unit"]) and q["condition"] == p["condition"]):
            return p["state"], found[0]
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

    def _snapshot(self, who: str, head: dict) -> tuple[dict, dict]:
        self.review.check(head["ticket"])
        index = self.adapter.snapshot(who)
        paths, edges = compile_review(self.review, head, index)
        graph.verify(self.adapter.engine, who, self.review.digest, edges)
        require(self.current(who) == head)
        return index, paths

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
        index, paths = self._snapshot(who, head)
        state, slot = _choose(paths, q)
        if state == "ambiguous":
            result = dict(status="ambiguous", clarification=True,
                          prompt="Specify the full row and column paths, viewer page and row ordinal.")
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
        _, paths = self._snapshot(who, head)
        p = paths[eid]
        require(p["state"] in ("value", "range"))
        data, observed = self.base.reopen(who, p["anchor"]["caption"], params)
        require(observed == head)
        self._finish(who, head)
        return data, head
