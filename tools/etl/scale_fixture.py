"""R01–R04, R61–R67. Self-authored synthetic speckle atlas for the capacity run."""
from io import BytesIO
from random import Random

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas


def labels() -> list[str | None]:
    return [None] * 3 + [f"G-{i}" for i in range(1, 188)]


def captions() -> dict[int, str]:
    rows = {}
    for i in range(1, 63):
        page = 3 * i + 1
        rows[page] = f"Figure F{i}: Speckle plate."
        if i <= 24:
            rows[page + 1] = f"Figure F{i} (continued): Second exposure."
    for i, page in enumerate((80, 92, 104, 116, 128, 134, 146, 158, 170, 182, 190), 1):
        rows[page] = f"Table T{i}: Plate grid."
        if i <= 5:
            rows[page + 1] = f"Table T{i} (continued): Second grid."
    return dict(sorted(rows.items()))


def terms(page: int) -> list[str]:
    if type(page) is not int or not 1 <= page <= 190:
        raise ValueError("physical page outside synthetic atlas")
    if page == 1:
        return []
    # Spread 1,588 unique glossary lines across the 189 native pages.
    start = (page - 2) * 1588 // 189
    stop = (page - 1) * 1588 // 189
    return [f"Lumet {i:04}: Light sample from tile {i:04}." for i in range(start + 1, stop + 1)]


def _plate(canvas: Canvas, page: int, caption: str) -> None:
    if caption.startswith("Figure"):
        # Each visible grayscale field contributes real image bytes to the PDF.
        pixels = Random(page).randbytes(256 * 144)
        image = Image.frombytes("L", (256, 144), pixels)
        canvas.drawImage(ImageReader(image), 52, 48, 256, 144)
    else:
        canvas.setFillColorRGB(.75, .85, .90)
        canvas.rect(52, 48, 256, 144, fill=1, stroke=0)
        canvas.grid([52, 116, 180, 244, 308], [48, 84, 120, 156, 192])
        canvas.setFillColorRGB(0, 0, 0)
    canvas.drawCentredString(180, 25, caption)


def pdf() -> bytes:
    out = BytesIO()
    canvas = Canvas(out, pagesize=(360, 408), invariant=1, pageCompression=1)
    canvas.setTitle("Synthetic speckle atlas")
    cover = Image.new("L", (1080, 1224), 255)
    ImageDraw.Draw(cover).text((540, 612), "SAMPLE ATLAS", anchor="mm", fill=0,
                               font=ImageFont.load_default(size=92))
    canvas.drawImage(ImageReader(cover), 0, 0, 360, 408)
    canvas.showPage()
    plates = captions()
    for page, label in enumerate(labels()[1:], 2):
        canvas.setFont("Helvetica", 11)
        if label:
            canvas.drawString(40, 384, "Page " + label)
        for row, line in enumerate(terms(page)):
            canvas.drawString(40, 358 - row * 18, line)
        if page in plates:
            _plate(canvas, page, plates[page])
        canvas.showPage()
    canvas.save()
    return out.getvalue()
