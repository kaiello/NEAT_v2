"""R01/R02/R07/R08. Live navigation of split passages must never imply support."""
from io import BytesIO
from tempfile import TemporaryDirectory

from neat.core import canonical, identify, require
from . import embeddings


def _fixture():
    from reportlab.pdfgen.canvas import Canvas

    plain = [f"Green strip {n}." for n in range(1, 34)]
    named = ["A1: Red strip."] + [f"Red sample {n}." for n in range(1, 33)]
    sheets = [plain, named, ["B2: Blue strip.", "Second line."]]
    stream = BytesIO()
    writer = Canvas(stream, pagesize=(480, 720), invariant=1)
    for page, lines in enumerate(sheets, 1):
        writer.setFont("Helvetica", 10)
        for i, line in enumerate([f"Page {page}", *lines]):
            writer.drawString(20, 695-19*i, line)
        writer.showPage()
    writer.save()
    return stream.getvalue(), sheets


def _probe(folder, graph):
    from . import edition_reader, editions, local_spans, pipeline, source_blocks
    from .test_local_pages import digest, source

    data, sheets = _fixture()
    ref = source(data)
    store = pipeline.Objects(folder)
    member = local_spans.project(data, ref, 3, edition="r1")
    mid = digest(canonical(member))
    receipt = source_blocks.freeze(store, ref, len(data), (ref, BytesIO(data)))
    raw = canonical(dict(schema="editions/spans-v1", scope="rig", members=[member], links=[], discovery=[]))
    seal = editions.stage(store, raw, digest(raw), {mid: receipt}, local_pages=True)
    access = {mid: dict(read=["reader", "limited"], source=["reader"])}
    live = editions.activate(store, graph, raw, digest(raw), seal, access, expected=0,
                             operator="reader", local_pages=True)
    api = edition_reader.Reader(live, lambda: ("rig", "reader"))
    denied = edition_reader.Reader(live, lambda: ("rig", "limited"))
    address = dict(document="atlas", edition="r1", version="rev-1")

    def ask(key):
        return api.ask(f"What is {key} in atlas r1 rev-1?")

    def check(row, key, page, first, lines):
        expected = dict(address, key=key, sha256=digest(data), page=page, index=page-1, label=str(page),
                        method="native", line=first, quote=" ".join(lines))
        require(all(row[k] == v for k, v in expected.items()))
        pid = identify("original-page/v1", ref, page)
        require(row["binding"]["page_id"] == pid)
        require(row["binding"]["lines"] == [
            dict(line=i, start=0, stop=len(line), id=identify("native-line/v1", pid, i, line))
            for i, line in enumerate(lines, first)])
        full, tail = api.open(row["locator"]), api.open(row["locator"], "bytes=-32")
        require(full.status == 200 and b"".join(full.body) == data)
        require(tail.status == 206 and tail.headers["Content-Range"] == f"bytes {len(data)-32}-{len(data)-1}/{len(data)}"
                and b"".join(tail.body) == data[-32:])

    # Collect all regressions before failing so baseline and successor use identical calls.
    failures = {}
    for page, sheet in enumerate(sheets[:2], 1):
        for first, lines in ((2, sheet[:32]), (34, sheet[32:])):
            key = f"page-{page}-line-{first}"
            found = api.search(dict(targets=[dict(address, key=key)], follow=False))
            require(found["status"] == "verified")
            row, = found["evidence"]
            check(row, key, page, first, lines)
            result = ask(key)
            if (row["role"] != "navigation" or row["binding"]["kind"] != "fragment-navigation"
                    or result != dict(status="abstained")):
                failures[key] = dict(role=row["role"], kind=row["binding"]["kind"], ask=result["status"],
                                     returned=[p["role"] for p in result.get("evidence", [])])
    named = ask("A1")
    if named != dict(status="abstained"):
        failures["A1"] = dict(ask=named["status"], returned=[p["role"] for p in named.get("evidence", [])])
    positive = ask("B2")
    require(positive["status"] == "sources")
    support, = positive["evidence"]
    require(support["role"] == "support" and support["binding"]["kind"] == "native")
    check(support, "B2", 3, 2, sheets[2])
    blocked = denied.open(support["locator"], "bytes=-32")
    require(blocked.status == 404 and next(blocked.body, None) is None)
    if failures:
        raise ValueError(canonical(failures).decode())
    return dict(pages=3, lines=68, navigation=4, abstained=5, support=1, full=5, ranges=5, denied=1)


if __name__ == "__main__":
    embeddings.initialize()
    from .hybrid.standalone import sandbox
    with TemporaryDirectory() as folder, sandbox() as graph:
        print(canonical(_probe(folder, graph)).decode())
