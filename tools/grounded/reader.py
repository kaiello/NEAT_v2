"""R71. Opt in at the trusted binding only. Source and paths stay with the existing adapter."""
from dataclasses import replace

from neat import handlers
from neat.core import require
from tools.etl.hybrid import native
from tools.indexed.reader import Reader
from . import policy


def enable(rt: handlers.Runtime) -> handlers.Runtime:
    require(type(rt.indexed) is Reader)
    return replace(rt, indexed=Grounded(rt.indexed.adapter, rt.indexed.clarification))


class Grounded(Reader):
    def lookup(self, who: str, body: dict) -> dict:
        head = self.current(who)
        pins = {k: head[k] for k in ("edition", "generation")}
        require(all(body.get(k, v) == v for k, v in pins.items()))
        text = body["question"]
        if not native.literal(text) or not policy.permitted(text):
            return dict(status="abstained")
        engine = self.adapter.engine
        ranked = engine.nominate(who, text, **pins)
        require(self.current(who) == head)
        index = self.adapter.snapshot(who)
        require(index["assets"] == engine.inventory.assets)
        status, picks = policy.select(text, index["assets"], ranked)
        if status == "ambiguous":
            result = self._ambiguity(who, index, picks)
        elif picks:
            result = self._deliver(who, head, index, status, picks)
        else:
            result = dict(status="abstained")
        require(self.current(who) == head)
        return result
