"""R07/R08/R13/R17/R71. Paired polite navigation through local Search and Source."""
from collections import Counter
from hashlib import sha256
from tempfile import TemporaryDirectory

from neat.core import canonical, require
from tools.etl import editions, pipeline
from tools.etl.collection_smoke import _reopen
from tools.indexed.__main__ import launcher
from . import collection_check, prefix_check


BOOKS = (
    ("trail", "r1", "v1", (
        ("text-Z8", "text", "Spring walks start at the pier."),
        ("R5.2", "text", "Summer excursions leave at noon."),
        ("page-3-line-2", "text", "Bring a jacket."),
        ("J6", "text", "Meet at the ferry."),
        ("P3", "text", "Follow the path."),
        ("N5", "text", "Walk to the lake."),
        ("B9", "text", "The pier is open."),
        ("K4", "text", "Maps are available."),
        ("M7", "text", "Picnic area."),
        ("M7 please", "definition", "M7 please: A printed sign."),
        ("L6", "text", "L6 - (See P3.)"),
        ("Q35-2", "text", "An appendix."))),
    ("bay", "r2", "v2", (
        ("J6", "text", "Meet at the lodge."),
        ("Please open P3", "definition", "Please open P3: A trail sign."),
        ("N5 please", "text", "Visit the garden."),
        ("text B9?", "text", "The pier is closed."),
        ("Open text K4", "definition", "Open text K4: A map stand."))),
    ("hill", "r3", "v3", (("H7", "definition", "H7: A map."),)),
    ("pond", "r4", "v4", (
        ("Please open H7", "text", "A lakeside guide."),
        ("H7 please", "text", "A different index."))),
)
PIN = " in trail r1 v1"
BAY = " in bay r2 v2"
PDF = {"r1": "6c7f87f198df3c74224023deefa7c9e3c48cf8093166b2e8f0c953a8e6c1b61b",
       "r2": "de329620c8d926e7ada3f5c5ee63479fe427794ab9a038403daecb02ffedbc18",
       "r3": "fba3183102a9ab01ee9b8fb2b753498cd250f51cf970a74d822a957b465a7bd9",
       "r4": "2fca8e6596f9d960d6e85f68385f39ce1468de6e319cbd4bb8a433fda8bf28c5"}


def trial(store, graph):
    totals, stages, errors = Counter(), Counter(), []
    staged = collection_check._stage(store, BOOKS, PDF, ())
    raw, seal, mids, _, pins, truth = staged
    reader, partial, originals = prefix_check._clients(store, graph, staged, stages, spans=False)

    def ask(api, question, status="abstained", key="", ed="r1"):
        before = stages["nominations"]
        reply = api.search(dict(question=question))
        totals.update(["requests", reply["status"]])
        ranked = stages["nominations"] > before
        if reply["status"] != status or ranked != (status in ("sources", "ambiguous")):
            errors.append((totals["requests"], reply["status"], status, ranked))
            return None
        if status == "ambiguous":
            expected = [pins[e, "J6"] for e in ("r1", "r2")]
            require(dict(reply, options=sorted(reply["options"], key=canonical)) == dict(
                status=status, clarification=True, prompt="Please specify the document, edition, version and key.",
                options=sorted(expected, key=canonical)))
        elif key:
            row, = reply["evidence"]
            locator = row["locator"]
            require(locator.startswith(row["id"]) and reply == dict(
                status=status, evidence=[dict(truth[ed, key], locator=locator, role="navigation")]))
            _reopen(api, locator, originals[ed])
            totals["pairs"] += 1
            return locator
        else:
            require(reply == dict(status=status))

    def deny(locator):
        for span in (None, "bytes=17-40"):
            reply = partial.open(locator, span)
            require(reply.status == 404 and next(reply.body, None) is None)
            totals["denied"] += 1

    for command, key in (("Open text-Z8", "text-Z8"), ("Show text R5.2", "R5.2"),
                         ("Look up text page-3-line-2", "page-3-line-2"), ("Find text-Z8", "text-Z8")):
        original = ask(reader, command, "sources", key)
        for question in ("Please " + command.lower(), command + " please", command + ", please?"):
            result = ask(reader, question, "sources", key)
            if result:
                require(result == original)

    for question in ("Please open P3", "Open text N5 please?", "Please show text B9?",
                     "Please open text K4", "Open M7 please", "Please open Q35-2",
                     "Open text Q35-2 please", "Please open L6", "Please open figure text-Z8",
                     "Open text-Z8 value please", "Please open Z8", "Open text-Z8 in trail r1 v2 please"):
        ask(reader, question)
    for question in ("Please open J6", "Show text J6 please"):
        ask(reader, question, "ambiguous")
    ask(reader, "Please open P3" + PIN, "sources", "P3")
    ask(reader, "Show text J6 please" + PIN, "sources", "J6")
    ask(reader, "Show text J6" + PIN + ", please?", "sources", "J6")
    other = ask(reader, "Please open J6" + BAY, "sources", "J6", "r2")
    ask(partial, "Please open J6" + BAY, "withheld")
    if other:
        deny(other)
    previous = ask(partial, "Please open P3", "sources", "P3")
    ask(partial, "Open text N5 please?", "sources", "N5")
    ask(reader, "Please open H7")
    ask(reader, "Show H7 please")
    if errors:
        raise ValueError(canonical(errors).decode())

    access = {mid: dict(read=["reader", "partial"], source=["reader"]) for mid in mids.values()}
    editions.activate(store, graph, raw, sha256(raw).hexdigest(), seal, access, expected=1, operator="reader")
    ask(partial, "Please open P3", "withheld")
    deny(previous)
    require(not errors)
    return dict(totals)


if __name__ == "__main__":
    with TemporaryDirectory() as folder, launcher(True) as graph:
        print(canonical(trial(pipeline.Objects(folder), graph)).decode())
