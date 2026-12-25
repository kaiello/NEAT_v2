"""R02/R07/R08/R71. A complete-sounding sentence can still be a split fragment."""
from io import BytesIO
from tempfile import TemporaryDirectory

from neat.core import canonical, require
from tools.etl import edition_reader, editions, embeddings, local_spans, pipeline, source_blocks
from tools.etl.collection_smoke import _reopen
from .collection import enable


def _trial(store, graph):
    from reportlab.pdfgen.canvas import Canvas
    from tools.etl.test_local_pages import digest, source

    fragment = "The tram stops at the east gate."
    intact = "B4: Seed trays."
    buf = BytesIO()
    writer = Canvas(buf, pagesize=(360, 720), invariant=1)
    lines = [f"Trail marker {n}." for n in range(1, 33)]
    for page, sheet in enumerate([lines + [fragment], [intact]], 1):
        writer.setFont("Helvetica", 10)
        for i, line in enumerate([f"Page {page}", *sheet]):
            writer.drawString(20, 695-19*i, line)
        writer.showPage()
    writer.save()
    pdf = buf.getvalue()
    ref = source(pdf)
    item = local_spans.project(pdf, ref, 2, edition="r1")
    mid = digest(canonical(item))
    receipt = source_blocks.freeze(store, ref, len(pdf), (ref, BytesIO(pdf)))
    raw = canonical(dict(schema="editions/spans-v1", scope="rig", members=[item], links=[], discovery=[]))
    seal = editions.stage(store, raw, digest(raw), {mid: receipt}, local_pages=True)
    access = {mid: dict(read=["reader"], source=["reader"])}
    live = editions.activate(store, graph, raw, digest(raw), seal, access, expected=0,
                             operator="reader", local_pages=True)
    reader = enable(edition_reader.Reader(live, lambda: ("rig", "reader")))
    pin = dict(document="atlas", edition="r1", version="rev-1", key="page-1-line-34")
    nav = reader.search(dict(targets=[pin], follow=False))
    require(nav["status"] == "verified")
    row, = nav["evidence"]
    require((row["role"], row["binding"]["kind"], row["quote"], row["page"], row["line"]) ==
            ("navigation", "fragment-navigation", fragment, 1, 34))
    whole = reader.ask("What is B4 in atlas r1 rev-1?")
    require(whole["status"] == "sources")
    answer, = whole["evidence"]
    require((answer["role"], answer["binding"]["kind"], answer["quote"], answer["page"]) ==
            ("support", "native", intact, 2))
    for part in (row, answer):
        require(part["sha256"] == digest(pdf) and part["version"] == ref["version"])
        _reopen(reader, part["locator"], pdf)
    result = reader.ask("Where does the tram stop?")
    if result != dict(status="abstained"):
        raise ValueError((result["status"], [(r["role"], r["binding"]["kind"]) for r in result.get("evidence", [])]))
    return dict(navigation=1, support=1, abstained=1, readback_pairs=2)


if __name__ == "__main__":
    embeddings.initialize()
    from tools.etl.hybrid.standalone import sandbox
    with TemporaryDirectory() as folder, sandbox() as graph:
        print(canonical(_trial(pipeline.Objects(folder), graph)).decode())
