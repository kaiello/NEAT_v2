"""R01/R03/R42/R71. Three synthetic native originals for local collection tests only."""
from hashlib import sha256
from io import BytesIO

from neat import core
from neat.core import require
from tools.etl import edition_fixture, editions, embeddings, source_blocks
from tools.etl.pipeline import Objects
from . import sample
from .contract import SCHEMA


_BOOKS = (("ledger", "r1", "v1", 5, False),
          ("ledger", "r2", "v2", 5, True),
          ("guide", "r1", "v1", 6, "punctuated"))
_CAPTION = (30, 94, 510, 136)
# Independent pins for the entire collection and each member's separate review.
_DIGEST = "630469a272c6a1729d2ebd6ddc640ad6334aaba507ed67bef0db2677245d7f9d"
_REVIEWS = {
    "7a0b28d56fd331d2ef71ff2289b41ef3a9a752efdaaf829de406b10b35a854a2":
        "9c828b1e1db52fb086081067090d7a6a2fb6f50e072c26e24a0db8ef8066eee3",
    "7a80d45af39060ed417f42db8f3597e5fc67d92dd518f3180c2b8522e296891c":
        "f5fa5e108ce1732a97401182cc097170108d8f57c358465b1ddc53931aca7c22",
    "1df1668ac1543bb6e6e38b1adddcf9df789e48f3092247c4e32292380a5d0d8a":
        "e8e60b501a4683525da244cdd8dfe6952eef5a9c86fd72e52fd590d5065d4e19",
}


def _print_book(count: int, competing: sample.Competing) -> bytes:
    """New originals. Keep the ruled cells and print the captions adjacent to their objects."""
    from reportlab.pdfgen.canvas import Canvas
    from . import fixture as f

    class Book(Canvas):
        grid = None

        def drawString(self, x, y, text, *args, **kwargs):
            super().drawString(x, 503 if text in f.CAP.values() else y, text, *args, **kwargs)

        def rect(self, x, y, width, height, *args, **kwargs):
            if self.grid is None:
                super().rect(x, y, width, height, *args, **kwargs)
            else:
                self.grid.rect(x, y, width, height)

    stream = BytesIO()
    book = Book(stream, pagesize=f.SIZE, invariant=1, pageCompression=1)
    for n in range(1, count+1):
        # One ruled table per page. A single vector path includes all its edges.
        if n in f.DATA:
            book.grid = book.beginPath()
        f.draw(book, n, competing)
        if book.grid is not None:
            book.drawPath(book.grid)
            book.grid = None
        book.showPage()
    book.save()
    return stream.getvalue()


def _check(pdf: bytes, count: int, competing: sample.Competing) -> None:
    """Reopen the exact original with Poppler for physical word, blank and rule evidence."""
    from PIL import Image
    from . import fixture as f, witness as w

    for n in range(1, count+1):
        words = w._words(pdf, n)
        pgm = w._run(pdf, "pdftoppm", "-f", str(n), "-l", str(n), "-singlefile", "-gray",
                     "-hide-annotations", "-r", str(72*w.SCALE), "-")
        with Image.open(BytesIO(pgm), formats=("PPM",)) as im:
            require(im.size == tuple(d*w.SCALE for d in f.SIZE) and im.mode == "L")
            w._read(im, words, (30, 565, 180, 600), f"Page S-{n}")
            if n == 1:
                continue
            w._read(im, words, _CAPTION, f.CAP[n])
            if n in f.DATA:
                cells = f.truth(n, competing=competing)
                w._rules(im, cells)
                for literal, box in cells.values():
                    w._read(im, words, box, literal)
                w._read(im, words, w.NOTE_BOX, f.NOTE if n == 4 else "")
                w._read(im, words, w.RULE_BOX, f.SPAN_RULE if n == 4 else "")
                if n == 5 or n == 4 and competing:
                    i = 5 if n == 5 else 2
                    w._read(im, words, (f.X[5], f.Y[i], f.X[6], f.Y[i+1]), "")
            require(not words)


