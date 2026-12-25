"""R07/R08/R13/R17/R71. Exact address punctuation on synthetic active originals."""
from base64 import b64decode
from collections import Counter
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest.mock import patch

from neat import local_client
from neat.core import canonical, require
from tools.etl import edition_reader, editions, pipeline
from tools.etl.collection_smoke import _reopen
from tools.etl.hybrid import native
from tools.indexed.__main__ import launcher
from tools.tablexy import collection as tables
from . import collection, collection_check, heading_check


BOOKS = (
    ("park", "r1", "v1", (
        ("R5.2", "text", "The path to the pond."),
        ("P5", "text", "A ferry timetable."),
        ("T5", "text", "The garden opens at noon."),
        ("notice", "definition", "T5?: A display."),
        ("L8", "text", "See T5."),
        ("Q35-2", "text", "An appendix."))),
    ("lodge", "r2", "v2", (
        ("sign", "definition", "R5.2?: A trail marker."),
        ("P5?", "text", "A boat club."))),
)
PDF = {"r1": "ae972d144e2b64a701860487b250edaa900bb60017034576664e49210c95e321",
       "r2": "8f59a94a526dbf6fc195bd2fc3dc2cc834cb6b426603a1c401ca754fb3c97a43"}


def trial(store, graph):
    raw, seal, mids, originals, _, truth = collection_check._stage(store, BOOKS, PDF, ())
    grants = {mid: dict(read=["reader", "park-only", "lodge-only"],
                        source=["reader", "park-only" if ed == "r1" else "lodge-only"])
              for ed, mid in mids.items()}
    live = editions.activate(store, graph, raw, sha256(raw).hexdigest(), seal, grants,
                             expected=0, operator="reader")
    sessions = {u: edition_reader.Reader(live, lambda u=u: ("rig", u)) for u in grants[mids["r1"]]["read"]}
    clients = {u: tables.enable(collection.enable(s), reviews={}) for u, s in sessions.items()}
    pdf = originals["r1"]
    rt = heading_check._local(sessions["reader"], mids["r1"], pdf)
    calls, errors, counts = [], [], Counter()
    lane = native.Native._lane

    def observe(engine, tx, name, value):
        calls.append((engine.head["edition"], name))
        return lane(engine, tx, name, value)

    def probe(query, *, direct=False, key=None, actor="reader"):
        calls.clear()
        with patch.object(native.Native, "_lane", observe):
            reply = local_client.ask(rt, query) if direct else clients[actor].search(dict(question=query))
        route = "local" if direct else "collection"
        counts[route] += 1
        if not key:
            status = "withheld" if actor == "lodge-only" else "abstained"
            if reply != dict(status=status) or calls:
                errors.append([route, query, reply["status"], [r["role"] for r in reply.get("evidence", [])],
                               len(calls)])
            else:
                counts[status] += 1
            return
        require(set(calls) == {("r1", "fulltext"), ("r1", "vector")})
        row, = reply["evidence"]
        expected = dict(truth["r1", key], role="navigation")
        if direct:
            require(reply["status"] == "verified" and reply["candidates"] == [key])
            require(all(row[k] == expected[k] for k in ("id", "asset_id", "role", "page", "quote")))
            full = local_client.open_source(rt, row["link"])
            span = local_client.open_source(rt, row["link"], "bytes=17-40")
            require(full["statusCode"] == 200 and b64decode(full["body"], validate=True) == pdf)
            require(span["statusCode"] == 206 and b64decode(span["body"], validate=True) == pdf[17:41])
        else:
            locator = row["locator"]
            require(locator.startswith(expected["id"]) and
                    reply == dict(status="sources", evidence=[dict(expected, locator=locator)]))
            _reopen(clients[actor], locator, pdf)
            for span in (None, "bytes=17-40"):
                denied = clients["lodge-only"].open(locator, span)
                require(denied.status == 404 and next(denied.body, None) is None)
                counts["denied"] += 1
        counts["pairs"] += 1

    for verb in ("Look up", "Open", "Find", "Show"):
        for key, direct in (("R5.2", False), ("P5", False), ("T5", False), ("T5", True)):
            for prefix in ("", "text "):
                command = f"{verb} {prefix}{key}"
                for q in (command + "?", "Please " + command + "?", command + ", please?"):
                    probe(q, direct=direct)
    pin = heading_check.PIN
    for key in ("R5.2", "P5"):
        command = "Look up text " + key
        probe(command + pin + "?", key=key)
        probe(command + "?", key=key, actor="park-only")
        probe(command + "?", key=key, direct=True)
        probe(command + pin + "?", actor="lodge-only")
    probe("Find text T5" + pin, key="T5")
    probe("Find text T5", direct=True, key="T5")
    for q in ("Find text T5" + pin + "?", "Find text T5" + pin + ", please?", "Open text L8?",
              "Show figure T5?", "Find text Q35-2?", "Open text P5 in park r1 v2?"):
        probe(q)
    if errors:
        raise ValueError(canonical(errors).decode())
    return dict(counts)


if __name__ == "__main__":
    with TemporaryDirectory() as folder, launcher(True) as graph:
        print(canonical(trial(pipeline.Objects(folder), graph)).decode())
