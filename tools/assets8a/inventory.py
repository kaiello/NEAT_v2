"""R61. Bounded physical-page inventory. No labels or geometry from the evaluator."""
from contextlib import closing
from hashlib import sha256
from io import BytesIO
from itertools import islice
import re

from docling_core.types.doc import DoclingDocument, TableData
from docling_core.types.doc.base import BoundingBox, CoordOrigin, Size
from docling_core.types.doc.document import ProvenanceItem
from docling_core.types.doc.labels import DocItemLabel
from docling_parse.pdf_parser import DoclingPdfParser
import pypdfium2 as pdfium

from neat import core
from neat.core import require
from .geometry import Box, envelope, geometry, inside, pixels, render
from .layout import footer, ocr_lines, subordinate, visible_band


PROFILE = "docling47-pdfium430-en240-v3"
SCHEMA = "assets8a/v1"
CAPTION = re.compile(r"^(Figure|Fig\.|Table)\s+([A-Za-z]*\d+(?:[.\-]\d+)*[A-Za-z]?)"
                     r"(\s+\(continued\))?(?:\s*[:.\u2013\u2014-]\s*|\s+)(\S.*)$", re.I)
LABEL = re.compile(r"Page ([A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)", re.I)


def identity(manifest: dict, item: dict) -> str:
    pins = {k: manifest[k] for k in ("schema", "scope", "edition", "document", "version",
                                     "sha256", "profile")}
    # Docling self references use window-local indices. They are links, not identity.
    stable = ("page", "label", "kind", "name", "caption", "caption_box", "continued", "geometry", "box")
    return core.identify("original-asset-v1", pins, {k: item[k] for k in stable})


def _union(boxes: list[Box]) -> Box:
    a, b, c, d = zip(*boxes)
    return [min(a), min(b), max(c), max(d)]


def _text_box(textpage, line: str) -> Box | None:
    # Tie exact text to the original PDF frame, including nonzero CropBox and /Rotate.
    if not line or len(line) > 512:
        return None
    with closing(textpage.search(line, match_case=True)) as matches:
        first = matches.get_next()
        if first is None or matches.get_next() is not None:
            return None
        start, count = first
        return _union([list(textpage.get_charbox(i)) for i in range(start, start+count)])


def _prov(page: int, box: Box, length: int = 0) -> ProvenanceItem:
    l, b, r, t = box
    return ProvenanceItem(page_no=page, charspan=(0, length), bbox=BoundingBox(
        l=l, b=b, r=r, t=t, coord_origin=CoordOrigin.BOTTOMLEFT))


def _objects(page) -> list[dict]:
    native = pdfium.raw
    objects = list(islice(page.get_objects(max_depth=1), 8193))
    require(len(objects) <= 8192)
    shapes, vectors = [], []
    for obj in objects:
        if obj.type not in (native.FPDF_PAGEOBJ_PATH, native.FPDF_PAGEOBJ_IMAGE, native.FPDF_PAGEOBJ_FORM):
            continue
        box = list(obj.get_pos())
        if box[2] <= box[0] or box[3] <= box[1]:
            continue
        if obj.type == native.FPDF_PAGEOBJ_PATH:
            vectors.append(box)
        else:
            kind = "raster" if obj.type == native.FPDF_PAGEOBJ_IMAGE else "form"
            shapes.append(dict(kind=kind, box=box))
    # Group connected drawing strokes. Page-sized carriers and unrelated art
    # remain in the placement inventory even if unusable as a region.
    groups = []
    for box in vectors:
        keep = []
        for other in groups:
            if (max(box[0], other[0]) <= min(box[2], other[2]) + 1 and
                    max(box[1], other[1]) <= min(box[3], other[3]) + 1):
                box = _union([box, other])
            else:
                keep.append(other)
        groups = keep + [box]
        require(len(groups) <= 512)
    shapes.extend(dict(kind="vector", box=b) for b in groups)
    for s in shapes:
        box = s["box"]
        s["pixels"] = list(pixels(page, box)) if inside(box, page.get_bbox()) else None
    return shapes


def _adjacent(page, line: dict, shapes: list[dict]) -> list[int]:
    if not line["box"] or not inside(line["box"], page.get_bbox()):
        return []
    l, t, r, b = pixels(page, line["box"])
    candidates, weak = [], []
    for i, shape in enumerate(shapes):
        if not shape["pixels"]:
            continue
        left, top, right, bottom = shape["pixels"]
        overlap = min(right, r) - max(left, l)
        gap = max(t-bottom, top-b)
        if min(right-left, bottom-top) >= 48 and 0 <= gap <= 112 and overlap > 0:
            weak.append(i)
            if overlap >= .5 * min(r-l, right-left):
                candidates.append(i)
    return weak if len(weak) > 1 else candidates


def _fold(text: str) -> str:
    return " ".join(text.replace("\u2010", "-").replace("\u2011", "-").split())


def _lines(page, parsed) -> tuple[str, list[dict]]:
    texts = [c.text.strip() for c in parsed.textline_cells if c.text.strip()]
    if not texts or all(LABEL.fullmatch(t) for t in texts):
        return "ocr", ocr_lines(page)
    require(len(texts) <= 2048 and sum(map(len, texts)) <= 64000)
    with closing(page.get_textpage()) as tp:
        require(tp.count_chars() <= 128000)
        literal = {}
        for original in tp.get_text_bounded().splitlines():
            literal.setdefault(_fold(original), []).append(original.strip())
        lines = []
        for text in texts:
            folded = _fold(text)
            matches = literal.get(folded, [])
            if CAPTION.fullmatch(folded) and len(matches) == 1:
                text = matches[0]
            lines.append(dict(text=text, box=_text_box(tp, text)))
        return "native", lines


