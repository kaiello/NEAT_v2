"""R07/R08/R15/R17/R71. Grounded lookup on a disposable three-original collection."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
from tempfile import TemporaryDirectory
from unittest.mock import patch

from neat import core
from neat.core import require
from tools.etl import edition_reader, editions, pipeline, source_blocks
from tools.etl.collection_smoke import _reopen
from tools.etl.hybrid import native
from tools.indexed.__main__ import launcher

# One reviewed line per physical page. Edition and key together identify a test case.
BOOKS = (
    ("atlas", "r1", "v1", (
        ("F7", "figure", "Figure F7: South shore."),
        ("L1", "definition", "L1: Red trail."),
        ("pass-a", "definition", "field pass: A card for campers."),
        ("kit", "definition", "tin: A box for storing seeds."),
        ("clock", "text", "Tours at the lodge start at noon on Fridays."))),
    ("atlas", "r2", "v2", (
        ("L1", "definition", "L1: Blue trail."),
        ("F7", "figure", "Figure F7: West ridge."),
        ("pouch", "definition", "map bag: A sack for carrying maps."),
        ("T3", "table", "Table T3: Trail fees."))),
    ("guide", "r3", "v3", (
        ("G2", "definition", "G2: See L1 in atlas r2 v2."),
        ("pass-b", "definition", "field pass: A tag for tents."),
        ("kit", "definition", "crate: A box for storing the seeds indoors."),
        ("clock", "text", "Tours at lodge start at dusk on Fridays."),
        ("stops", "text", "The tram stops at the east gate."))),
)

PDF = {
    "r1": "cd85a695f0cbf45edd315308e1091ec12acc5531cfe5e330c5125156337f586d",
    "r2": "45e66311cb90d9e6b181496038370bf4c14a5dd2b79220889750c62ed69aad42",
    "r3": "005a344dab32613a0ba4310f9e1d0a46335ad07b16e7d2c004f38afe6194a2d8",
}
OCCURRENCES = {
    ("r1", "F7"): "027c30818163ea8e1e1eb05a170df299f061486a86f0b524b1a58bfd14297281",
    ("r2", "F7"): "1edb9ab096825d778969ccdf968e82ad8b47e4dd1556c2c3e0a649d8e142008f",
    ("r2", "T3"): "32e578902e8a796cb033f1903faaacfcbd227a0d14a8975630d6acda3cb9fd15",
}
LINK = ("r3", "G2"), ("r2", "L1")
FOLLOW = "What does G2 refer to?"
INVERSE = "What do you call a sack used to carry maps?"
PIN = "Show figure F7 in atlas r2 v2?"


def _pdf(items):
    from reportlab.pdfgen.canvas import Canvas
    from tools.etl.scale_fixture import _plate

    buf = BytesIO()
    canvas = Canvas(buf, pagesize=(360, 408), invariant=1, pageCompression=1)
    for page, (_, kind, quote) in enumerate(items, 1):
        canvas.setFont("Helvetica", 11)
        canvas.drawString(40, 384, f"Page S-{page}")
        if kind in ("figure", "table"):
            _plate(canvas, page, quote)
        else:
            canvas.drawString(40, 358, quote)
        canvas.showPage()
    canvas.save()
    return buf.getvalue()


def _stage(store, books=BOOKS, pdfs=PDF, links=(LINK,)):
    members, receipts, originals, mids, pins, truth = [], {}, {}, {}, {}, {}
    for name, edition, version, items in books:
        pdf = originals[edition] = _pdf(items)
        require(sha256(pdf).hexdigest() == pdfs[edition])
        source = dict(key=f"sources/rig/{edition}/{name}.pdf", version=version, sha256=pdfs[edition])
        assets, transcript = [], sha256()
        for n, (key, kind, quote) in enumerate(items, 1):
            label, tag = f"S-{n}", (edition, key)
            transcript.update(core.canonical([n, label, "native", ["Page " + label, quote]]) + b"\n")
            pins[tag] = dict(document=name, edition=edition, version=version, key=key)
            part = dict(page=n, label=label, method="native", line=2, quote=quote,
                        role="caption" if tag in OCCURRENCES else "passage",
                        occurrence=OCCURRENCES.get(tag), region=None)
            assets.append(dict(key=key, kind=kind, parts=[part]))
        doc = dict(source=source, pages=len(items), assets=assets, transcript=transcript.hexdigest(), size=len(pdf))
        member = dict(schema="qualified/v3", scope="rig", edition=edition, documents={name: doc}, links=[])
        members.append(member)
        mid = mids[edition] = sha256(core.canonical(member)).hexdigest()
        receipts[mid] = source_blocks.freeze(store, source, len(pdf), (dict(source), BytesIO(pdf)))
        for a in assets:
            key, kind = a["key"], a["kind"]
            p, = a["parts"]
            aid = core.identify("asset", core.identify("qualified/v3", mid), name, key, kind)
            eid = core.identify("qualified-segment", aid, p)
            truth[edition, key] = dict(p, **pins[edition, key], kind=kind, id=eid, asset_id=aid,
                                       sha256=pdfs[edition], index=p["page"]-1, part_role=p["role"], role="support",
                                       quote_sha256=sha256(p["quote"].encode()).hexdigest())
    edges = [dict(source=pins[a], target=pins[b]) for a, b in links]
    raw = core.canonical(dict(schema="editions/v1", scope="rig", members=members, links=edges))
    seal = editions.stage(store, raw, sha256(raw).hexdigest(), receipts)
    return raw, seal, mids, originals, pins, truth


def _probe(store, graph, raw, seal, mids, originals, pins, truth):
    from .collection import enable

    counts = Counter()
    calls = []
    lane = native.Native._lane

    def measured(engine, tx, name, value):
        calls.append((engine.head["edition"], name))
        return lane(engine, tx, name, value)

    def activate(generation, peer):
        access = {mid: dict(read=["reader", "partial", peer, "limited"],
                            source=["reader", peer] + (["partial"] if ed != "r2" else []))
                  for ed, mid in mids.items()}
        return editions.activate(store, graph, raw, sha256(raw).hexdigest(), seal, access,
                                 expected=generation, operator="reader")

    def client(live, actor="reader"):
        return enable(edition_reader.Reader(live, lambda: ("rig", actor)))

    def deny(api, locator):
        reply = api.open(locator, "bytes=3-19")
        require(reply.status == 404 and next(reply.body, None) is None)
        counts["denied_opens"] += 1

    def ask(api, question, *tags, status="sources", screened=False):
        calls.clear()
        with patch.object(native.Native, "_lane", measured):
            result = api.ask(question)
        counts["questions"] += 1
        counts.update(name for _, name in calls)
        if screened:
            require(not calls)
            counts["before_ranking"] += 1
        if api.session()[1] == "partial":
            require(all(ed != "r2" for ed, _ in calls))
        if status == "ambiguous":
            gold = dict(status=status, clarification=True, options=[pins[t] for t in tags],
                        prompt="Please specify the document, edition, version and key.")
            require(dict(result, options=sorted(result["options"], key=core.canonical)) ==
                    dict(gold, options=sorted(gold["options"], key=core.canonical)))
        elif status != "sources":
            require(result == dict(status=status))
        else:
            require(tags and set(result) == {"status", "evidence"} and result["status"] == status)
            require({name for _, name in calls} == {"fulltext", "vector"})
            if question == PIN:
                require(all(ed == "r2" for ed, _ in calls))
            for row, tag in zip(result["evidence"], tags, strict=True):
                locator = row["locator"]
                require(row == dict(truth[tag], locator=locator) and locator.startswith(truth[tag]["id"]))
                _reopen(api, locator, originals[tag[0]])
                counts["readback_pairs"] += 1
        counts[status] += 1
        return [r["locator"] for r in result.get("evidence", [])]

    first = activate(0, "former")
    reader, former, partial = client(first), client(first, "former"), client(first, "partial")
    ask(reader, "Find figure F7?", ("r1", "F7"), ("r2", "F7"), status="ambiguous")
    ask(reader, "What is field pass?", ("r1", "pass-a"), ("r3", "pass-b"), status="ambiguous")
    ask(reader, PIN, ("r2", "F7"))
    ask(reader, "Open table T3?", ("r2", "T3"))
    ask(reader, "Where does the tram stop?", ("r3", "stops"))
    old, = ask(former, INVERSE, ("r2", "pouch"))
    linked = ask(reader, FOLLOW, *LINK)
    for question in ("What do you call a box used to store seeds?", "When do tours at the lodge start on Fridays?",
                     "Open figure F7 in guide r3 v3?", "Show figure F7 in atlas r1 v2?",
                     "What does L1 refer to?", "Show figure F8?"):
        ask(reader, question, status="abstained")
    for question in ("Explain figure F7", "Show the entry in table T3", "Find the difference between 20 and 4",
                     "Open figure F7 and show the value in table T3"):
        ask(reader, question, status="abstained", screened=True)
    ask(client(first, "limited"), INVERSE, status="withheld", screened=True)
    ask(partial, PIN, status="withheld", screened=True)
    ask(partial, FOLLOW, status="withheld")
    deny(partial, linked[1])
    second = activate(1, "next")
    require(second.head["generation"] == 2 and first.head["build"] == second.head["build"])
    revoked, retained = client(second, "former"), client(second)
    for api in (former, revoked, reader):
        ask(api, INVERSE, status="withheld", screened=True)
    deny(former, old)
    deny(revoked, old)
    for locator in linked:
        deny(retained, locator)
    ask(client(second, "next"), INVERSE, ("r2", "pouch"))
    ask(retained, FOLLOW, *LINK)
    return dict(counts, originals=len(originals), anchors=len(truth), rotations=1)


def trial():
    from tools.indexed import rendition

    with TemporaryDirectory() as folder, launcher(True) as graph:
        store = pipeline.Objects(folder)
        with rendition.workers(1) as pool:
            staged = pool.submit(_stage, store).result()
        return _probe(store, graph, *staged)


if __name__ == "__main__":
    print(core.canonical(trial()).decode())
