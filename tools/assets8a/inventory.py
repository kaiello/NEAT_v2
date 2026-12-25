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
from PIL import Image
import pypdfium2 as pdfium

from neat import core
from neat.core import require
from .contract import PROFILE, SCHEMA, fold, identity, parse, predecessor
from .geometry import Box, display_box, envelope, geometry, inside, observation_pixels, render
from .layout import competing, footer, frame_support, ocr_lines, subordinate, visible_band


LABEL = re.compile(r"Page ([A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)", re.I)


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
        parts, keep = [box], []
        for other, components in groups:
            if (max(box[0], other[0]) <= min(box[2], other[2]) + 1 and
                    max(box[1], other[1]) <= min(box[3], other[3]) + 1):
                box = _union([box, other])
                parts.extend(components)
            else:
                keep.append((other, components))
        groups = keep + [(box, parts)]
        require(len(groups) <= 512)
    shapes.extend(dict(kind="vector", box=b, components=parts) for b, parts in groups)
    for s in shapes:
        rect = observation_pixels(page, s["box"])
        s["pixels"] = list(rect) if rect else None
    return shapes


def _adjacent(page, line: dict, shapes: list[dict]) -> list[int]:
    rect = observation_pixels(page, line["box"]) if line["box"] else None
    if rect is None:
        return []
    l, t, r, b = rect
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


def _lines(page, parsed) -> tuple[str, list[dict]]:
    texts = [c.text.strip() for c in parsed.textline_cells if c.text.strip()]
    if not texts or all(LABEL.fullmatch(t) for t in texts):
        return "ocr", ocr_lines(page)
    require(len(texts) <= 2048 and sum(map(len, texts)) <= 64000)
    with closing(page.get_textpage()) as tp:
        require(tp.count_chars() <= 128000)
        literal = {}
        for original in tp.get_text_bounded().splitlines():
            literal.setdefault(fold(original), []).append(original.strip())
        lines = []
        for text in texts:
            folded = fold(text)
            matches = literal.get(folded, [])
            if parse(text) and len(matches) == 1:
                text = matches[0]
            box = _text_box(tp, text)
            if box and (box[0] >= box[2] or box[1] >= box[3] or not inside(box, page.get_bbox())):
                box = None
            lines.append(dict(text=text, box=box))
        return "native", lines


def _footer_box(page, label: str) -> Box | None:
    """Digits can recur in body text. Keep only one isolated outer match."""
    visible = list(page.get_bbox())
    found = None
    with closing(page.get_textpage()) as tp, closing(tp.search(label, match_whole_word=True)) as matches:
        while match := matches.get_next():
            start, count = match
            box = _union([list(tp.get_charbox(i)) for i in range(start, start+count)])
            if core.outer_footer(box, visible):
                if found is not None:
                    return None
                found = box
    return found


def _folio(page, lines: list[dict], method: str) -> str | None:
    labels = [m[1] for line in lines if (m := LABEL.fullmatch(line["text"]))]
    if labels:
        return labels[0] if len(labels) == 1 else None
    label = footer(page)
    if label and method == "native":
        rows = [line for line in lines if line["text"] == label]
        if len(rows) == 1 and rows[0]["box"] is None:
            rows[0]["box"] = _footer_box(page, label)
    return label


def _resolve_bands(page, support, shapes, candidates, method):
    # A shared carrier cannot resolve two competing bodies. Only a single
    # caption may claim a distinct continuous foreground band.
    conflicts = {}
    for item in candidates:
        item["competing"] = False
        if item["caption_box"] is None:
            continue
        options = item["options"]
        if len(candidates) != 1 or item["kind"] == "table":
            if len(options) == 1:
                i, = options
                if i not in conflicts:
                    conflicts[i] = competing(page, support, shapes, options)
                item["competing"] = conflicts[i]
            continue
        band = visible_band(page, support.ink, shapes, method == "ocr")
        adjacent = band and _adjacent(page, {"box": item["caption_box"]}, [band])
        if not options and adjacent and method == "native":
            # A short centered caption may sit between subordinate neighbors.
            # Retain them as a set. None can become a standalone target.
            nearby = [i for i, s in enumerate(shapes) if s["pixels"] and s["kind"] == "vector"
                      and i != band["carrier"] and inside(s["pixels"], band["pixels"])
                      and min(s["pixels"][2]-s["pixels"][0], s["pixels"][3]-s["pixels"][1]) >= 48]
            if len(nearby) > 1:
                options = nearby
        item["competing"] = competing(page, support, shapes, options)
        if not band or item["competing"]:
            continue
        contained = inside(band["box"], shapes[band["carrier"]]["box"])
        if adjacent and subordinate(band, shapes, options):
            band["members"] = options
        if ("members" in band or (not options and adjacent)
                or (options == [band["carrier"]] and (contained or adjacent))):
            item["options"] = [len(shapes)]
            shapes.append(band)


