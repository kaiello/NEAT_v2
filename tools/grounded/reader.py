"""R71. Opt in at the trusted binding only. Source and paths stay with the existing adapter."""
from collections import Counter
from dataclasses import dataclass, field, replace

from neat import handlers
from neat.core import require
from tools.etl.hybrid import native
from tools.indexed.reader import Reader
from . import policy


def enable(rt: handlers.Runtime, *, counts: Counter | None = None) -> handlers.Runtime:
    """Optional operator-owned aggregate counters. No event or response fields."""
    require(type(rt.indexed) is Reader and (counts is None or type(counts) is Counter))
    return replace(rt, indexed=Grounded(rt.indexed.adapter, rt.indexed.clarification, counts))


@dataclass(frozen=True)
class Grounded(Reader):
    counts: Counter | None = field(default=None, repr=False, compare=False)

    def lookup(self, who: str, body: dict) -> dict:
        head = self.current(who)
        pins = {k: head[k] for k in ("edition", "generation")}
        require(all(body.get(k, v) == v for k, v in pins.items()))
        text = body["question"]
        engine = self.adapter.engine
        if not native.literal(text) or not policy.permitted(text, inventory=engine.inventory):
            if self.counts is not None:
                self.counts["screened"] += 1
            return dict(status="abstained")
        ranked = engine.nominate(who, text, **pins)
        require(self.current(who) == head)
        index = self.adapter.snapshot(who)
        require(index["assets"] == engine.inventory.assets)
        status, picks = policy.select(text, index["assets"], ranked, counts=self.counts)
        if status == "ambiguous":
            result = self._ambiguity(who, index, picks)
        elif picks:
            result = self._deliver(who, head, index, status, picks)
        else:
            result = dict(status="abstained")
        require(self.current(who) == head)
        if self.counts is not None:
            self.counts.update(nominations=1, nominees=len(ranked), selected=len(picks))
            if result["status"] == "abstained":
                reason = "route_rejected" if picks else "no_witness" if ranked else "no_nominees"
            else:
                reason = "clarified" if result["status"] == "ambiguous" else "delivered"
            self.counts[reason] += 1
        return result
