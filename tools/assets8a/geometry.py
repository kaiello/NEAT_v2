"""R61/R62. Native PDF coordinates and the actual PDFium display transform."""
from contextlib import closing
from ctypes import c_int
from hashlib import sha256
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


def pixels(page, box: Box) -> tuple[int, int, int, int]:
    require(inside(box, page.get_bbox()))
    points = [point(page, x, y) for x in (box[0], box[2]) for y in (box[1], box[3])]
    xs, ys = zip(*points)
    rect = [min(xs), min(ys), max(xs), max(ys)]
    require(inside(rect, [0, 0, *size(page)]))
    return tuple(rect)


def geometry(page) -> dict:
    x, y, right, top = checked(page.get_bbox())
    return dict(media=checked(page.get_mediabox()), crop=checked(page.get_cropbox()),
                visible=[x, y, right, top], rotation=page.get_rotation(), units="pdf_user_space",
                origin="bottom_left", pixel_origin="top_left", pixel_size=list(size(page)),
                # PDFium also applies the intrinsic rotation. No additional rotation here.
                scale=SCALE, device_rotation=0, device_transform="FPDF_PageToDevice",
                corner_pixels=[list(point(page, a, b)) for a, b in
                               ((x, y), (right, y), (right, top), (x, top))])


def render(page, rect: tuple[int, int, int, int] | None = None) -> bytes:
    expected = size(page)
    with closing(page.render(scale=SCALE, draw_annots=False, may_draw_forms=False)) as bitmap:
        with bitmap.to_pil() as original:
            require(original.size == expected)
            out = BytesIO()
            with original.convert("RGB") as rgb:
                if rect is not None:
                    require(inside(list(rect), [0, 0, *expected]))
                    with rgb.crop(rect) as region:
                        region.save(out, format="PNG")
                else:
                    rgb.save(out, format="PNG")
            return out.getvalue()


def page_digest(page) -> str:
    return sha256(render(page)).hexdigest()