def _folio(page, lines: list[dict]) -> str | None:
    labels = [m[1] for line in lines if (m := LABEL.fullmatch(line["text"]))]
    if labels:
        return labels[0] if len(labels) == 1 else None
    return footer(page)


def _page(page, parsed, number: int, layout: DoclingDocument) -> tuple[dict, list[dict]]:
    geo = geometry(page)
    layout.add_page(page_no=number, size=Size(width=page.get_width(), height=page.get_height()))
    shapes = _objects(page)
    method, lines = _lines(page, parsed)
    folio = _folio(page, lines)
    png = render(page)
    info = dict(page=number, index=number-1, label=folio, method=method, geometry=geo,
                png_sha256=sha256(png).hexdigest(), lines=lines, placements=shapes,
                docling_bitmaps=len(parsed.bitmap_resources), docling_paths=len(parsed.lines))
    candidates = []
    for line in lines:
        text = line["text"]
        match = CAPTION.fullmatch(_fold(text))
        heading = text.isupper() or re.match(r"^\d+(?:\.\d+)+\s+\D", text)
        tag = DocItemLabel.CAPTION if match else DocItemLabel.SECTION_HEADER if heading else DocItemLabel.TEXT
        prov = _prov(number, line["box"], len(text)) if line["box"] else None
        ref = layout.add_text(label=tag, text=text, prov=prov)
        line.update(kind=tag.value, ref=ref.self_ref)
        if not match:
            continue
        options = _adjacent(page, line, shapes)
        kind = "table" if match[1].lower() == "table" else "figure"
        candidates.append(dict(page=number, label=folio, kind=kind, name=match[2], caption=text,
                               caption_ref=ref.self_ref, caption_box=line["box"], continued=bool(match[3]),
                               geometry=geo, options=options))
    if len(candidates) == 1 and candidates[0]["kind"] == "figure":
        only, = candidates
        band = visible_band(page, png, shapes, method == "ocr")
        if band:
            adjacent = _adjacent(page, {"box": only["caption_box"]}, [band])
            contained = inside(band["box"], shapes[band["carrier"]]["box"])
            if adjacent and subordinate(band, shapes, only["options"]):
                band["members"] = only["options"]
            if ("members" in band or (not only["options"] and adjacent)
                    or (only["options"] == [band["carrier"]] and (contained or adjacent))):
                only["options"] = [len(shapes)]
                shapes.append(band)
    for item in candidates:
        options = item.pop("options")
        unique = len(options) == 1
        item.update(placement=options[0] if unique else None,
                    reason="unique" if unique else "ambiguous" if options else "unlocated")
    for item in candidates:
        i = item["placement"]
        if i is not None and sum(c["placement"] == i for c in candidates) != 1:
            item["reason"] = "shared_placement"
        if sum(c["name"] == item["name"] and c["kind"] == item["kind"] for c in candidates) > 1:
            item["reason"] = "duplicate_caption"
        item["box"] = shapes[i]["box"] if item["reason"] == "unique" else None
        if item["box"]:
            caption = layout.texts[int(item["caption_ref"].split("/")[-1])]
            kwargs = dict(prov=_prov(number, item["box"]), caption=caption)
            obj = (layout.add_table(data=TableData(), **kwargs) if item["kind"] == "table"
                   else layout.add_picture(**kwargs))
            item["layout_ref"] = obj.self_ref
    return info, candidates


def _append(manifest: dict, item: dict) -> None:
    previous = []
    if item["continued"]:
        previous = [a for a in manifest["assets"] if a["name"] == item["name"]
                    and a["kind"] == item["kind"] and a["page"]+1 == item["page"]
                    and a["reason"] not in ("missing_predecessor", "duplicate_caption")]
        if len(previous) != 1:
            item.update(reason="missing_predecessor")
    item["status"] = "candidate" if item["box"] and item["reason"] == "unique" else "unresolved"
    item["id"] = identity(manifest, item)
    manifest["assets"].append(item)
    manifest["relations"].append(dict(kind="caption", source=item["id"], target=item["caption_ref"]))
    if len(previous) == 1:
        manifest["relations"].append(dict(kind="continues", source=item["id"], target=previous[0]["id"]))


def inventory(raw: bytes, scope: str, edition: str, document: str, version: str,
              pages: list[int] | None = None) -> dict:
    envelope(raw)
    require(all(core.matches(core.SLUG, x) for x in (scope, edition, document)))
    require(core.matches(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,127}", version)
            and version.lower() not in ("null", "latest"))
    layout = DoclingDocument(name=document)
    manifest = dict(schema=SCHEMA, scope=scope, edition=edition, document=document, version=version,
                    sha256=sha256(raw).hexdigest(), profile=PROFILE, pages=[], assets=[], relations=[])
    with closing(pdfium.PdfDocument(raw)) as pdf:
        count = len(pdf)
        require(1 <= count <= 1024 and pdfium.raw.FPDF_GetSecurityHandlerRevision(pdf) == -1)
        if pages is None:
            pages = list(range(1, count+1))
        require(type(pages) is list and 1 <= len(pages) <= 16
                and all(type(p) is int and 1 <= p <= count for p in pages)
                and pages == sorted(set(pages)))
        manifest["page_count"] = count
        parser = DoclingPdfParser().load(BytesIO(raw))
        try:
            require(parser.number_of_pages() == count)
            for n in pages:
                with closing(pdf[n-1]) as page:
                    geometry(page)
                    parsed = parser.get_page(n, keep_bitmaps=True, keep_chars=False,
                                             keep_lines=True, create_words=False)
                    info, found = _page(page, parsed, n, layout)
                    manifest["pages"].append(info)
                    for item in found:
                        _append(manifest, item)
        finally:
            parser.unload()
    manifest["layout"] = layout.export_to_dict()
    return manifest
