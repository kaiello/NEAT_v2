"""R61. Bounded text and visible ink observations from the original display."""
from contextlib import closing
from ctypes import c_double, c_float, c_int
from io import BytesIO
from math import ceil
import subprocess

from PIL import Image
import pypdfium2 as pdfium

from neat import extract
from neat.core import require
from .contract import parse
from .geometry import Box, inside, pixels, point, size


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


def _columns(words):
    """Split repeated caption starts only across a clear gap in the OCR line."""
    starts = [i for i, (word, _) in enumerate(words)
              if word.casefold() in ("figure", "fig.", "table")]
    if len(starts) < 2 or starts[0] != 0:
        return [words]
    columns, right = [], None
    for i, end in zip(starts, starts[1:] + [len(words)]):
        column = words[i:end]
        if not parse(" ".join(word for word, _ in column)):
            return None
        left = min(rect[0] for _, rect in column)
        height = max(rect[3]-rect[1] for _, rect in column)
        if right is not None and left - right < 2*height:
            return None
        right = max(rect[2] for _, rect in column)
        columns.append(column)
    return columns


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
        columns = _columns(words)
        if columns is None:
            out.append(dict(text=" ".join(word for word, _ in words), box=None))
            continue
        for column in columns:
            a, b, c, d = zip(*(rect for _, rect in column))
            box = _native(page, *expected, [min(a), min(b), max(c), max(d)])
            out.append(dict(text=" ".join(word for word, _ in column), box=box))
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
    with image.point(lambda v: int(v < 248)) as mask:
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


def _carrier(shapes, kind, w, h):
    indices = [i for i, s in enumerate(shapes)
               if s["kind"] == kind and s["pixels"]
               and s["pixels"][2]-s["pixels"][0] >= w*.40
               and s["pixels"][3]-s["pixels"][1] >= h*.20]
    return indices[0] if len(indices) == 1 else None


def _spanning_outline(page, box: Box) -> bool:
    """A single closed contour can bound internal details. Ignore rectangular carriers."""
    api = pdfium.raw
    for obj in page.get_objects(max_depth=1):
        if obj.type != api.FPDF_PAGEOBJ_PATH or list(obj.get_pos()) != box:
            continue
        fill, stroke = c_int(), c_int()
        if not (api.FPDFPath_GetDrawMode(obj, fill, stroke) and fill.value and stroke.value):
            continue
        count = api.FPDFPath_CountSegments(obj)
        if not 4 <= count <= 256:
            continue
        segments = [api.FPDFPath_GetPathSegment(obj, i) for i in range(count)]
        types = [api.FPDFPathSegment_GetType(s) for s in segments]
        if (types[0] != api.FPDF_SEGMENT_MOVETO or types.count(api.FPDF_SEGMENT_MOVETO) != 1
                or api.FPDF_SEGMENT_BEZIERTO not in types):
            continue
        ends = []
        for segment in (segments[0], segments[-1]):
            x, y = c_float(), c_float()
            require(api.FPDFPathSegment_GetPoint(segment, x, y))
            ends.append((x.value, y.value))
        if ends[0] == ends[1] or api.FPDFPathSegment_GetClose(segments[-1]):
            return True
    return False


def graphic_ink(page, grey: Image.Image) -> Image.Image:
    """Exclude native text and unexamined form contents from evidence of visible ink."""
    w, h = grey.size
    remaining = 4*w*h
    api = pdfium.raw
    if not 0 <= api.FPDFPage_CountObjects(page) <= 8192:
        return Image.new("L", (w, h))
    mask = grey.point(lambda v: int(v < 248))
    for obj in page.get_objects(filter=[api.FPDF_PAGEOBJ_TEXT, api.FPDF_PAGEOBJ_FORM], max_depth=1):
        left, bottom, right, top = obj.get_pos()
        a, b = point(page, left, bottom)
        c, d = point(page, right, top)
        # Axis-aligned bounds stay axis-aligned through all four page rotations.
        l, t = max(0, min(a, c)-1), max(0, min(b, d)-1)
        r, end = min(w, max(a, c)+1), min(h, max(b, d)+1)
        if l >= r or t >= end:
            continue
        remaining -= (r-l)*(end-t)
        if remaining < 0:
            mask.paste(0, (0, 0, w, h))
            break
        mask.paste(0, (l, t, r, end))
    return mask


