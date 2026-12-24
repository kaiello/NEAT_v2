"""Card 8A. Original public drawings of a fictional reading pavilion.

Gold is independent of the renderer. A box bounds the pictured plate or ruled
grid, excluding the caption, in unrotated PDF user space (bottom-left, points).
An entire scanned sheet is a carrier, not the smaller depicted plate. None
means a real caption has no unique locatable plate. Only declared captions
are targets. The header ornament and unsigned studies are not targets.
"""
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas


def gold(edition: str = "r1") -> list[dict]:
    """Physical pages are one-based. The L-0 insertion in r2 preserves every plate ID."""
    if edition not in ("r1", "r2"):
        raise ValueError("unknown pavilion edition")
    truth = [
        (1, "figure", "A1", "Figure A1: Reading pavilion entrance.", [60, 90, 420, 290], False),
        (2, "figure", "A1", "Figure A1 (continued): Courtyard doorway.", [60, 90, 420, 290], True),
        (3, "figure", "B2", "Figure B2: Arcade bay.", [36, 96, 228, 288], False),
        (3, "figure", "B3", "Figure B3: Garden bay.", [252, 96, 444, 288], False),
        (4, "table", "T4", "Table T4: Joinery schedule.", [48, 104, 432, 280], False),
        (5, "figure", "C5", "Figure C5: Porch canopy.", [60, 90, 420, 290], False),
        (6, "figure", "C6", "Figure C6: Timber opening.", [60, 90, 420, 290], False),
        (7, "figure", "D7", "Figure D7: Paired arches.", [140, 120, 310, 420], False),
        (8, "figure", "U8", "Figure U8: Porch detail.", None, False),
        (8, "figure", "U9", "Figure U9: Clerestory plan.", None, False),
        (9, "figure", "E9", "Figure E9: Arcade entrance.", [60, 90, 420, 290], False),
    ]
    return [dict(page=n + int(edition == "r2"), kind=kind, name=name, caption=caption,
                 box=box, continued=continued, label=f"L-{n}")
            for n, kind, name, caption, box, continued in truth]


SIZE = (480, 400)
INK = "#173947"
TEAL = "#216E68"
BRICK = "#B55D37"
MINT = "#E1EEE9"
SAND = "#F4E7CF"


def _heading(pdf: Canvas, label: str, title: str) -> None:
    pdf.setFillColor(HexColor(INK))
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(36, 350, "Page " + label)
    pdf.setFillColor(HexColor(TEAL))
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawRightString(414, 351, title)


def _caption(pdf: Canvas, text: str, x: int = 240, y: int = 62) -> None:
    pdf.setFillColor(HexColor(INK))
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawCentredString(x, y, text)


def _elevation(pdf: Canvas, courtyard: bool) -> None:
    """Native paths only in the elevation. The small raster at top right is decorative."""
    if courtyard:
        _heading(pdf, "L-2", "LINDEN PAVILION   /   COURTYARD")
    else:
        _heading(pdf, "L-1", "LINDEN PAVILION   /   ENTRANCE")
        emblem = Image.new("RGB", (72, 72), TEAL)
        pen = ImageDraw.Draw(emblem)
        pen.polygon([(36, 7), (65, 36), (36, 65), (7, 36)], fill=SAND)
        pen.ellipse((24, 24, 48, 48), fill=BRICK)
        pdf.drawImage(ImageReader(emblem), 426, 346, 18, 18)
    pdf.setFillColor(HexColor(MINT))
    pdf.rect(60, 90, 360, 200, fill=1, stroke=0)
    pdf.setStrokeColor(HexColor(INK))
    pdf.setLineWidth(2)
    pdf.setFillColor(HexColor(SAND))
    pdf.rect(98, 120, 284, 104, fill=1)
    pdf.setFillColor(HexColor(BRICK))
    if courtyard:
        pdf.rect(86, 224, 308, 18, fill=1)
    else:
        roof = pdf.beginPath()
        roof.moveTo(84, 224)
        roof.lineTo(240, 266)
        roof.lineTo(396, 224)
        roof.close()
        pdf.drawPath(roof, fill=1)
    pdf.setFillColor(HexColor(TEAL))
    pdf.rect(211, 120, 58, 86, fill=1)
    pdf.line(240, 120, 240, 206)
    pdf.setFillColor(HexColor("#FFFFFF"))
    for x in (122, 292):
        pdf.rect(x, 148, 66, 50, fill=1)
        pdf.line(x, 173, x + 66, 173)
        pdf.line(x + 33, 148, x + 33, 198)
    pdf.line(77, 120, 403, 120)
    _caption(pdf, "Figure A1 (continued): Courtyard doorway." if courtyard
             else "Figure A1: Reading pavilion entrance.")
    pdf.showPage()


