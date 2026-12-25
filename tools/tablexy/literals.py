"""R42/R52. Punctuation and qualifier collisions on a third pinned synthetic original."""
from collections import Counter
from hashlib import sha256
import logging

from neat import core
from neat.core import require
from neat.local_client import ask
from tools.etl import embeddings
from tools.etl.hybrid.standalone import sandbox
from . import reader, sample
from .check import _deny, _pair


def _cases():
    for row, left, right in (("Delta/Elm", "12", "18"), ("Delta/Fir", "14", "20"),
                             ("Vale/Elm", "30-35", "30-35")):
        stem = f"Show the entry in table T8 for row {row} and column Dry (kg)/Ready"
        yield stem + "?", None
        yield stem + "? on page 4", (row, "Ready?", right, 4)
        for label, value in (("Ready", left), ("Ready?", right)):
            yield f"XY T8 | X Dry (kg)/{label} | Y {row}", (row, label, value, 4)
    yield "In table T8, find the entry for row Delta/Fir and column Dry (kg)/Ready?", None
    yield "XY T8 | X Wet (kg)/Hold | Y Glen/Plum", None
    yield "Find the value in table T8 for row Ridge/Bramble and column Dry (kg)/Net in kg?", None
    for label, value in (("Net", "17"), ("Net in kg", "21")):
        yield f"XY T8 | X Dry (kg)/{label} | Y Ridge/Bramble | ordinal 4", (
            "Ridge/Bramble", label, value, 5)


def run():
    logging.getLogger("neo4j").setLevel(logging.ERROR)
    embeddings.initialize()
    counts, links, merged = Counter(), set(), set()
    with sandbox() as graph:
        s = sample.Sample(graph, competing="punctuated")
        require(sha256(s.pdf).hexdigest() == "d3a8d2e6d92975340d64bfe796abfbffc2cbdbb623b55447fc7a40bacda0d10e")
        reader.stage(s.rt, s.review, operator="reader")
        rt = reader.enable(s.rt, review=s.review)
        for text, expected in _cases():
            result = ask(rt, text, edition="r1", generation=1)
            if expected is None:
                require(result["status"] == "ambiguous" and result["clarification"] is True
                        and set(result) == {"status", "clarification", "prompt"})
                counts["ambiguous"] += 1
                continue
            y, x, value, page = expected
            require(result["status"] == "verified" and result["candidates"] == ["T8"])
            row, = result["evidence"]
            proof = row["proof"]
            require(row["page"] == page and row["asset"] == "T8" and row["role"] == "support")
            require(proof["row"]["path"] == y.split("/") and proof["column"]["path"] == ["Dry (kg)", x])
            require(row["quote"] == proof["cell"]["text"] == value and proof["unit"] == "kg")
            if value == "30-35":
                require(proof["span_scope"] and proof["state"] == "range")
                merged.add(proof["cell"]["id"])
            _pair(rt, row["link"], s.pdf, page)
            links.add(row["link"])
            counts["pairs"] += 1
        require(len(merged) == 1 and len(links) == 8)
        s.allowed = False
        for link in links:
            _deny(rt, link)
        return dict(counts, revoked=len(links))


if __name__ == "__main__":
    print(core.canonical(run()).decode())