def _member(name: str, edition: str, version: str, count: int, competing: sample.Competing):
    from tools.assets8a.inventory import inventory
    from . import fixture as f

    pdf = _print_book(count, competing)
    _check(pdf, count, competing)
    ref = dict(key=f"sources/test/{edition}/{name}.pdf", version=version, sha256=sha256(pdf).hexdigest())
    data = inventory(pdf, "test", edition, name, version)
    require(data["page_count"] == count and [a["page"] for a in data["assets"]] == list(range(2, count+1)))
    transcript, assets = sha256(), {}
    for page in data["pages"]:
        n, label, method = page["page"], page["label"], page["method"]
        lines = [line["text"] for line in page["lines"]]
        require(label == f"S-{n}" and method == "native")
        transcript.update(core.canonical([n, label, method, lines]) + b"\n")
        if n == 1:
            continue
        item = data["assets"][n-2]
        key = "F12" if n < 4 else "T8" if n < 6 else "T9"
        kind = "figure" if n < 4 else "table"
        require((item["name"], item["kind"], item["status"]) == (key, kind, "candidate"))
        require(item["continued"] == (n in (3, 5)) and item["caption"] == lines[0] == f.CAP[n])
        parts = assets.setdefault(key, dict(key=key, kind=kind, parts=[]))["parts"]
        parts.append(dict(page=n, label=label, line=1, method=method, quote=f.CAP[n], occurrence=item["id"],
                          region=None, role="continuation" if item["continued"] else "caption"))
    doc = dict(source=ref, pages=count, size=len(pdf), transcript=transcript.hexdigest(), assets=list(assets.values()))
    return dict(schema="qualified/v3", scope="test", edition=edition, documents={name: doc}, links=[]), ref, pdf


def _memo(member: editions.Member, competing: sample.Competing) -> bytes:
    fragments = []
    for asset in member.index["assets"]:
        if asset["kind"] != "table":
            continue
        previous = None
        for part in asset["parts"]:
            p = dict(part, occurrence=member.occurrences[part["id"]])
            fragment = sample._fragment(p["page"], p, asset["key"], member.ref, previous, competing=competing)
            fragment["anchor"].update(document=asset["document"], box=_CAPTION)
            fragments.append(fragment)
            previous = part["id"]
    return core.canonical(dict(schema=SCHEMA, scope="test", edition=member.index["edition"],
                               build=member.index["build"], fragments=fragments))


def fixture() -> tuple[bytes, dict, dict]:
    """Return approved collection bytes, exact originals by (key, version) and pinned reviews by member."""
    embeddings.initialize()
    members, pdfs = [], {}
    for book in _BOOKS:
        member, ref, pdf = _member(*book)
        members.append(member)
        pdfs[ref["key"], ref["version"]] = (ref, pdf)
    raw = core.canonical(dict(schema="editions/v1", scope="test", members=members, links=[]))
    plan = editions.parse(raw, _DIGEST)
    memos = {}
    for (mid, member), book in zip(plan.members.items(), _BOOKS, strict=True):
        memo = _memo(member, book[-1])
        require(sha256(memo).hexdigest() == _REVIEWS[mid])
        memos[mid] = (_REVIEWS[mid], memo)
    return raw, pdfs, memos


def stage(store: Objects) -> tuple[bytes, str, dict, dict, dict]:
    """Freeze every version and seal the actual all-page volume inventory without activating it."""
    raw, pdfs, memos = fixture()
    receipts = {mid: source_blocks.freeze(store, m.ref, m.size, edition_fixture.opened(pdfs, m.ref))
                for mid, m in editions.parse(raw, _DIGEST).members.items()}
    seal = editions.stage(store, raw, _DIGEST, receipts)
    return raw, _DIGEST, seal, pdfs, memos
