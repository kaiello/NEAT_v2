"""R01–R03/R08. Synthetic editions and independently authored passage anchors."""
from hashlib import sha256
from io import BytesIO

from neat.core import canonical, require


def _pdf(pages: list[list[str]], padding_mib: int) -> bytes:
    from reportlab.pdfgen.canvas import Canvas

    buf = BytesIO()
    canvas = Canvas(buf, pagesize=(240, 132), invariant=1, pageCompression=0)
    for page, lines in enumerate(pages, 1):
        if page == 1 and padding_mib:
            # Inert 128-byte comments grow the original without changing the rendered page.
            canvas.addLiteral(("%" + "x"*126 + "\n") * (padding_mib * 8192))
        canvas.setFont("Helvetica", 11)
        for i, text in enumerate(lines):
            canvas.drawString(16, 105 - 32*i, text)
        canvas.showPage()
    canvas.save()
    return buf.getvalue()


def fixture(large: bool = False) -> tuple[bytes, dict[tuple[str, str], tuple[dict, bytes]]]:
    require(type(large) is bool)
    members, pdfs = [], {}
    for name, edition, version, padding, definitions in (
        ("atlas", "r1", "printing-1", 3, [("L1", "L1: Blue strip.")]),
        ("atlas", "r2", "printing-2", 16, [("L1", "L1: Green strip.")]),
        ("guide", "r3", "printing-3", 0, [("G2", "G2: See L1 in atlas r2 printing-2."), ("G3", "G3: Red strip.")]),
    ):
        pages = [["Page 1", "Sample strips."], ["Page 2", *(quote for _, quote in definitions)]]
        pdf = _pdf(pages, padding if large else 0)
        digest = sha256(pdf).hexdigest()
        source = dict(key=f"sources/rig/{edition}/{name}.pdf", version=version, sha256=digest)
        pdfs[source["key"], version] = (dict(source), pdf)
        transcript = sha256()
        for n, lines in enumerate(pages, 1):
            transcript.update(canonical([n, str(n), "native", lines]) + b"\n")
        assets = []
        for line, (key, quote) in enumerate(definitions, 2):
            part = dict(page=2, label="2", line=line, method="native", quote=quote,
                        role="passage", occurrence=None, region=None)
            assets.append(dict(key=key, kind="definition", parts=[part]))
        doc = dict(source=source, pages=2, size=len(pdf), transcript=transcript.hexdigest(), assets=assets)
        members.append(dict(schema="qualified/v3", scope="rig", edition=edition, documents={name: doc}, links=[]))
    link = dict(source=dict(document="guide", edition="r3", version="printing-3", key="G2"),
                target=dict(document="atlas", edition="r2", version="printing-2", key="L1"))
    return canonical(dict(schema="editions/v1", scope="rig", members=members, links=[link])), pdfs


def opened(pdfs: dict, ref: dict) -> tuple[dict, BytesIO]:
    observed, data = pdfs[ref["key"], ref["version"]]
    return dict(observed), BytesIO(data)
