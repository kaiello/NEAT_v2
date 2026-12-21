"""Original stagecraft exercises. Render a real PDF including a raster-only leaf."""
from contextlib import closing
from io import BytesIO
import json

from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader
import pypdfium2 as pdfium


def _draw(sheets, scan=None):
    out = BytesIO()
    pdf = Canvas(out, pagesize=(480, 360), invariant=1, pageCompression=1)
    for i, (label, lines) in enumerate(sheets):
        if scan is not None and i == len(sheets) - 1:
            pdf.drawImage(ImageReader(scan), 0, 0, 480, 360)
        else:
            pdf.setFont("Helvetica", 16)
            pdf.drawString(28, 322, "Page " + label)
            pdf.setFont("Helvetica", 14)
            for j, line in enumerate(lines):
                y = 258 - j * 72
                pdf.drawString(28, y, line)
                if line.startswith("Figure "):
                    pdf.rect(34, y - 47, 24 + j * 10, 34)
                    pdf.line(34, y - 47, 58 + j * 10, y - 13)
                if line.startswith("Image "):
                    pdf.circle(70, y - 35, 18)
                if line == "Blue ribbons 3":
                    pdf.rect(24, y - 6, 122, 26)
                    pdf.line(108, y - 6, 108, y + 20)
        pdf.showPage()
    pdf.save()
    return out.getvalue()


def sample(edition):
    if edition not in ("r1", "r2"):
        raise ValueError("unknown example")
    mode = "rest" if edition == "r1" else "launch"
    sheets = [
        ("A-1", ["pull angle: See drag angle.", f"drag angle: the tilt of the paper kite at {mode}.",
                 "toe temper: See B23(J)."]),
        ("A-2", ["Figure B16A: Folded paper wing.", "Figure B16B: Open paper wing.",
                 "Figure B16C: Tied paper wing."]),
    ]
    if edition == "r2":
        sheets.append(("A-3", ["Edition insert for the puppet stage."]))
    first = len(sheets)
    sheets.extend([
        ("B-1", ["Figure B23(J): Lantern foot template."]),
        ("B-2", ["Figure B23(J) (continued): Lantern foot fastener."]),
        ("C-1", ["Table T4: Puppet inventory.", "Blue ribbons 3", "Image I4: Stage emblem."]),
        ("7", ["Blue marker inside green tray."]),
    ])
    with closing(pdfium.PdfDocument(_draw([sheets[-1]]))) as doc, closing(doc[0]) as page:
        with closing(page.render(scale=3)) as bitmap, bitmap.to_pil() as image:
            raw = _draw(sheets, image)

    def item(key, kind, *locations, **extra):
        parts = [{"index": p, "quote": sheets[p][1][j]} for p, j in locations]
        return dict(kind=kind, key=key, parts=parts, **extra)

    assets = [
        item("pull angle", "definition", (0, 0), see="drag angle"),
        item("drag angle", "definition", (0, 1)),
        item("toe temper", "definition", (0, 2), see="B23(J)"),
        *(item("B16" + v, "figure", (1, i)) for i, v in enumerate("ABC")),
        item("B23(J)", "figure", (first, 0), (first + 1, 0)),
        item("T4", "table", (first + 2, 0), (first + 2, 1)),
        item("I4", "image", (first + 2, 2)),
        item("marker", "text", (first + 3, 0)),
    ]
    return raw, [label for label, _ in sheets], assets


def stage(store, edition="r1", scope="stage", change=None):
    raw, labels, assets = sample(edition)
    source = store.put(f"sources/{scope}/{edition}.pdf", raw)
    manifest = dict(schema=1, scope=scope, edition=edition, source=source, labels=labels, assets=assets)
    if change:
        change(manifest)
    return store.put(f"manifests/{scope}/{edition}.json", json.dumps(manifest).encode())
