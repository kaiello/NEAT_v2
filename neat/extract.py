"""R01/R02. Extract complete, ordered page evidence inside the ingest image."""
from contextlib import closing
from io import BytesIO
from hashlib import sha256
import os
from pathlib import Path
import re
import shutil
from math import ceil
import subprocess


DPI = 240
SCALE = DPI / 72
_MARKER = re.compile(r"(?i)page\b")


def _lines(text: str) -> list[str]:
    if "\x00" in text or "\ufffd" in text:
        raise ValueError("unreadable text")
    return [line.strip() for line in text.splitlines() if line.strip()]


ENG = "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"


def _english_data():
    configured = os.environ.get("TESSDATA_PREFIX")
    if configured:
        folder = Path(configured)
    elif os.name == "nt":
        binary = shutil.which("tesseract")
        if not binary:
            raise ValueError("missing tesseract")
        folder = Path(binary).parent / "tessdata"
    else:
        folder = Path("/usr/share/tesseract-ocr/5/tessdata")
    model = folder / "eng.traineddata"
    if sha256(model.read_bytes()).hexdigest() != ENG:
        raise ValueError("unapproved English trained data")
    return str(folder)


def _ocr(page) -> list[str]:
    # The rendered image contains only original page content, without forms
    # or annotations. No document bytes or filenames enter command arguments.
    stream = BytesIO()
    with closing(page.render(scale=SCALE, grayscale=True, may_draw_forms=False,
                             draw_annots=False)) as bitmap:
        with bitmap.to_pil() as image:
            image.save(stream, format="PNG")
    result = subprocess.run(
        ["tesseract", "stdin", "stdout", "--tessdata-dir", _english_data(),
         "-l", "eng", "--dpi", str(DPI), "--psm", "6"],
        input=stream.getvalue(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        check=True, timeout=20,
    )
    return _lines(result.stdout.decode("utf-8"))


def _pages(raw: bytes) -> list[dict]:
    # Keep native dependencies out of the reader and publication packages.
    import pypdfium2 as pdfium
    from docling_parse.pdf_parser import DoclingPdfParser

    with closing(pdfium.PdfDocument(raw)) as doc:
        if (not 1 <= len(doc) <= 16
                or pdfium.raw.FPDF_GetSecurityHandlerRevision(doc) != -1
                or not pdfium.raw.FPDF_DocumentHasValidCrossReferenceTable(doc)):
            raise ValueError("unsupported PDF")
        # Check all page budgets before starting any rasterization or OCR.
        for index in range(len(doc)):
            width, height = (ceil(points * SCALE) for points in doc.get_page_size(index))
            if min(width, height) < 1 or max(width, height) > 4800 or width * height > 16_000_000:
                raise ValueError("page outside raster budget")

        native = DoclingPdfParser().load(BytesIO(raw))
        try:
            if native.number_of_pages() != len(doc):
                raise ValueError("page count disagreement")
            pages = []
            for index in range(len(doc)):
                # Docling is one-based. PDFium and the source manifest are zero-based.
                parsed = native.get_page(index + 1, keep_bitmaps=False, keep_chars=False,
                                         keep_lines=False, create_words=False)
                lines = _lines("\n".join(cell.text for cell in parsed.textline_cells))
                method = "native"
                if not lines or all(_MARKER.match(line) for line in lines):
                    with closing(doc[index]) as page:
                        scan = _ocr(page)
                    if lines:
                        # A stamp is metadata. Recover only the scanned body,
                        # never conceal a second stamp or guess a missing body.
                        printed = [s for s in scan if _MARKER.match(s)]
                        if (len(lines) != 1 or printed not in ([], lines)
                                or len(scan) == len(printed)):
                            raise ValueError("inconsistent stamped page")
                        if not printed:
                            scan = lines + scan
                    lines = scan
                    method = "ocr"
                if not lines or sum(map(len, lines)) > 64_000:
                    raise ValueError("empty or excessive page text")
                pages.append({"method": method, "lines": lines})
            return pages
        finally:
            native.unload()


def extract(raw: bytes) -> list[dict]:
    """Return all pages or fail the edition. Never skip or renumber a page."""
    if (not isinstance(raw, bytes) or len(raw) > 3 * 1024 * 1024
            or not raw.startswith(b"%PDF-") or not raw.rstrip().endswith(b"%%EOF")):
        raise ValueError("invalid PDF envelope")
    try:
        return _pages(raw)
    except Exception:
        # Decoder and OCR errors can contain source text or local paths.
        raise ValueError("PDF extraction failed") from None
