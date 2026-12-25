"""R07/R08/R13/R17. Independent direct and linked queries over two synthetic originals."""
from collections import Counter
from hashlib import sha256
from tempfile import TemporaryDirectory

from neat import core
from neat.core import require
from tools.etl import edition_reader, editions, pipeline
from tools.etl.collection_smoke import _reopen
from tools.indexed import rendition
from tools.indexed.__main__ import launcher
from . import collection, collection_check


BOOKS = (
    ("index", "s1", "v7", (
        ("D2", "definition", "D2: (See J4 in plants s2 v8.)"),
        ("D3", "definition", "D3: (Seed trays.)"),
        ("D5", "definition", "D5: See J5 in plants s2 v8."),
        ("D6", "definition", "D6: See J4 in plants s2 v8."),
        ("D7", "definition", "D7. [sEe J4 in plants s2 v8.]"))),
    ("plants", "s2", "v8", (
        ("J4", "definition", "J4. (Seed packets.)"),
        ("J5", "definition", "J5. (See D3 in index s1 v7.)"),
        ("J6", "definition", 'J6: "SEE D3 in index s1 v7."'))),
)
LINKS = ((("s1", "D5"), ("s2", "J5")), (("s1", "D6"), ("s2", "J4")))
PDF = {"s1": "974002ef41b58d9500c941622f9c890db2a35decd1372f730d7a46e6dd652015",
       "s2": "4b5383cb2cea1f52efeb91f66911fe61b3200346d9917d1943e11e9e2ac782a0"}


def _probe(store, graph, raw, seal, mids, originals, pins, truth):
    grants = {mid: dict(read=["reader", "s1", "s2"], source=["reader", ed]) for ed, mid in mids.items()}
    live = editions.activate(store, graph, raw, sha256(raw).hexdigest(), seal, grants, expected=0, operator="reader")
    results, errors = {}, []
    for route, bind in (("grounded", collection.enable), ("local", lambda api: api)):
        counts = Counter()
        clients = {u: bind(edition_reader.Reader(live, lambda u=u: ("rig", u))) for u in ("reader", "s1", "s2")}

        def ask(user, question, status="abstained", *expected):
            api = clients[user]
            reply = api.ask(question)
            counts.update(["questions", reply["status"]])
            rows = reply.get("evidence", [])
            for row in rows:  # Verify even unexpected claims on the baseline.
                edition = row["edition"]
                locator = row["locator"]
                gold = truth[edition, row["key"]]
                require(row == dict(gold, locator=locator) and locator.startswith(gold["id"]))
                _reopen(api, locator, originals[edition])
                counts["pairs"] += 1
            actual = [(row["edition"], row["key"]) for row in rows]
            if (reply["status"] != status or actual != list(expected)
                    or set(reply) != ({"status", "evidence"} if expected else {"status"})):
                errors.append((route, counts["questions"], reply["status"], actual))
            return rows

        for user in ("reader", "s1"):
            ask(user, "What is D2?")
        for user in ("reader", "s2"):
            ask(user, "What is J5?")
        ask("reader", "What does D5 refer to?")
        ask("s1", "Show D7")
        ask("s2", "Show J6")
        ask("reader", "What does D2 refer to?")
        ask("reader", "What does J5 refer to?")
        ask("reader", "What does D5 refer to in index s1 v8?")
        ask("s1", "What does D5 refer to?", "withheld")
        ask("s1", "What does D6 refer to?", "withheld")
        ask("s2", "What is D3 in index s1 v7?", "withheld")
        ask("s1", "What is D3?", "sources", ("s1", "D3"))
        ask("s2", "What is J4?", "sources", ("s2", "J4"))
        origin, target = ask("reader", "What does D6 refer to?", "sources", *LINKS[1])
        for user, row in (("s1", target), ("s2", origin)):
            for span in (None, "bytes=17-40"):
                denied = clients[user].open(row["locator"], span)
                require(denied.status == 404 and next(denied.body, None) is None)
                counts["denied"] += 1
        results[route] = dict(counts)
    if errors:
        raise ValueError(core.canonical(errors).decode())
    return results


def trial():
    with TemporaryDirectory() as folder, launcher(True) as graph:
        store = pipeline.Objects(folder)
        with rendition.workers(1) as pool:
            staged = pool.submit(collection_check._stage, store, BOOKS, PDF, LINKS).result()
        return _probe(store, graph, *staged)


if __name__ == "__main__":
    print(core.canonical(trial()).decode())
