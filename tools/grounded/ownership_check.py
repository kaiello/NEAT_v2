"""R07/R08/R13/R17/R71. Competing catalog literals across synthetic active members."""
from collections import Counter
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest.mock import patch

from neat.core import canonical, require
from tools.etl import edition_reader, editions, pipeline
from tools.etl.collection_smoke import _reopen
from tools.etl.hybrid import native
from tools.indexed.__main__ import launcher
from tools.tablexy import collection as tables
from . import collection, collection_check


PARK = ("park", "r1", "v1", (
    ("P3", "text", "The park opens in spring."),
    ("R5.2", "text", "Summer shuttle schedule."),
    ("K2", "text", "Bring a map."),
    ("page-4-line-2", "text", "Kayak rentals open in June."),
    ("P8", "text", "The footpath is open."),
    ("B9", "text", "The pier is open."),
    ("J6", "text", "Meet at the ferry."),
    ("G1", "text", "Visit the pond."),
    ("text G1", "definition", "text G1: A picnic sign."),
    ("E4", "text", "Bring water."),
    ("text E4", "text", "Bring a sun hat."),
    ("L6", "text", "L6 - (See P3.)"),
    ("Q35-2", "text", "A seasonal guide.")))
CAMP = ("camp", "r2", "v2", (
    ("text P3", "definition", "text P3: A camp sign."),
    ("text R5.2", "definition", "text R5.2: A printed map."),
    ("text K2", "text", "Visit the camp store."),
    ("text page-4-line-2", "text", "The campsite closes in May."),
    ("Show text P8", "definition", "Show text P8: A trail marker."),
    ("text B9?", "text", "The camp pier closes in winter."),
    ("J6", "text", "Meet at the lodge.")))
PDF = {"r1": "7ab1f0438b4ddca636832cc8e1e55fe104d253c02d3771c38c419667c69ad8d2",
       "r2": "aee3654c924a0ad2b390af17c16ce731729fa5164b617879aa4af2985a9500b9"}
PIN = " in park r1 v1"
REQUEST = "Show text P3"
COLLISIONS = (REQUEST, "Open text P3", "Look up text P3", "Find text P3", "Open text R5.2",
              "Show text K2", "Show text page-4-line-2", "Show text P8", "Show text B9?",
              "ShOw   TeXT   p3", "Show text G1", "Open text E4")


def trial(store, graph):
    totals, errors = Counter(), []
    calls = []
    lane = native.Native._lane

    def observe(engine, tx, name, value):
        calls.append((engine.head["edition"], name))
        return lane(engine, tx, name, value)

    def issue(staged, generation):
        raw, seal, mids = staged[:3]
        grants = {}
        for ed, mid in mids.items():
            both = ["reader"] + (["former"] if generation == 1 else [])
            grants[mid] = dict(read=both + ["park-only", "camp-only"],
                               source=both + ["park-only" if ed == "r1" else "camp-only"])
        return editions.activate(store, graph, raw, sha256(raw).hexdigest(), seal, grants,
                                 expected=generation-1, operator="reader")

    def client(active, user="reader"):
        return tables.enable(collection.enable(edition_reader.Reader(active, lambda: ("rig", user))), reviews={})

    def ask(api, query, status="abstained", key=None, *, before_rank=False):
        calls.clear()
        with patch.object(native.Native, "_lane", observe):
            result = api.search(dict(question=query))
        totals.update(["requests", result["status"]])
        if result["status"] != status or before_rank and calls:
            errors.append((totals["requests"], result["status"], len(calls)))
            return None
        if before_rank:
            totals["before_rank"] += 1
        if status == "ambiguous":
            options = [pins[ed, "J6"] for ed in ("r1", "r2")]
            require(dict(result, options=sorted(result["options"], key=canonical)) == dict(
                status=status, clarification=True, prompt="Please specify the document, edition, version and key.",
                options=sorted(options, key=canonical)))
            require({ed for ed, _ in calls} == {"r1", "r2"})
        elif not key:
            require(result == dict(status=status))
        else:
            require(set(calls) == {("r1", "fulltext"), ("r1", "vector")})
            row, = result["evidence"]
            locator = row["locator"]
            require(set(result) == {"status", "evidence"} and locator.startswith(row["id"])
                    and row == dict(truth["r1", key], role="navigation", locator=locator))
            _reopen(api, locator, originals["r1"])
            totals["pairs"] += 1
            return locator

    def deny(api, locator):
        for span in (None, "bytes=17-40"):
            reply = api.open(locator, span)
            require(reply.status == 404 and next(reply.body, None) is None)
            totals["denied"] += 1

    def compare(api):
        for query in COLLISIONS:
            ask(api, query, before_rank=True)
        ask(api, "Show text J6", "ambiguous")
        ask(api, REQUEST + PIN, "sources", "P3")

    staged = collection_check._stage(store, (PARK, CAMP), PDF, ())
    originals, pins, truth = staged[3:]
    first = issue(staged, 1)
    reader, partial, denied = client(first), client(first, "park-only"), client(first, "camp-only")
    compare(reader)
    if errors:
        raise ValueError(canonical(errors).decode())
    ask(reader, "Find text R5.2" + PIN, "sources", "R5.2")
    ask(reader, "Open text page-4-line-2" + PIN, "sources", "page-4-line-2")
    ask(partial, REQUEST, "sources", "P3")
    ask(partial, "Find text K2", "sources", "K2")
    ask(denied, REQUEST + PIN, "withheld", before_rank=True)
    for query in ("Open text Q35-2", "Find text L6", REQUEST + " in camp r2 v2",
                  REQUEST + " in park r1 v2", "Show figure P3"):
        ask(reader, query, before_rank=True)
    old = ask(client(first, "former"), REQUEST + PIN, "sources", "P3")
    deny(denied, old)
    second = issue(staged, 2)
    current = client(second)
    deny(client(second, "former"), old)
    ask(client(second, "former"), REQUEST + PIN, "withheld", before_rank=True)
    ask(reader, REQUEST + PIN, "withheld", before_rank=True)
    ask(current, REQUEST, before_rank=True)
    previous = ask(current, REQUEST + PIN, "sources", "P3")

    reversed_books = client(issue(collection_check._stage(store, (CAMP, PARK), PDF, ()), 3))
    compare(reversed_books)
    deny(reversed_books, previous)
    prior = ask(reversed_books, REQUEST + PIN, "sources", "P3")
    reduced = client(issue(collection_check._stage(store, (PARK,), PDF, ()), 4))
    ask(reversed_books, REQUEST + PIN, "withheld", before_rank=True)
    deny(reversed_books, prior)
    deny(reduced, prior)
    fresh = ask(reduced, REQUEST, "sources", "P3")
    require(not errors and fresh != prior)
    return dict(totals, generations=4)


if __name__ == "__main__":
    with TemporaryDirectory() as folder, launcher(True) as graph:
        print(canonical(trial(pipeline.Objects(folder), graph)).decode())
