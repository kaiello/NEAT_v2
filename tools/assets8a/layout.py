"""R61. Bounded text and visible ink observations from the original display."""
from contextlib import closing
from ctypes import c_double
from io import BytesIO
from math import ceil
import subprocess

from PIL import Image
import pypdfium2 as pdfium

from neat import extract
from neat.core import require
from .geometry import Box, inside, pixels


def _native(page, width, height, rect) -> Box:
    # Use dimensions of the specific original raster (OCR and preview differ).
    require(inside(rect, [0, 0, width, height]))
    points = []
    for x, y in (rect[:2], rect[2:]):
        a, b = c_double(), c_double()
        require(pdfium.raw.FPDF_DeviceToPage(page, 0, 0, width, height, 0, x, y, a, b))
        points.append((a.value, b.value))
    xs, ys = zip(*points)
    box = [min(xs), min(ys), max(xs), max(ys)]
    require(inside(box, page.get_bbox()))
    return box


def ocr_lines(page) -> list[dict]:
    """Like native fallback, request word positions for caption candidates."""
    expected = tuple(ceil(x * extract.SCALE) for x in page.get_size())
    require(max(expected) <= 4800 and expected[0]*expected[1] <= 16_000_000)
    stream = BytesIO()
    with closing(page.render(scale=extract.SCALE, grayscale=True, may_draw_forms=False,
                             draw_annots=False)) as bitmap:
        with bitmap.to_pil() as image:
            require(image.size == expected)
            image.save(stream, format="PNG")
    result = subprocess.run(
        ["tesseract", "stdin", "stdout", "--tessdata-dir", extract._english_data(),
         "-l", "eng", "--dpi", str(extract.DPI), "--psm", "6", "-c", "tessedit_create_tsv=1"],
        input=stream.getvalue(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True, timeout=20)
    require(len(result.stdout) <= 4*1024*1024)
    lines = {}
    for row in result.stdout.decode("utf-8").splitlines()[1:]:
        cells = row.split("\t", 11)
        require(len(cells) == 12 and cells[1] == "1")
        if cells[0] != "5" or not cells[-1].strip():
            continue
        left, top, w, h = map(int, cells[6:10])
        rect = [left, top, left+w, top+h]
        require(inside(rect, [0, 0, *expected]))
        lines.setdefault(tuple(cells[2:5]), []).append((cells[-1].strip(), rect))
    out = []
    for words in lines.values():
        a, b, c, d = zip(*(rect for _, rect in words))
        box = _native(page, *expected, [min(a), min(b), max(c), max(d)])
        out.append(dict(text=" ".join(word for word, _ in words), box=box))
    require(len(out) <= 2048 and sum(len(x["text"]) for x in out) <= 64000)
    return out


def footer(page) -> str | None:
    """A single separated outer number. Never infer a label from the page index."""
    if page.get_rotation():
        return None
    l, b, r, t = page.get_bbox()
    chars = []
    with closing(page.get_textpage()) as tp:
        for i in range(tp.count_chars()):
            char = chr(pdfium.raw.FPDFText_GetUnicode(tp, i))
            if not char.isprintable() or char.isspace():
                continue
            x, y, right, top = tp.get_charbox(i)
            if l <= x < right <= r and b <= y < top <= b + .10*(t-b):
                chars.append((x, right, y, top, char))
    if not chars or len(chars) > 512:
        return None
    # Only the bottommost text baseline. Split on gaps comparable to a full digit.
    low = min(c[2] for c in chars)
    groups = []
    for x, end, y, top, char in sorted(chars):
        if y > low + .5*(top-y):
            continue
        if not groups or x-groups[-1][1] >= .8*(top-y):
            groups.append([x, end, char])
        else:
            groups[-1][1] = max(groups[-1][1], end)
            groups[-1][2] += char
    values = [s for x, end, s in groups if s.isascii() and s.isdigit() and len(s) <= 5
              and (end < l + .2*(r-l) or x > r - .2*(r-l))]
    return values[0] if len(values) == 1 else None


def _bands(image):
    # Row projection on original ink. Do not bridge distinct horizontal panels.
    with image.convert("L") as grey, grey.point(lambda v: int(v < 248)) as mask:
        rows = []
        for i, ink in enumerate(mask.getprojection()[1]):
            if ink:
                if not rows or i-rows[-1][1] >= 12:
                    rows.append([i, i+1])
                rows[-1][1] = i+1
        for top, bottom in rows:
            if bottom-top < image.height * .20:
                continue
            with mask.crop((0, top, image.width, bottom)) as area:
                l, _, r, _ = area.getbbox()
                columns = area.getprojection()[0]
                if r-l >= image.width*.40 and not any(
                        not any(columns[x:x+24]) for x in range(l, r-23)):
                    yield [l, top, r, bottom]


def visible_band(page, png: bytes, shapes: list[dict], scan: bool) -> dict | None:
    """Propose an ink extent only when it has a unique, dominant carrier."""
    if page.get_rotation():
        return None
    with Image.open(BytesIO(png)) as image:
        w, h = image.size
        carriers = [(i, s["pixels"]) for i, s in enumerate(shapes)
                    if s["kind"] == ("raster" if scan else "vector") and s["pixels"]
                    and s["pixels"][2]-s["pixels"][0] >= w*.40
                    and s["pixels"][3]-s["pixels"][1] >= h*.20]
        if len(carriers) != 1:
            return None
        index, (x, y, right, bottom) = carriers[0]
        bands = [rect for rect in _bands(image)
                 if min(rect[2], right)-max(rect[0], x) >= .8*(rect[2]-rect[0])
                 and min(rect[3], bottom)-max(rect[1], y) >= .65*(rect[3]-rect[1])]
    if len(bands) != 1:
        return None
    rect, = bands
    box = _native(page, w, h, rect)
    if list(pixels(page, box)) != rect:
        return None
    return dict(kind="foreground", box=box, pixels=rect, carrier=index)


def subordinate(band: dict, shapes: list[dict], options: list[int]) -> bool:
    """Are all competing caption neighbors small parts of a supported vector band?"""
    index = band["carrier"]
    body = shapes[index]
    if body["kind"] != "vector" or len(options) < 2 or index in options:
        return False
    l, t, r, b = band["pixels"]
    x, y, right, bottom = body["pixels"]
    area = (right-x)*(bottom-y)
    for i in options:
        candidate = shapes[i]
        rect = candidate["pixels"]
        if candidate["kind"] != "vector" or not inside(rect, [l-2, t-2, r+2, b+2]):
            return False
        if (rect[2]-rect[0])*(rect[3]-rect[1]) > .25*area:
            return False
    return True
