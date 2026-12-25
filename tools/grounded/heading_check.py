"""R07/R08/R13/R17/R71. Printed headings across local and collection Search."""
from base64 import b64decode
from collections import Counter
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest.mock import patch

from neat import handlers, local_client
from neat.core import canonical, require
from tools.etl import collection_search, edition_reader, editions, pipeline
from tools.etl.collection_smoke import _reopen
from tools.etl.hybrid import native
from tools.indexed import normalized
from tools.indexed.__main__ import launcher
from tools.tablexy import collection as tables
from . import collection, collection_check, reader


BOOKS = (
    ("park", "r1", "v1", (
        ("E5", "definition", "E5: A map."),
        ("E6", "definition", "E6: The garden gate."),
        ("E7", "text", "The shuttle starts at noon."),
        ("S5", "definition", "S5: A ferry."),
        ("S6", "definition", "S6: A bridge."),
        ("S7", "text", "Walk to the lake."),
        ("board-a", "definition", "Please open S5: An exhibit."),
        ("board-b", "definition", "S6 please: A printed notice."),
        ("board-c", "definition", "text S7: A sign."),
        ("R5.2", "text", "Summer timetable."),
        ("L4", "text", "L4 - (See E5.)"),
        ("Q35-2", "text", "A supplement."))),
    ("lodge", "r2", "v2", (
        ("sign-a", "definition", "Please open E5: A sign."),
        ("sign-b", "definition", "E6 please: An exhibit."),
        ("sign-c", "definition", "text E7: A trail marker."),
        ("sign-d", "definition", "Look up text R5.2?: A display."))),
)
PIN = " in park r1 v1"
CROSS = ("Please open E5", "Show E6 please", "Please open text E7")
SAME = ("Please open S5", "Show S6 please", "Please open text S7")
PDF = {"r1": "b353cfb7d525aac48d49aae55a724c5cbed65382fc9f78673191add7f8708436",
       "r2": "4fa8574b558b8d05c59e3c8ec6422529abffab71470e60b61a7cbb616a747bdf"}


def _local(client, mid, pdf):
    """Use the same verified small test original through the direct REST adapter."""
    session = client._begin()
    bound = collection_search._bind(client.live, *session, mid).adapter
    ref = session[-1].members[mid].ref

    def original(who, requested):
        require(who == session[0] and requested == ref)
        session[1](mid)
        return ref, pdf

    adapter = normalized.Adapter(bound.engine, mid, bound.read, bound.verify, original, volume=True)
    return reader.enable(handlers.Runtime(None, "rig", client.live.engines[mid].driver, "local", "local",
                                          indexed=reader.Reader(adapter, "v1")))


def trial(store, graph):
    calls, errors, counts = [], [], Counter()
    lane = native.Native._lane

    def observe(engine, tx, name, value):
        calls.append((engine.head["edition"], name))
        return lane(engine, tx, name, value)

    def probe(query, *, actor="reader", direct=False, key=None, denied=False):
        calls.clear()
        with patch.object(native.Native, "_lane", observe):
            reply = (local_client.ask(rt, query) if direct else
                     clients[actor].search(dict(question=query)))
        route = "local" if direct else "collection"
        counts[route] += 1
        if not key:
            status = "withheld" if denied else "abstained"
            if reply != dict(status=status) or calls:
                roles = [r["role"] for r in reply.get("evidence", [])]
                errors.append([generation, route, query, reply["status"], roles, len(calls)])
            else:
                counts[status] += 1
            return
        require(set(calls) == {("r1", "fulltext"), ("r1", "vector")})
        row, = reply["evidence"]
        role = "navigation" if key in ("E7", "R5.2") else "support"
        expected = dict(truth["r1", key], role=role)
        if direct:
            require(reply["status"] in ("sources", "verified") and reply["candidates"] == [key])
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
        counts[role] += 1
        counts["pairs"] += 1
        return row.get("locator")

    # Change routing keys without changing either PDF or any printed heading.
    literal = tuple((doc, ed, version, tuple(
        (line.partition(": ")[0] if key.startswith(("board-", "sign-")) else key, kind, line)
        for key, kind, line in items)) for doc, ed, version, items in BOOKS)
    old = None
    for generation, books in enumerate((BOOKS, BOOKS[::-1], literal), 1):
        raw, seal, mids, originals, _, truth = collection_check._stage(store, books, PDF, ())
        pdf = originals["r1"]
        access = {mid: dict(read=["reader", "park-only", "lodge-only"],
                            source=["reader", "park-only" if ed == "r1" else "lodge-only"])
                  for ed, mid in mids.items()}
        live = editions.activate(store, graph, raw, sha256(raw).hexdigest(), seal, access,
                                 expected=generation-1, operator="reader")
        sessions = {u: edition_reader.Reader(live, lambda u=u: ("rig", u)) for u in access[mids["r1"]]["read"]}
        clients = {u: tables.enable(collection.enable(s), reviews={}) for u, s in sessions.items()}
        rt = _local(sessions["reader"], mids["r1"], pdf)
        for q in CROSS + ("Please look up text R5.2?",):
            probe(q)
        for q in SAME:
            probe(q)
            probe(q, direct=True)
        for q, k in zip(CROSS, ("E5", "E6", "E7"), strict=True):
            probe(q + PIN, key=k)
            probe(q, actor="park-only", key=k)
            probe(q, direct=True, key=k)
        probe("Please look up text R5.2" + PIN + "?", key="R5.2")
        probe("Please open text Q35-2")
        probe("Please open text L4")
        probe("Show figure E7")
        probe(CROSS[2] + PIN, actor="lodge-only", denied=True)
        current = probe(CROSS[2] + PIN, key="E7")
        for actor, loc in (("lodge-only", current), ("reader", old)):
            if loc:
                for span in (None, "bytes=17-40"):
                    reply = clients[actor].open(loc, span)
                    require(reply.status == 404 and next(reply.body, None) is None)
                    counts["denied"] += 1
        old = current
    if errors:
        raise ValueError(canonical(errors).decode())
    return dict(counts, generations=generation)


if __name__ == "__main__":
    with TemporaryDirectory() as folder, launcher(True) as graph:
        print(canonical(trial(pipeline.Objects(folder), graph)).decode())