class Support:
    """Bound work on overlapping placements in a single original display frame."""

    def __init__(self, grey: Image.Image, ink: Image.Image):
        self.grey = grey
        self.ink = ink
        self.remaining = 4 * grey.width * grey.height
        self.ranges = {}
        self.spans = {}

    def continuous(self, rect) -> bool:
        """Require ink in every interior row and column. Allow one pixel for stroke bounds."""
        if not rect or not inside(rect, [0, 0, *self.ink.size]):
            return False
        key = tuple(rect)
        if key not in self.spans:
            l, t, r, b = key
            self.remaining -= (r-l)*(b-t)
            if self.remaining < 0 or min(r-l, b-t) <= 2:
                return False
            with self.ink.crop(key) as mask:
                self.spans[key] = all(all(axis[1:-1]) for axis in mask.getprojection())
        return self.spans[key]

    def supported(self, shape: dict, placements: list[dict]) -> bool:
        if shape["kind"] == "foreground" and "members" in shape:
            # Existing split-band proposals already identify the separate bodies.
            return all(self.continuous(placements[i]["pixels"])
                       for i in [shape["carrier"], *shape["members"]])
        return self.continuous(shape["pixels"])

    def extent(self, rect) -> tuple[int, int] | None:
        key = tuple(rect)
        if key not in self.ranges:
            l, t, r, b = key
            self.remaining -= (r-l)*(b-t)
            if self.remaining < 0:
                return None
            with self.grey.crop(key) as body:
                self.ranges[key] = body.getextrema()
        return self.ranges[key]

    def located(self, rect) -> bool:
        levels = self.extent(rect)
        if levels is None or levels[0] >= 248:
            return False
        lo, hi = levels
        if hi != lo:
            return True
        # A solid swatch may be identifiable on the page only by its
        # perimeter. Require contrast on all four sides. Never crop it.
        l, t, r, b = rect
        if l == 0 or t == 0 or r == self.grey.width or b == self.grey.height:
            return False
        for strip in ((l-1, t, l, b), (r, t, r+1, b), (l, t-1, r, t), (l, b, r, b+1)):
            border = self.extent(strip)
            if border is None or not (border[0] >= hi+8 or border[1] <= lo-8):
                return False
        return True


def competing(page, support: Support, shapes: list[dict], options: list[int]) -> bool:
    """A common background cannot turn substantial separate bodies into one plate."""
    def area(box):
        return (box[2]-box[0]) * (box[3]-box[1])

    if any(shapes[i]["kind"] != "vector" for i in options):
        return False
    # Check only the direct neighbor or the one possible visible-band carrier.
    index = options[0] if len(options) == 1 else _carrier(shapes, "vector", *size(page))
    if index is None:
        return len(options) > 1
    group = shapes[index]
    if len(options) > 1:
        # Only small neighbors can still qualify under subordinate().
        if any(area(shapes[i]["pixels"]) > .25*area(group["pixels"]) for i in options):
            return True
    parts = []
    for box in group["components"]:
        if box == group["box"] or min(box[2]-box[0], box[3]-box[1]) < 24:
            continue
        levels = support.extent(pixels(page, box))
        if levels is None:
            return True
        if levels[0] < 248:
            parts.append(box)
    if len(parts) < 2:
        return False
    dominant = max(parts, key=area)
    # A background can inherit ink from distant children. It cannot raise
    # the size cutoff for its competitors without support across both axes.
    if not support.continuous(pixels(page, dominant)):
        return True
    largest = area(dominant)
    # Multiple neighbors still need the separate band and subordinate tests.
    if (len(options) > 1 and largest <= .25*area(group["box"])
            and _spanning_outline(page, group["box"])):
        return False
    bodies = [b for b in parts if area(b) > .25*largest]
    # All bodies are visible before ranking or testing separation. If any
    # pair has a gap, min(end) and max(start) have at least that gap.
    for axis in (0, 1):
        first = min(bodies, key=lambda b: b[axis+2])
        last = max(bodies, key=lambda b: b[axis])
        if last[axis] - first[axis+2] > 1:
            return True
    return False


def visible_band(page, grey: Image.Image, shapes: list[dict], scan: bool) -> dict | None:
    """Propose an ink extent only when it has a unique, dominant carrier."""
    if page.get_rotation():
        return None
    w, h = grey.size
    index = _carrier(shapes, "raster" if scan else "vector", w, h)
    if index is None:
        return None
    x, y, right, bottom = shapes[index]["pixels"]
    bands = [rect for rect in _bands(grey)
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
