"""R01–R04/R07/R08. Benign generated PDF inputs for the opt-in local reader."""
from hashlib import sha256
from io import BytesIO
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from neat import core, extract
from tools.assets8a import portable
from . import editions, source_blocks, volumes
from .pipeline import Objects


def digest(data):
    return sha256(data).hexdigest()


def pdf_bytes(security="plain", lines=None, *, footer=None, hidden=False):
    from reportlab.lib.pdfencrypt import StandardEncryption
    from reportlab.pdfgen.canvas import Canvas

    encryption = None
    if security != "plain":
        # Only generate synthetic policy fixtures. No credentials go to a reader.
        encryption = StandardEncryption("fixture" if security == "password" else "",
                                        ownerPassword="fixture-owner", canCopy=int(security != "denied"),
                                        strength=40 if security == "r2" else 128)
    buf = BytesIO()
    writer = Canvas(buf, pagesize=(280, 210), invariant=1, pageCompression=0, encrypt=encryption)
    for sheet in lines or [["Page 1", "Sample strips."], ["Page 2", "A1: Green strip."]]:
        writer.setFont("Helvetica", 11)
        for i, text in enumerate(sheet):
            writer.drawString(16, 184-26*i, text)
        if footer:
            writer.drawString(262, 10, footer)
        if hidden:
            text = writer.beginText(16, 24)
            text.setTextRenderMode(3)
            text.textLine("H9: Hidden strip.")
            writer.drawText(text)
        writer.showPage()
    writer.save()
    return buf.getvalue()


def source(data, document="atlas", edition="r1"):
    return dict(key=f"sources/rig/{edition}/{document}.pdf", version="rev-1", sha256=digest(data))


def fixture(*, padding=b"", security="plain", key="A1", document="atlas", edition="r1", lines=None):
    from . import local_pages

    quote = key + ": Green strip."
    lines = lines or [["Page 1", "Sample strips."], ["Page 2", quote]]
    data = pdf_bytes(security, lines) + padding
    ref = source(data, document, edition)
    review = local_pages.review(data, ref, len(lines))
    part = dict(page=2, label="2", line=2, method="native", quote=quote, role="passage",
                region=None, occurrence=None)
    item = dict(source=ref, pages=len(lines), size=len(data), **review,
                assets=[dict(key=key, kind="definition", parts=[part])])
    return dict(schema="qualified/v3", scope="rig", edition=edition, documents={document: item}, links=[]), data


def stage(store, member, data, *, enabled=True):
    raw = core.canonical(dict(schema="editions/v1", scope="rig", members=[member], links=[]))
    ref = source(data)
    receipts = {digest(core.canonical(member)): source_blocks.freeze(store, ref, len(data), (ref, BytesIO(data)))}
    return editions.stage(store, raw, digest(raw), receipts, local_pages=enabled)