def _page(page, parsed, number: int, layout: DoclingDocument) -> tuple[dict, list[dict]]:
    geo = geometry(page)
    layout.add_page(page_no=number, size=Size(width=page.get_width(), height=page.get_height()))
    shapes = _objects(page)
    method, lines = _lines(page, parsed)
    folio = _folio(page, lines, method)
    png = render(page)
    info = dict(page=number, index=number-1, label=folio, method=method, geometry=geo,
                png_sha256=sha256(png).hexdigest(), lines=lines, placements=shapes,
                docling_bitmaps=len(parsed.bitmap_resources), docling_paths=len(parsed.lines))
    candidates = []
    for line in lines:
        text = line["text"]
        match = parse(text)
        heading = text.isupper() or re.match(r"^\d+(?:\.\d+)+\s+\D", text)
        tag = DocItemLabel.CAPTION if match else DocItemLabel.SECTION_HEADER if heading else DocItemLabel.TEXT
        prov = _prov(number, display_box(page, line["box"]), len(text)) if line["box"] else None
        ref = layout.add_text(label=tag, text=text, prov=prov)
        line.update(kind=tag.value, ref=ref.self_ref)
        if not match:
            continue
        options = _adjacent(page, line, shapes)
        kind, name, continued = match
        candidates.append(dict(page=number, label=folio, kind=kind, name=name, caption=text,
                               caption_ref=ref.self_ref, caption_box=line["box"], continued=continued,
                               occurrence=len(candidates), geometry=geo, options=options))
    with Image.open(BytesIO(png), formats=("PNG",)) as image, frame_support(page, image) as support:
        _resolve_bands(page, support, shapes, candidates, method)
        for item in candidates:
            options = item["options"]
            if len(options) == 1 and not item["competing"]:
                shape = shapes[options[0]]
                if not support.located(shape, shapes):
                    item["options"] = []
    for item in candidates:
        options = item.pop("options")
        conflict = item.pop("competing")
        unique = len(options) == 1 and not conflict
        item.update(placement=options[0] if unique else None,
                    reason="unique" if unique else "ambiguous" if options or conflict else "unlocated")
    for item in candidates:
        i = item["placement"]
        if i is not None and sum(c["placement"] == i for c in candidates) != 1:
            item["reason"] = "shared_placement"
        if sum(c["name"] == item["name"] and c["kind"] == item["kind"] for c in candidates) > 1:
            item["reason"] = "duplicate_caption"
        item["box"] = shapes[i]["box"] if item["reason"] == "unique" else None
        if item["box"]:
            caption = layout.texts[int(item["caption_ref"].split("/")[-1])]
            kwargs = dict(prov=_prov(number, display_box(page, item["box"])), caption=caption)
            obj = (layout.add_table(data=TableData(), **kwargs) if item["kind"] == "table"
                   else layout.add_picture(**kwargs))
            item["layout_ref"] = obj.self_ref
    return info, candidates


def _append(manifest: dict, item: dict) -> None:
    previous = predecessor(manifest["assets"], item)
    if item["continued"] and item["reason"] == "unique" and not previous:
        item.update(reason="missing_predecessor")
    item["status"] = "candidate" if item["box"] and item["reason"] == "unique" else "unresolved"
    item["id"] = identity(manifest, item)
    manifest["assets"].append(item)
    manifest["relations"].append(dict(kind="caption", source=item["id"], target=item["caption_ref"]))
    if previous:
        manifest["relations"].append(dict(kind="continues", source=item["id"], target=previous["id"]))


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
        manifest["plan"] = dict(page_count=count, pages=list(pages))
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
