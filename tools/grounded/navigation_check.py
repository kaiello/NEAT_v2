"""R07/R08/R13/R17/R71. Two frozen synthetic editions through the combined Search and Source."""
from collections import Counter
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest.mock import patch

from neat.core import canonical, require
from tools.etl import edition_reader, editions, pipeline
from tools.etl.collection_smoke import _reopen
from tools.indexed import rendition
from tools.indexed.__main__ import launcher
from tools.tablexy import collection as tables
from . import collection, collection_check


BOOKS = (
    ("guide", "n1", "v1", (
        ("P3", "text", "The ferry leaves at noon."),
        ("T7", "table", "Table T7 - Summer hours"),
        ("text-Z8", "text", "Meet at the garden gate."),
        ("Q6", "text", "Q6: (See P3 in guide n1 v1.)"),
        ("text-K5", "text", "A blue map is available."))),
    ("guide", "n2", "v2", (
        ("T8", "table", "Table T8: Winter hours"),
        ("text-K5", "text", "Rent a bicycle here."),
        ("B6", "definition", "B6: Seed packets."))),
)
PDF = {"n1": "ff0ed6651871c05b3daf7fc5a6dead6285034236963798eb2c4586aa26819b0b",
       "n2": "523d5fbb42e75624cf0dcd1ee1b9ee9fff9eafb6919245510b56afc71abfc3eb"}
OCCURRENCES = {
    ("n1", "T7"): "bd1088fce9eddcceba421c66485a8ccdd4222fe3665ea796c0c24b4f9808ed18",
    ("n2", "T8"): "d1d35e0074eb9d703e540928ed5790b84f9610b159323f30c20fabbe2e4881e5",
}
PIN = " in guide n1 v1"


def _stage(store):
    # Only the synthetic input labels change. Stage and verify the real originals.
    with patch.dict(collection_check.OCCURRENCES, OCCURRENCES):
        return collection_check._stage(store, BOOKS, PDF, ())


def _probe(store, graph, raw, seal, mids, originals, pins, truth):
    totals, stages, errors = Counter(), Counter(), []

    def activate(generation, peer):
        access = {mid: dict(read=["reader", "partial", peer],
                            source=["reader", peer] + (["partial"] if ed == "n1" else []))
                  for ed, mid in mids.items()}
        return editions.activate(store, graph, raw, sha256(raw).hexdigest(), seal, access,
                                 expected=generation, operator="reader")

    def client(active, user):
        api = edition_reader.Reader(active, lambda: ("rig", user))
        return tables.enable(collection.enable(api, counts=stages), reviews={})

    def ask(api, text, status="abstained", tag=None, role="navigation", *, page=False):
        before = stages["nominations"]
        reply = api.search(dict(question=text))
        totals.update(["questions", reply["status"]])
        if reply["status"] != status:
            errors.append((totals["questions"], reply["status"], status))
            return
        if status == "ambiguous":
            expected = [pins[e, "text-K5"] for e in ("n1", "n2")]
            require(dict(reply, options=sorted(reply["options"], key=canonical)) == dict(
                status=status, clarification=True, prompt="Please specify the document, edition, version and key.",
                options=sorted(expected, key=canonical)))
        elif not tag:
            require(reply == dict(status=status))
        else:
            require(set(reply) == {"status", "evidence"})
            row, = reply["evidence"]
            locator = row["locator"]
            gold = dict(truth[tag], locator=locator, role=role)
            if page:
                require(stages["nominations"] == before)
                fields = "document edition version sha256 page index label id locator role"
                gold = dict({k: gold[k] for k in fields.split()}, kind="page")
            else:
                require(stages["nominations"] > before)
            require(row == gold and locator.startswith(gold["id"]))
            _reopen(api, locator, originals[tag[0]])
            totals["readback_pairs"] += 1
            return locator

    def deny(api, locator):
        for span in (None, "bytes=17-40"):
            reply = api.open(locator, span)
            require(reply.status == 404 and next(reply.body, None) is None)
            totals["denied"] += 1

    first = activate(0, "former")
    reader, partial, former = (client(first, user) for user in ("reader", "partial", "former"))
    ask(reader, "Open text-Z8", "sources", ("n1", "text-Z8"))
    ask(reader, "Show text text-Z8", "sources", ("n1", "text-Z8"))
    ask(reader, "Show P3", "sources", ("n1", "P3"))  # Physical page 1, not 3.
    ask(reader, "Show table T7", "sources", ("n1", "T7"), "support")
    ask(reader, "Show table T8", "sources", ("n2", "T8"), "support")
    ask(reader, "Open text-K5", "ambiguous")
    ask(partial, "Find text-K5" + PIN, "sources", ("n1", "text-K5"))
    ask(reader, "Show page 2" + PIN, "sources", ("n1", "T7"), page=True)
    old = ask(former, "Open physical page 3" + PIN, "sources", ("n1", "text-Z8"), page=True)
    other = ask(reader, "Open text-K5 in guide n2 v2", "sources", ("n2", "text-K5"))
    for q in ("What is P3?", "P3", "What is text-Z8?", "Show Z8", "Open text-Z8 and Z8", "Show Q6",
              "Show figure P3", "Show figure T7" + PIN, "Show table T7 row two", "Open page 3",
              "Show page 0" + PIN, "Open page 6" + PIN, "Open page 3 in guide n1 v2",
              "Show figure on page 2" + PIN, "Open physical page 3 in guide n1", "Explain text-Z8"):
        ask(reader, q)
    for q in ("Open text-K5", "Show page 2 in guide n2 v2", "Find text-K5 in guide n2 v2"):
        ask(partial, q, "withheld")
    if errors:
        raise ValueError(canonical(errors).decode())
    deny(partial, other)
    deny(reader, old)
    second = activate(1, "replacement")
    deny(former, old)
    deny(client(second, "former"), old)
    ask(former, "Open text-Z8", "withheld")
    ask(client(second, "replacement"), "Show page 3" + PIN, "sources", ("n1", "text-Z8"), page=True)
    require(not errors and all(stages[k] for k in ("input_rejected", "scope_rejected", "terminal_rejected",
                                                 "page_rejected", "collection_withheld", "collection_delivered")))
    return dict(totals=totals, stages=stages)


if __name__ == "__main__":
    with TemporaryDirectory() as folder, launcher(True) as graph:
        store = pipeline.Objects(folder)
        with rendition.workers(1) as pool:
            staged = pool.submit(_stage, store).result()
        print(canonical(_probe(store, graph, *staged)).decode())
