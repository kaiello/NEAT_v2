"""R17-R20. Two original Lumen optical bench PDFs per synthetic edition."""
from contextlib import closing
import json

import pypdfium2 as pdfium

from .fixtures import _draw


def _asset(sheets, key, kind, *locations, **relations):
    # Printed labels identify sheets even when a new edition inserts a leaf.
    indices = {label: i for i, (label, _) in enumerate(sheets)}
    parts = []
    for label, row in locations:
        index = indices[label]
        parts.append({"index": index, "quote": sheets[index][1][row]})
    return dict(key=key, kind=kind, parts=parts, **relations)


def _guide(edition):
    color = "green" if edition == "r1" else "blue"
    sheets = [
        ("G-1", ["Lumen optical bench guide",
                 "purge lamp: See ready light.",
                 f"ready light: a {color} beacon after the air cycle.",
                 "latch service: See F21A."]),
        ("G-2", ["inlet filter: a mesh screen before the fan.",
                 "outlet filter: a felt pad after the fan.",
                 "focus rail: the sliding track for the lens carriage."]),
        ("G-3", ["Use a dry lens cloth to clean the mirror."]),
    ]
    assets = [
        _asset(sheets, "purge lamp", "definition", ("G-1", 1), see="ready light"),
        _asset(sheets, "ready light", "definition", ("G-1", 2)),
        _asset(sheets, "latch service", "definition", ("G-1", 3), see="F21A"),
        _asset(sheets, "inlet filter", "definition", ("G-2", 0)),
        _asset(sheets, "outlet filter", "definition", ("G-2", 1)),
        _asset(sheets, "focus rail", "definition", ("G-2", 2)),
        _asset(sheets, "lens cloth", "text", ("G-3", 0)),
    ]
    return _draw(sheets), [label for label, _ in sheets], assets


def _atlas(edition):
    caps = 2 if edition == "r1" else 4
    sheets = [
        ("S-1", ["Lumen service atlas", "Figure F21A: Closed latch."]),
        ("S-2", ["Figure F21A (continued): Locking pin on the closed latch."]),
        ("S-3", ["Figure F21B: Open latch.", "Image I8: Alignment target."]),
        ("S-4", ["Table T7: Service kit.", f"Lens caps {caps}", "Foam pads 3"]),
        ("8", ["Red status flag means service is due."]),
    ]
    if edition == "r2":
        sheets.insert(0, ("S-0", ["Service atlas revision notice."]))

    # Flatten the last page, including its marker. The final PDF has no
    # searchable text layer there, so an exact match exercises real OCR.
    with closing(pdfium.PdfDocument(_draw(sheets[-1:]))) as doc, closing(doc[0]) as page:
        with closing(page.render(scale=3)) as bitmap, bitmap.to_pil() as image:
            raw = _draw(sheets, image)

    assets = [
        _asset(sheets, "F21A", "figure", ("S-1", 1), ("S-2", 0)),
        _asset(sheets, "F21B", "figure", ("S-3", 0)),
        _asset(sheets, "I8", "image", ("S-3", 1)),
        _asset(sheets, "T7", "table", ("S-4", 0), ("S-4", 1), ("S-4", 2)),
        _asset(sheets, "status flag", "text", ("8", 0)),
    ]
    return raw, [label for label, _ in sheets], assets


def sample(edition="r1"):
    if edition not in ("r1", "r2"):
        raise ValueError("unknown Lumen edition")
    return {"guide": _guide(edition), "atlas": _atlas(edition)}


def stage(store, edition="r1", scope="bench"):
    documents = {}
    for doc, (raw, labels, assets) in sample(edition).items():
        source = store.put(f"sources/{scope}/{edition}/{doc}.pdf", raw)
        documents[doc] = dict(source=source, labels=labels, assets=assets)
    manifest = dict(schema=2, scope=scope, edition=edition, documents=documents)
    return store.put(f"manifests/{scope}/{edition}.json", json.dumps(manifest).encode())