def _arches(width: int, height: int, count: int) -> Image.Image:
    pic = Image.new("RGB", (width * 3, height * 3), SAND)
    pen = ImageDraw.Draw(pic)
    w, h = pic.size
    r = min(w // (3 * count), h // 3)
    for i in range(count):
        x, y = (2 * i + 1) * w // (2 * count), h // 2
        pen.pieslice((x-r, y-r, x+r, y+r), 180, 360, fill=TEAL)
        pen.rectangle((x-r, y, x+r, h-72), fill=TEAL)
        pen.line((x, y-r, x, h-72), fill=SAND, width=8)
        pen.line((x-r, y, x+r, y), fill=SAND, width=8)
        pen.rectangle((x-r-20, h-72, x+r+20, h-52), fill=BRICK)
    return pic


def _bays(pdf: Canvas) -> None:
    _heading(pdf, "L-3", "LINDEN PAVILION   /   WINDOW BAYS")
    # Deliberately reuse one XObject at two different placements.
    bay = ImageReader(_arches(192, 192, 1))
    pdf.drawImage(bay, 36, 96, 192, 192)
    pdf.drawImage(bay, 252, 96, 192, 192)
    _caption(pdf, "Figure B2: Arcade bay.", 132, 70)
    _caption(pdf, "Figure B3: Garden bay.", 348, 70)
    pdf.showPage()


def _schedule(pdf: Canvas) -> None:
    _heading(pdf, "L-4", "LINDEN PAVILION   /   MATERIALS")
    _caption(pdf, "Table T4: Joinery schedule.", y=302)
    pdf.setFillColor(HexColor(MINT))
    pdf.rect(48, 236, 384, 44, fill=1, stroke=0)
    pdf.setLineWidth(1)
    pdf.setStrokeColor(HexColor(TEAL))
    pdf.grid([48, 182, 310, 432], [104, 148, 192, 236, 280])
    pdf.setFillColor(HexColor(INK))
    rows = [("Component", "Timber", "Width"), ("Transom", "Oak", "95 mm"),
            ("Sill", "Ash", "125 mm"), ("Jamb", "Elm", "80 mm")]
    for i, row in enumerate(rows):
        pdf.setFont("Helvetica-Bold" if not i else "Helvetica", 14)
        for x, value in zip((62, 196, 324), row, strict=True):
            pdf.drawString(x, 253 - i * 44, value)
    pdf.showPage()


def _plate(marker: str) -> Image.Image:
    """All lettering here consists solely of pixels. No host-specific font files."""
    pic = Image.new("RGB", (1080, 600), MINT)
    pen = ImageDraw.Draw(pic)
    pen.text((540, 94), marker, font=ImageFont.load_default(size=67), fill=INK, anchor="mm")
    if marker == "STONE ARCH":
        pen.arc((256, 195, 824, 765), 180, 360, fill=TEAL, width=74)
        pen.rectangle((512, 186, 568, 279), fill=BRICK)
    else:
        for x in (289, 722):
            pen.rectangle((x, 282, x+69, 479), fill=TEAL)
        pen.rectangle((221, 228, 859, 286), fill=BRICK)
        if marker == "MAPLE CANOPY":
            pen.polygon([(141, 224), (241, 165), (839, 165), (939, 224)], fill="#CFB37A")
    pen.rectangle((174, 480, 906, 496), fill=INK)
    return pic


def _scan(pdf: Canvas, stamped: bool) -> None:
    page = Image.new("RGB", (1440, 1200), "white")
    pen = ImageDraw.Draw(page)
    if stamped:
        pdf.setFont("Helvetica-Bold", 16)
        pdf.setFillColor(HexColor(INK))
        pdf.drawString(36, 350, "Page L-9")
    else:
        pen.text((108, 150), "Page L-5", font=ImageFont.load_default(size=54), anchor="ls", fill=INK)
    page.paste(_plate("STONE ARCH" if stamped else "MAPLE CANOPY"), (180, 330))
    text = "Figure E9: Arcade entrance." if stamped else "Figure C5: Porch canopy."
    pen.text((720, 1014), text, font=ImageFont.load_default(size=60), anchor="ms", fill=INK)
    if stamped:
        # Keep the native marker visible above the scan with no second copy.
        pdf.drawImage(ImageReader(page.crop((0, 240, 1440, 1200))), 0, 0, 480, 320)
    else:
        pdf.drawImage(ImageReader(page), 0, 0, 480, 400)
    pdf.showPage()


def _mixed(pdf: Canvas) -> None:
    _heading(pdf, "L-6", "LINDEN PAVILION   /   TIMBER")
    pdf.drawImage(ImageReader(_plate("CEDAR LINTEL")), 60, 90, 360, 200)
    _caption(pdf, "Figure C6: Timber opening.")
    pdf.showPage()


def _rotated(pdf: Canvas) -> None:
    # Native MediaBox [0,0,440,540]. Viewer (x,y) maps to (420-y,30+x).
    pdf.setPageSize((540, 440))
    pdf.setPageRotation(90)
    pdf.setCropBox((20, 30, 420, 510))
    pdf.transform(0, 1, -1, 0, 420, 30)
    _heading(pdf, "L-7", "LINDEN PAVILION   /   EAST WALL")
    pdf.drawImage(ImageReader(_arches(300, 170, 2)), 90, 110, 300, 170)
    _caption(pdf, "Figure D7: Paired arches.", y=84)
    pdf.showPage()
    pdf.setPageRotation(0)
    pdf.setPageSize(SIZE)
    pdf.setCropBox(None)


def _missing(pdf: Canvas) -> None:
    _heading(pdf, "L-8", "LINDEN PAVILION   /   ARCHIVE NOTES")
    # Two equally plausible unsigned studies for U8. U9 has no surviving plate.
    for x, count in ((80, 1), (272, 2)):
        pdf.drawImage(ImageReader(_arches(128, 108, count)), x, 190, 128, 108)
    _caption(pdf, "Figure U8: Porch detail.", y=166)
    _caption(pdf, "Figure U9: Clerestory plan.", y=81)
    pdf.setFont("Helvetica-Oblique", 12)
    pdf.drawCentredString(240, 59, "This plate is missing from the archive.")
    pdf.showPage()


def fixture(edition: str = "r1") -> bytes:
    """Return one immutable-style synthetic PDF without writing to local storage."""
    if edition not in ("r1", "r2"):
        raise ValueError("unknown pavilion edition")
    buf = BytesIO()
    pdf = Canvas(buf, pagesize=SIZE, invariant=1, pageCompression=1)
    pdf.setTitle("Linden Pavilion / " + edition)
    if edition == "r2":
        _heading(pdf, "L-0", "LINDEN PAVILION   /   REVISION")
        pdf.setFont("Helvetica-Bold", 26)
        pdf.drawString(36, 224, "Linden Pavilion")
        pdf.setFillColor(HexColor(INK))
        pdf.setFont("Helvetica", 14)
        pdf.drawString(36, 186, "Second edition of the drawing register.")
        pdf.drawString(36, 160, "The original sheet labels are unchanged.")
        pdf.showPage()
    _elevation(pdf, False)
    _elevation(pdf, True)
    _bays(pdf)
    _schedule(pdf)
    _scan(pdf, False)
    _mixed(pdf)
    _rotated(pdf)
    _missing(pdf)
    _scan(pdf, True)
    pdf.save()
    return buf.getvalue()
