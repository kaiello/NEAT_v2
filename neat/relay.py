"""R21-R24. Original Helios relay bundle with a stamped raster page."""
from contextlib import closing
from io import BytesIO
import json

import pypdfium2 as pdfium
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from .bench import _asset


SIZE = (600, 396)


def _draw(sheets, stamp=None):
    stream = BytesIO()
    pdf = Canvas(stream, pagesize=SIZE, invariant=1, pageCompression=1)
    for label, lines in sheets:
        if label is not None and label != stamp:
            pdf.setFont("Helvetica", 16)
            pdf.drawString(28, 354, "Page " + label)
        if label is not None and label == stamp:
            # Rasterize the body without a marker. Only the stamped header
            # below remains visible to native text extraction in the final PDF.
            with closing(pdfium.PdfDocument(_draw([(None, lines)]))) as doc, closing(doc[0]) as page:
                with closing(page.render(scale=3)) as bitmap, bitmap.to_pil() as image:
                    pdf.drawImage(ImageReader(image), 0, 0, *SIZE)
            pdf.setFont("Helvetica", 16)
            pdf.drawString(28, 354, "Page " + label)
        else:
            pdf.setFont("Helvetica", 14)
            for i, line in enumerate(lines):
                y = 290 - i * 76
                pdf.drawString(28, y, line)
                if line.startswith("Figure "):
                    pdf.rect(38, y - 45, 64, 23)
                    pdf.line(40, y - 42, 90, y - (15 if "Lifted" in line else 42))
                if line.startswith("Image "):
                    pdf.circle(70, y - 35, 16)
        pdf.showPage()
    pdf.save()
    return stream.getvalue()


def _manual(edition):
    coil = "an amber" if edition == "r1" else "a violet"
    sheets = [
        ("M-1", ["Helios relay manual", "trip latch: See hold coil.",
                 f"hold coil: {coil} solenoid energized after line reset.",
                 "contact wipe: See D14A."]),
        ("M-2", ["upper terminal: a brass lug above the busbar.",
                 "lower terminal: a copper clamp below the busbar.",
                 "arc chute: the ceramic baffle over the contacts."]),
        ("M-3", ["Inspect the silver contact pad with a dry lint brush; see Figure D14B."]),
    ]
    assets = [
        _asset(sheets, "trip latch", "definition", ("M-1", 1), see="hold coil"),
        _asset(sheets, "hold coil", "definition", ("M-1", 2)),
        _asset(sheets, "contact wipe", "definition", ("M-1", 3), see="D14A"),
        _asset(sheets, "upper terminal", "definition", ("M-2", 0)),
        _asset(sheets, "lower terminal", "definition", ("M-2", 1)),
        _asset(sheets, "arc chute", "definition", ("M-2", 2)),
        _asset(sheets, "lint brush", "text", ("M-3", 0), see="D14B"),
    ]
    return _draw(sheets), [label for label, _ in sheets], assets


def _diagrams(edition):
    sheets = [
        ("D-1", ["Helios wiring diagrams", "Figure D14A: Seated armature."]),
        ("D-2", ["Figure D14A (continued): Return spring on the seated armature."]),
        ("D-3", ["Figure D14B: Lifted armature.", "Image P3: Nameplate crest."]),
        ("9", ["Amber fault lamp means coil check is required."]),
    ]
    if edition == "r2":
        sheets.insert(0, ("D-0", ["Helios diagram revision notice."]))
    assets = [
        _asset(sheets, "D14A", "figure", ("D-1", 1), ("D-2", 0)),
        _asset(sheets, "D14B", "figure", ("D-3", 0)),
        _asset(sheets, "P3", "image", ("D-3", 1)),
        _asset(sheets, "fault lamp", "text", ("9", 0)),
    ]
    return _draw(sheets, stamp="9"), [label for label, _ in sheets], assets


def _schedule(edition):
    clips = 4 if edition == "r1" else 8
    sheets = [
        ("K-1", ["Table S5: Spare kit.", f"Spring clips {clips}", "Ceramic shims 6"]),
        ("K-2", ["cooldown delay: wait 15 seconds before opening the cover."]),
    ]
    assets = [
        _asset(sheets, "S5", "table", ("K-1", 0), ("K-1", 1), ("K-1", 2)),
        _asset(sheets, "cooldown delay", "definition", ("K-2", 0)),
    ]
    return _draw(sheets), [label for label, _ in sheets], assets


def sample(edition="r1"):
    if edition not in ("r1", "r2"):
        raise ValueError("unknown Helios edition")
    return {"manual": _manual(edition), "diagrams": _diagrams(edition),
            "schedule": _schedule(edition)}


def stage(store, edition="r1", scope="relay"):
    documents = {}
    for doc, (raw, labels, assets) in sample(edition).items():
        source = store.put(f"sources/{scope}/{edition}/{doc}.pdf", raw)
        documents[doc] = dict(source=source, labels=labels, assets=assets)
    manifest = dict(schema=2, scope=scope, edition=edition, documents=documents)
    return store.put(f"manifests/{scope}/{edition}.json", json.dumps(manifest).encode())
