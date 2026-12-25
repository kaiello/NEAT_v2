"""R07/R08/R13/R17/R71. Prefix parity on native spans and an exact dotted catalog."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
from tempfile import TemporaryDirectory

from neat.core import canonical, require
from tools.etl import edition_fixture, edition_reader, editions, local_spans, pipeline, source_blocks
from tools.etl.collection_smoke import _reopen
from tools.indexed.__main__ import launcher
from tools.tablexy import collection as tables
from . import collection, collection_check


LINES = {
    "r1": ("The blue ferry serves the island.", "Kayaks leave after breakfast."),
    "r2": ("The yellow ferry serves the harbor.",),
}
BOOKS = (("ledger", "r3", "rev-3", (
    ("R5.2", "text", "Seed catalog for spring."),
    ("R5.3", "text", "R5.3 - (See R5.2.)"),
    ("Q35-2", "text", "A catalog supplement."),
    ("R6.2", "definition", "R6.2: A garden map."),
    ("index_K8", "text", "A guide to boat rentals."))),)
PDF = {"r1": "b3cfc83cb66b9fc7332cccea8a78113685a4ebe048195169432a930953aaca4f",
       "r2": "c32e154d3e0ac0c8347cdecb1e95d2a878e3d786586e1344538358815c190d17",
       "r3": "ecd07960a7567a9925174cc2197ed610ede02c599c9b534baa907b0c82a8177c"}
PIN = " in atlas r1 rev-1"
KEY = "page-1-line-2"


def _digest(raw):
    return sha256(raw).hexdigest()


def _native(store):
    members, receipts, originals, mids = [], {}, {}, {}
    for ed, lines in LINES.items():
        sheets = [[f"Page {n}", line] for n, line in enumerate(lines, 1)]
        pdf = originals[ed] = edition_fixture._pdf(sheets, 0)
        require(_digest(pdf) == PDF[ed])
        ref = dict(key=f"sources/rig/{ed}/atlas.pdf", version="rev-" + ed[1], sha256=PDF[ed])
        item = local_spans.project(pdf, ref, len(lines), edition=ed)
        members.append(item)
        mid = mids[ed] = _digest(canonical(item))
        receipts[mid] = source_blocks.freeze(store, ref, len(pdf), (dict(ref), BytesIO(pdf)))
    raw = canonical(dict(schema="editions/spans-v1", scope="rig", members=members, links=[], discovery=[]))
    seal = editions.stage(store, raw, _digest(raw), receipts, local_pages=True)
    return raw, seal, mids, originals


def _clients(store, graph, staged, stages, *, spans):
    raw, seal, mids, originals = staged[:4]
    grants = {mid: dict(read=["reader", "partial"], source=["reader", "partial"] if ed == "r1" else ["reader"])
              for ed, mid in mids.items()}
    live = editions.activate(store, graph, raw, _digest(raw), seal, grants, expected=0,
                             operator="reader", local_pages=spans)

    def bind(user):
        client = edition_reader.Reader(live, lambda: ("rig", user))
        return tables.enable(collection.enable(client, counts=stages), reviews={})

    return bind("reader"), bind("partial"), originals


def trial(graph):
    totals, stages, errors = Counter(), Counter(), []

    def search(client, q, status):
        reply = client.search(dict(question=q))
        totals.update(["requests", reply["status"]])
        if reply["status"] != status:
            errors.append((totals["requests"], reply["status"], status))
            return None
        if status in ("abstained", "withheld"):
            require(reply == dict(status=status))
        return reply

    def pair(command, target, status="sources"):
        replies = []
        for prefix in ("", "text "):
            before = stages["nominations"]
            result = search(reader, command + " " + prefix + target, status)
            if result is None:
                continue
            require(stages["nominations"] > before)
            if status == "ambiguous":
                pins = [dict(document="atlas", edition=ed, version="rev-" + ed[1], key=KEY) for ed in LINES]
                require(dict(result, options=sorted(result["options"], key=canonical)) == dict(
                    status=status, clarification=True, prompt="Please specify the document, edition, version and key.",
                    options=sorted(pins, key=canonical)))
            else:
                row, = result["evidence"]
                key = target.split()[0]
                ed = "r1" if key.startswith("page-") else "r3"
                if ed == "r1":
                    page = 1 if key == KEY else 2
                    require((row["document"], row["version"], row["page"], row["index"], row["label"], row["line"],
                             row["binding"]["kind"], row["quote"]) ==
                            ("atlas", "rev-1", page, page-1, str(page), 2, "native", LINES[ed][page-1]))
                else:
                    require(row == dict(truth[ed, key], role="navigation", locator=row["locator"]))
                require(set(result) == {"status", "evidence"} and row["locator"].startswith(row["id"])
                        and (row["key"], row["edition"], row["sha256"], row["kind"], row["role"], row["part_role"])
                        == (key, ed, PDF[ed], "text", "navigation", "passage"))
                _reopen(reader, row["locator"], originals[ed])
                totals["readback_pairs"] += 1
            replies.append(result)
        if len(replies) == 2:
            require(replies[0] == replies[1])
            totals["prefix_pairs"] += 1
        return replies[0] if replies else None

    with TemporaryDirectory() as folder:
        store = pipeline.Objects(folder)
        reader, partial, originals = _clients(store, graph, _native(store), stages, spans=True)
        for verb in ("Open", "Show", "Find", "Look up"):
            pair(verb, KEY + PIN)
        pair("Show", KEY, "ambiguous")
        pair("Open", "page-2-line-2" + PIN)
        for q in ("Show figure " + KEY, "Show text page-1-line-20", "Open text " + KEY + " extra",
                  "Open text " + KEY + " in atlas r1 rev-2", "Open text page 1 line 2"):
            search(reader, q, "abstained")
        for suffix in ("", " in atlas r2 rev-2"):
            search(partial, "Open text " + KEY + suffix, "withheld")

    with TemporaryDirectory() as folder:
        store = pipeline.Objects(folder)
        staged = collection_check._stage(store, BOOKS, PDF, ())
        truth = staged[-1]
        reader, partial, originals = _clients(store, graph, staged, stages, spans=False)
        result = pair("Open", "R5.2")
        for q in ("Open text R5", "Open text R5.3", "Show text R6.2", "Show table R5.2",
                  "Open text R5.2 R5.2", "Open text R5.2 and R5.3"):
            search(reader, q, "abstained")
        before = stages["nominations"]
        for q in ("Open Q35-2", "Open text Q35-2"):
            search(reader, q, "abstained")
        require(stages["nominations"] == before)
        search(partial, "Open text R5.2", "withheld")
        if result:
            for span in (None, "bytes=17-40"):
                reply = partial.open(result["evidence"][0]["locator"], span)
                require(reply.status == 404 and next(reply.body, None) is None)
                totals["denied"] += 1
        if errors:
            raise ValueError(canonical(errors).decode())
        pair("Find", "index_K8 in ledger r3 rev-3")
        require(not errors and totals["prefix_pairs"] == 8)
    return dict(totals)


if __name__ == "__main__":
    with launcher(True) as graph:
        print(canonical(trial(graph)).decode())
