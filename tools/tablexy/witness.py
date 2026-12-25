"""Independent readback of the six-page synthetic fixture only. No review authority."""
from io import BytesIO
import subprocess
from typing import Literal
from xml.etree import ElementTree

from PIL import Image, ImageOps

from neat import extract
from neat.core import require
from . import fixture as f

SCALE = 3
CAPTION_BOX = (30, 50, 510, 100)
NOTE_BOX = (25, 445, 154, 475)
RULE_BOX = (154, 445, 435, 475)


def _run(raw: bytes, *args: str) -> bytes:
    return subprocess.run(args, input=raw, capture_output=True, timeout=20, check=True).stdout


def _words(raw: bytes, n: int) -> list:
    xml = _run(raw, "pdftotext", "-f", str(n), "-l", str(n), "-bbox", "-cropbox", "-", "-")
    return [(*(float(w.get(k)) for k in ("xMin", "yMin", "xMax", "yMax")), w.text)
            for w in ElementTree.fromstring(xml).findall(".//{*}word")]


def _ocr(tile: Image.Image) -> str:
    stream = BytesIO()
    with ImageOps.expand(tile, 12, fill=255) as padded:
        padded.save(stream, format="PNG")
    return _run(stream.getvalue(), "tesseract", "stdin", "stdout", "--tessdata-dir",
                extract._english_data(), "-l", "eng", "--dpi", str(72*SCALE), "--psm", "7").decode().strip()


def _read(im: Image.Image, words: list | None, box: tuple, literal: str) -> None:
    l, t, r, b = box
    with im.crop((l*SCALE+5, t*SCALE+5, r*SCALE-5, b*SCALE-5)) as tile:
        # No OCR output is not sufficient proof of a printed blank.
        require((tile.getextrema()[0] == 255) == (literal == ""))
        if words is None:
            if literal:
                require(_ocr(tile) == literal)
        else:
            inside = [w for w in words if l <= w[0] < w[2] <= r and t <= w[1] < w[3] <= b]
            require(" ".join(w[-1] for w in sorted(inside)) == literal)
            for w in inside:
                words.remove(w)


def _rules(im: Image.Image, cells: dict) -> None:
    """Check each elementary edge, including open corners and absent internal rules."""
    for vertical, xs, ys in ((True, f.X, f.Y), (False, f.Y, f.X)):
        for x in xs:
            for a, b in zip(ys, ys[1:]):
                expected = any((x in (l, r) and t <= a < b <= bottom if vertical else
                                x in (t, bottom) and l <= a < b <= r)
                               for _, (l, t, r, bottom) in cells.values())
                u, v, p = a*SCALE+5, b*SCALE-5, x*SCALE
                with im.crop((p, u, p+1, v) if vertical else (u, p, v, p+1)) as strip:
                    dark = sum(strip.histogram()[:128]) / (v-u)
                    require(dark > .95 if expected else dark < .5)


def check_original(raw: bytes, *, competing: bool | Literal["punctuated"] = False) -> None:
    """Reopen only the locally reproducible original with a second renderer."""
    require(type(raw) is bytes and raw == f.generate(competing=competing))
    for n, caption in f.CAP.items():
        words = _words(raw, n) if n in (4, 5) else None
        pgm = _run(raw, "pdftoppm", "-f", str(n), "-l", str(n), "-singlefile", "-gray",
                   "-hide-annotations", "-r", str(72*SCALE), "-")
        with Image.open(BytesIO(pgm), formats=("PPM",)) as im:
            require(im.size == tuple(d*SCALE for d in f.SIZE) and im.mode == "L")
            _read(im, words, CAPTION_BOX, caption)
            _read(im, words, (30, 565, 180, 600), f"Page S-{n}")
            if n not in f.DATA:
                continue
            cells = f.truth(n, competing=competing)
            _rules(im, cells)
            for literal, box in cells.values():
                _read(im, words, box, literal)
            _read(im, words, NOTE_BOX, f.NOTE if n == 4 else "")
            _read(im, words, RULE_BOX, f.SPAN_RULE if n == 4 else "")
            if competing and n == 4:
                _read(im, words, (f.X[-2], f.Y[2], f.X[-1], f.Y[3]), "")
            if n == 5:
                _read(im, words, (f.X[-2], f.Y[-2], f.X[-1], f.Y[-1]), "")
            require(not words)