class Envelope(unittest.TestCase):
    def review(self, data, **kw):
        from . import local_pages
        return local_pages.review(data, source(data), 2, **kw)

    def test_classification_and_boundary(self):
        plain = pdf_bytes()
        for pad in (b"", b"\x00", b"\n\t \x0c\r\0", b"\0"*1024):
            with self.subTest(length=len(pad)):
                result = self.review(plain + pad)
                self.assertEqual(result["page_proof"], dict(schema="local-pages/v1", security="plain",
                                                            padding=len(pad), quarantined=0))
        self.assertNotEqual(self.review(plain)["transcript"], self.review(plain + b"\0")["transcript"])

    def test_malformed_tails_and_invalid_xref(self):
        pdf = pdf_bytes()
        body, trailer = pdf.rsplit(b"startxref", 1)
        for bad in (pdf+b"\x00"*1025, pdf+b"\x0b", pdf+b"\0x", pdf+b"% comment\n",
                    pdf+b"PK\x03\x04", pdf+pdf, pdf+b"%%EOF\n", pdf+b"startxref"+trailer,
                    pdf+b"junk\nstartxref"+trailer, body+b"startxref\n1\n%%EOF\n",
                    pdf.replace(b"\nxref\n", b"\nXref\n"), pdf[:-6], b" "+pdf):
            with self.subTest(size=len(bad)), self.assertRaises(ValueError):
                self.review(bad)

    def test_allowed_standard_copy_and_closed_permissions(self):
        for security, revision in (("r2", 2), ("allowed", 3)):
            data = pdf_bytes(security) + b"\0"*32
            result = self.review(data)
            self.assertEqual(result["page_proof"]["security"], f"standard-r{revision}")
            self.assertEqual(result["page_proof"]["padding"], 32)
        unknown = pdf_bytes("allowed").replace(b"/Standard", b"/UnknownX")
        self.assertIn(b"/UnknownX", unknown)
        with patch("docling_parse.pdf_parser.DoclingPdfParser.load", side_effect=AssertionError) as parse:
            for data in (pdf_bytes("password"), pdf_bytes("denied"), unknown):
                with self.assertRaises(ValueError):
                    self.review(data)
            parse.assert_not_called()

    def test_reader_or_identity_disagreement(self):
        from . import local_pages
        import pypdfium2 as pdfium

        data = pdf_bytes()
        with self.assertRaises(ValueError):
            local_pages.review(data, source(data+b" "), 2)
        with self.assertRaises(ValueError):
            local_pages.review(data, source(data), 3)
        for method, value in (("FPDF_GetSecurityHandlerRevision", 2),
                              ("FPDF_DocumentHasValidCrossReferenceTable", 0)):
            with patch.object(pdfium.raw, method, return_value=value), self.assertRaises(ValueError):
                self.review(data)
        with patch.object(pdfium.raw, "FPDF_GetDocUserPermissions", return_value=0), self.assertRaises(ValueError):
            self.review(pdf_bytes("allowed"))

    def test_parser_count_mismatch(self):
        with patch("docling_parse.pdf_parser.PdfDocument.number_of_pages", return_value=1):
            with self.assertRaises(ValueError):
                self.review(pdf_bytes())

    def test_mixed_launcher_orders_e5_before_parsers(self):
        # Exercise a fresh interpreter without loading the graph or model.
        program = """
import runpy, sys
from unittest.mock import patch
from tools.etl import embeddings
class Checked(Exception):
    pass
def first():
    if set(sys.modules) & {"pypdf", "pypdfium2", "docling_parse", "pyarrow", "neo4j"}:
        raise RuntimeError("late model initialization")
    raise Checked
with patch.object(embeddings, "initialize", first):
    try:
        runpy.run_module("tools.etl.local_pages_smoke", run_name="__main__")
    except Checked:
        pass
    else:
        raise RuntimeError("model initialization missing")
"""
        flags = ["-O"] if sys.flags.optimize else []
        subprocess.run([sys.executable, "-B", *flags, "-c", program], check=True, timeout=15)

    def test_strict_readers_stay_closed(self):
        from tools.assets8a.inventory import inventory

        for data in (pdf_bytes()+b"\0", pdf_bytes("allowed")):
            with self.assertRaises(ValueError):
                inventory(data, "rig", "r1", "atlas", "rev-1")
            with self.assertRaises(ValueError):
                extract.extract(data)
        data = pdf_bytes()+b"\0"
        with self.assertRaises(ValueError):
            portable._verify_pdf(type("Input", (), {"get": lambda _, ref: data})(), source(data))


