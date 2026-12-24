"""R61/R62. Native PDF coordinates and the actual PDFium display transform."""
from contextlib import closing
from ctypes import c_int
from io import BytesIO
from math import ceil, isfinite

import pypdfium2 as pdfium

from neat.core import require


SCALE = 2
MAX_BYTES = 64 * 1024 * 1024
type Box = list[float]


def envelope(raw: bytes) -> None:
    require(type(raw) is bytes and len(raw) <= MAX_BYTES and raw.startswith(b"%PDF-")
            and raw.rstrip().endswith(b"%%EOF"))


def checked(box: Box) -> Box:
    require(len(box) == 4 and all(type(v) in (int, float) and isfinite(v) for v in box))
    require(box[0] < box[2] and box[1] < box[3])
    return list(box)


def inside(box: Box, extent: Box) -> bool:
    x, y, r, t = checked(box)
    return extent[0] <= x and extent[1] <= y and r <= extent[2] and t <= extent[3]


def size(page) -> tuple[int, int]:
    width, height = (ceil(x * SCALE) for x in page.get_size())
    require(0 < min(width, height) and max(width, height) <= 4800 and width*height <= 16_000_000)
    return width, height


def point(page, x: float, y: float) -> tuple[int, int]:
    width, height = size(page)
    left, top = c_int(), c_int()
    require(pdfium.raw.FPDF_PageToDevice(page, 0, 0, width, height, 0, x, y, left, top))
    return left.value, top.value


def observation_pixels(page, box: Box) -> tuple[int, int, int, int] | None:
    if not inside(box, page.get_bbox()):
        return None
    points = [point(page, x, y) for x in (box[0], box[2]) for y in (box[1], box[3])]
    xs, ys = zip(*points)
    rect = [min(xs), min(ys), max(xs), max(ys)]
    if rect[0] == rect[2] or rect[1] == rect[3]:
        return None
    require(inside(rect, [0, 0, *size(page)]))
    return tuple(rect)


def pixels(page, box: Box) -> tuple[int, int, int, int]:
    rect = observation_pixels(page, box)
    require(rect is not None)
    return rect


def display_box(page, box: Box) -> Box:
    """Docling's page has displayed dimensions and a local bottom-left origin."""
    l, b, r, t = page.get_bbox()
    require(inside(box, [l, b, r, t]))
    rotation = page.get_rotation()
    corners = [{0: (x-l, y-b), 90: (y-b, r-x), 180: (r-x, t-y), 270: (t-y, x-l)}[rotation]
               for x, y in (box[:2], box[2:])]
    xs, ys = zip(*corners)
    return [min(xs), min(ys), max(xs), max(ys)]


def geometry(page) -> dict:
    x, y, right, top = checked(page.get_bbox())
    return dict(media=checked(page.get_mediabox()), crop=checked(page.get_cropbox()),
                visible=[x, y, right, top], rotation=page.get_rotation(), units="pdf_user_space",
                origin="bottom_left", pixel_origin="top_left", pixel_size=list(size(page)),
                # PDFium also applies the intrinsic rotation. No additional rotation here.
                scale=SCALE, device_rotation=0, device_transform="FPDF_PageToDevice",
                corner_pixels=[list(point(page, a, b)) for a, b in
                               ((x, y), (right, y), (right, top), (x, top))])


def render(page) -> bytes:
    expected = size(page)
    with closing(page.render(scale=SCALE, draw_annots=False, may_draw_forms=False)) as bitmap:
        with bitmap.to_pil() as original:
            require(original.size == expected)
            out = BytesIO()
            with original.convert("RGB") as rgb:
                rgb.save(out, format="PNG")
            return out.getvalue()
