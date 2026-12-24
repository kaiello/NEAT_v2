"""R71. Pin PDFium substitution in dedicated synthetic processes only."""
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from ctypes import byref, c_size_t, c_ubyte, create_string_buffer
from hashlib import sha256
from multiprocessing import get_context
import sys

from neat.core import canonical, require
from tools.etl import pipeline


_ENGINE = ("4.30.0", "126.0.6462.0")
_EXPECTED = (*_ENGINE, b"Chrom Sans OTF", 0,
             "a02339e95d20db14cbdfc1c6baf359cd36a091d5434925c3a4040f60e1a1af9e",
             "3841f25fae9d7d5ed27ebf4246e7a1121dafa14c0aefb0d984214a8d14a3859f")
_active = False


def verify(observed: tuple) -> None:
    if observed != _EXPECTED:
        raise ValueError("unsupported synthetic PDF rendition (r71-builtin-v1)")


def _probe() -> tuple:
    import pypdfium2 as pdf
    from pypdfium2.version import PDFIUM_INFO, PYPDFIUM_INFO
    from neat.fixtures import _draw

    engine = str(PYPDFIUM_INFO), str(PDFIUM_INFO)
    require(engine == _ENGINE)
    # PDFium 6462 removes the system mapper on NULL. This is process-wide.
    raw = pdf.raw
    raw.FPDF_SetSystemFontInfo(None)
    line = "Rendition 17: Plain type."
    data = _draw([("R", [line])])
    with closing(pdf.PdfDocument(data)) as doc, closing(doc[0]) as page, closing(page.get_textpage()) as text:
        with closing(text.search(line, match_case=True)) as search:
            start, count = search.get_next()
            require(count == len(line) and search.get_next() is None)
        boxes = [text.get_charbox(i) for i in range(start, start + count)]
        _, body = page.get_objects(filter=[raw.FPDF_PAGEOBJ_TEXT])
        font = raw.FPDFTextObj_GetFont(body)
        name, size = create_string_buffer(64), c_size_t()
        require(font and raw.FPDFFont_GetFontName(font, name, len(name)))
        require(raw.FPDFFont_GetFontData(font, None, 0, byref(size)) and size.value == 15025)
        buf = (c_ubyte * size.value)()
        require(raw.FPDFFont_GetFontData(font, buf, len(buf), byref(size)) and size.value == len(buf))
        return (*engine, name.value, raw.FPDFFont_GetIsEmbedded(font),
                sha256(buf).hexdigest(), sha256(canonical(boxes)).hexdigest())


def install() -> None:
    """Run once at process startup. Never change a pre-existing PDF session."""
    global _active
    if _active:
        return
    if "pypdfium2" in sys.modules:
        raise RuntimeError("start a fresh synthetic process before PDFium initialization")
    verify(_probe())
    _active = True


def workers(count: int) -> ProcessPoolExecutor:
    if not _active:
        return pipeline.processes(count)
    require(type(count) is int and count in (1, 2))
    return ProcessPoolExecutor(max_workers=count, mp_context=get_context("spawn"), initializer=install)