class Proof(unittest.TestCase):
    def setUp(self):
        self.store = Objects(self.enterContext(TemporaryDirectory()))

    def test_default_profile_and_sealed_replay(self):
        member, data = fixture(padding=b"\0"*13, security="allowed")
        with self.assertRaises(ValueError):
            stage(self.store, member, data, enabled=False)
        seal = stage(self.store, member, data)
        mid = digest(core.canonical(member))
        raw = core.canonical(dict(schema="editions/v1", scope="rig", members=[member], links=[]))
        args = (self.store, None, raw, digest(raw), seal, {mid: dict(read=["viewer"], source=["viewer"])})
        with self.assertRaises(ValueError):
            editions.activate(*args, expected=0, operator="viewer")
        with patch.object(self.store, "put", side_effect=AssertionError):
            original = lambda ref: (ref, data)
            self.assertEqual(volumes.stage(self.store, core.canonical(member), mid, original,
                                           replay=True, local_pages=True),
                             editions.root(self.store, digest(raw), seal, raw)["seals"][mid])
        self.assertIsNone(self.store.read("EDITIONS#rig"))

    def test_recheck_permissions_before_graph_replay(self):
        import pypdfium2 as pdfium

        member, data = fixture(security="allowed")
        seal = stage(self.store, member, data)
        mid = digest(core.canonical(member))
        raw = core.canonical(dict(schema="editions/v1", scope="rig", members=[member], links=[]))
        access = {mid: dict(read=["reader"], source=["reader"])}
        with patch.object(pdfium.raw, "FPDF_GetDocUserPermissions", return_value=0), \
                patch.object(editions, "preflight", side_effect=AssertionError("admission must precede E5")), \
                self.assertRaises(ValueError):
            editions.activate(self.store, None, raw, digest(raw), seal, access,
                              expected=0, operator="reader", local_pages=True)

    def test_wrong_definition_key_or_alias(self):
        member, data = fixture()
        asset = member["documents"]["atlas"]["assets"][0]
        for kind in ("definition", "text"):
            with self.subTest(kind=kind), patch.dict(asset, kind=kind, key="B2"), self.assertRaises(ValueError):
                stage(self.store, member, data)
        with patch.dict(asset, kind="text", key="page-2-line-2"):
            stage(self.store, member, data)

    def test_conflicting_footer_and_nonpainting_text(self):
        from . import local_pages

        for option in (dict(footer="8"), dict(hidden=True)):
            pages = []
            data = pdf_bytes(**option)
            result = local_pages.review(data, source(data), 2, observe=lambda *args: pages.append(args))
            with self.subTest(option=option):
                self.assertEqual(len(pages), 2)
                self.assertFalse(any(page[2] for page in pages))
                self.assertGreater(result["page_proof"]["quarantined"], 0)

    def test_tampered_approval_or_unverified_locator(self):
        member, data = fixture(padding=b"\0")
        doc = member["documents"]["atlas"]
        anchor = doc["assets"][0]["parts"][0]
        for obj, field, value in ((doc, "transcript", "0"*64), (doc, "size", len(data)-1),
                                  (doc["source"], "version", "other"), (doc["page_proof"], "padding", True),
                                  (doc["page_proof"], "security", "standard-r2"),
                                  (doc["page_proof"], "quarantined", 1), (doc["page_proof"], "schema", "unknown"),
                                  (anchor, "label", "5"), (anchor, "line", 1), (anchor, "page", 1),
                                  (anchor, "quote", "A1: Blue strip."), (anchor, "method", "ocr"),
                                  (anchor, "region", [0, 0, 1, 1]), (anchor, "occurrence", "0"*64)):
            with self.subTest(field=field), patch.dict(obj, {field: value}), self.assertRaises(ValueError):
                stage(self.store, member, data)
        self.assertIsNone(self.store.read("EDITIONS#rig"))

    def test_quarantine_never_promotes_a_caption_duplicate_or_blank(self):
        lines = [["Page 1", "Figure 4: Green strip."], ["Page 2", "A1: Green strip."],
                 ["Repeated.", "Repeated."], []]
        member, data = fixture(lines=lines)
        doc = member["documents"]["atlas"]
        self.assertGreaterEqual(doc["page_proof"]["quarantined"], 4)
        stage(self.store, member, data)
        part = doc["assets"][0]["parts"][0]
        for page, label, line, quote in ((1, "1", 2, lines[0][1]), (3, None, 1, "Repeated."),
                                         (4, None, 1, "Unobserved.")):
            with patch.dict(part, page=page, label=label, line=line, quote=quote), self.assertRaises(ValueError):
                stage(self.store, member, data)

    def test_review_reports_every_page_and_only_verified_lines(self):
        from . import local_pages

        data = pdf_bytes(lines=[["Page 1", "Figure 5: Blue strip.", "Keep this note."],
                                ["Page 2", "A1: Green strip."], []])
        observed = []
        proof = local_pages.review(data, source(data), 3, observe=lambda *args: observed.append(args))
        self.assertEqual([(n, label, accepted) for n, label, accepted, _, _ in observed],
                         [(1, "1", {3: "Keep this note."}), (2, "2", {2: "A1: Green strip."}), (3, None, {})])
        self.assertEqual(observed[0][3], {2: "caption"})
        self.assertEqual(observed[2][3], {0: "no_native_passage"})
        self.assertEqual(proof["page_proof"]["quarantined"], 2)

    def test_independent_line_competition_and_mismatch(self):
        from . import local_pages

        member, data = fixture()
        with patch.object(local_pages, "_visible", return_value=["Page 2", "Different."]):
            with self.assertRaises(ValueError):
                stage(self.store, member, data)
        with patch.object(local_pages, "_visible", return_value=["Page 2", "A1: Green strip.", "A1: Green strip."]):
            with self.assertRaises(ValueError):
                stage(self.store, member, data)
