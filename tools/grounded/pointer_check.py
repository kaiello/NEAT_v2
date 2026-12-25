"""R07/R08/R13/R17. A See instruction is never a terminal collection witness."""
from collections import Counter
from hashlib import sha256
from tempfile import TemporaryDirectory

from neat import core
from neat.core import require
from tools.etl import edition_reader, editions, pipeline
from tools.etl.collection_smoke import _reopen
from tools.indexed.__main__ import launcher
from . import collection, collection_check


BOOKS = (
    ("guide", "e3", "v3", (
        ("P8", "definition", "P8. See J2 in catalog e2 v2."),
        ("K2", "definition", "K2: See Z3 in catalog e2 v2."),
        ("N7", "definition", "N7: See J2 in catalog e2 v2."),
        ("B4", "definition", "B4. Seed trays."))),
    ("catalog", "e2", "v2", (
        ("J2", "definition", "J2. Seed packets."),
        ("Z3", "definition", "Z3: See A9 in catalog e1 v1."))),
)
LINKS = ((("e3", "K2"), ("e2", "Z3")), (("e3", "N7"), ("e2", "J2")))
PDF = {"e3": "a78e3f74adf48fc5f5722ad84575f1b324e4a1e8b1159b666bbc1d27780c71f1",
       "e2": "61eb35f25e9d538defa6abc992a35019f47f90a48f5b4409b12917172ae10d3f"}


def _probe(store, graph, raw, seal, mids, originals, pins, truth):
    grants = {mid: dict(read=["reader", "partial"], source=["reader", "partial"] if ed == "e3" else ["reader"])
              for ed, mid in mids.items()}
    live = editions.activate(store, graph, raw, sha256(raw).hexdigest(), seal, grants, expected=0, operator="reader")
    return {mode: _questions(live, bind, originals, truth) for mode, bind in
            (("grounded", collection.enable), ("local", lambda api: api))}


def _questions(live, bind, originals, truth):
    reader = bind(edition_reader.Reader(live, lambda: ("rig", "reader")))
    partial = bind(edition_reader.Reader(live, lambda: ("rig", "partial")))
    counts, failures = Counter(), []

    def ask(api, question, status, *tags):
        result = api.ask(question)
        rows = result.get("evidence", [])
        for row in rows:  # Check even unexpected evidence when reproducing a failed run.
            tag = row["edition"], row["key"]
            locator = row["locator"]
            require(row == dict(truth[tag], locator=locator) and locator.startswith(truth[tag]["id"]))
            _reopen(api, locator, originals[tag[0]])
            counts["readback_pairs"] += 1
        actual = [(row["edition"], row["key"]) for row in rows]
        if (result["status"] != status or actual != list(tags)
                or set(result) != ({"status", "evidence"} if tags else {"status"})):
            failures.append((counts["questions"] + 1, result["status"], actual))
        counts.update([result["status"], "questions"])
        return rows

    follow = "What does K2 refer to?"
    valid = "What does N7 refer to?"
    ask(partial, "What is P8?", "abstained")
    ask(reader, follow, "abstained")
    ask(reader, "Show P8", "abstained")
    ask(reader, "What does P8 refer to?", "abstained")
    ask(reader, "What is Z3?", "abstained")
    ask(partial, follow, "withheld")
    ask(partial, valid, "withheld")
    ask(partial, "What is J2 in catalog e2 v2?", "withheld")
    ask(reader, "What is N7?", "abstained")
    ask(partial, "Show N7", "withheld")
    ask(partial, "What is B4?", "sources", ("e3", "B4"))
    ask(reader, "What is J2?", "sources", ("e2", "J2"))
    linked = ask(reader, valid, "sources", *LINKS[1])
    if linked:
        for span in (None, "bytes=17-40"):
            reply = partial.open(linked[-1]["locator"], span)
            require(reply.status == 404 and next(reply.body, None) is None)
            counts["denied_opens"] += 1
    if failures:
        raise ValueError(core.canonical(failures).decode())
    return dict(counts)


def trial():
    from tools.indexed import rendition

    with TemporaryDirectory() as folder, launcher(True) as graph:
        store = pipeline.Objects(folder)
        with rendition.workers(1) as pool:
            staged = pool.submit(collection_check._stage, store, BOOKS, PDF, LINKS).result()
        return _probe(store, graph, *staged)


if __name__ == "__main__":
    print(core.canonical(trial()).decode())
