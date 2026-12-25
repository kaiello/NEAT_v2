"""R01/R02/R04/R07. Fresh synthetic Standard R6 originals for local review only."""
from contextlib import closing
from io import BytesIO
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from neat import core
from . import editions, local_pages
from .pipeline import Objects
from .test_local_pages import digest, source, stage


def original(*, copy=True, locked=False):
    """Author a new two-page PDF. No document or existing content is an input."""
    from pypdf import PdfWriter
    from pypdf.constants import UserAccessPermissions
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject as Name

    buffer = BytesIO()
    with closing(PdfWriter()) as writer:
        writer.pdf_header = "%PDF-2.0"
        for n, line in enumerate(("Sample strips.", "A1: Green strip."), 1):
            page = writer.add_blank_page(width=280, height=210)
            font = DictionaryObject({Name("/Type"): Name("/Font"), Name("/Subtype"): Name("/Type1"),
                                     Name("/BaseFont"): Name("/Helvetica")})
            page[Name("/Resources")] = DictionaryObject({Name("/Font"): DictionaryObject({Name("/F1"): font})})
            content = DecodedStreamObject()
            content.set_data(f"BT /F1 11 Tf 16 184 Td (Page {n}) Tj 0 -26 Td ({line}) Tj ET".encode("ascii"))
            page.replace_contents(content)
        rights = UserAccessPermissions.from_dict({"print": True, "extract": copy})
        writer.encrypt("fixture" if locked else "", owner_password="fixture-owner",
                       permissions_flag=rights, algorithm="AES-256")
        writer.write(buffer)
    return buffer.getvalue()


def member(padding=b""):
    data = original() + padding
    ref = source(data)
    part = dict(page=2, label="2", line=2, method="native", quote="A1: Green strip.",
                role="passage", region=None, occurrence=None)
    doc = dict(source=ref, size=len(data), pages=2, **local_pages.review(data, ref, 2),
               assets=[dict(key="A1", kind="definition", parts=[part])])
    return dict(schema="qualified/v3", scope="rig", edition="r1", documents={"atlas": doc}, links=[]), data


class OrdinaryR6(unittest.TestCase):
    def test_open_and_physical_evidence(self):
        raw = original()
        pages = []
        proof = local_pages.review(raw, source(raw), 2, observe=lambda *row: pages.append(row))
        self.assertEqual(proof["page_proof"], dict(schema="local-pages/v1", security="standard-r6",
                                                    padding=0, quarantined=0))
        self.assertEqual(pages, [(1, "1", {2: "Sample strips."}, {}, 0),
                                 (2, "2", {2: "A1: Green strip."}, {}, 0)])

    def rejected(self, raw):
        with patch("docling_parse.pdf_parser.DoclingPdfParser.load") as load:
            with self.assertRaises(ValueError):
                local_pages.review(raw, source(raw), 2)
            load.assert_not_called()

    def test_print_only_and_required_password_stop_before_text(self):
        from pypdf import PdfReader
        from pypdf.constants import UserAccessPermissions
        import pypdfium2 as pdfium

        data = original(copy=False)
        with closing(PdfReader(BytesIO(data), strict=True)) as meta, closing(pdfium.PdfDocument(data)) as pdf:
            self.assertEqual(meta.trailer["/Encrypt"]["/R"], 6)
            self.assertTrue(meta.are_permissions_valid)
            self.assertTrue(meta.user_access_permissions & UserAccessPermissions.PRINT)
            self.assertFalse(meta.user_access_permissions & UserAccessPermissions.EXTRACT)
            self.assertFalse(pdfium.raw.FPDF_GetDocUserPermissions(pdf) & 0x10)
        self.rejected(data)
        self.rejected(original(locked=True))

    def test_reader_disagreement_and_uncertain_permissions(self):
        from pypdf import PdfReader
        import pypdfium2 as pdfium

        data = original()
        for field, value in (("FPDF_GetDocPermissions", 0), ("FPDF_GetDocUserPermissions", 0),
                             ("FPDF_GetSecurityHandlerRevision", 4),
                             ("FPDF_DocumentHasValidCrossReferenceTable", 0)):
            with self.subTest(field=field), patch.object(pdfium.raw, field, return_value=value):
                self.rejected(data)
        for field, value in (("are_permissions_valid", None), ("are_permissions_valid", False),
                             ("user_access_permissions", 0)):
            with self.subTest(field=field, value=value), patch.object(PdfReader, field, value):
                self.rejected(data)

    def test_bad_envelope_and_unknown_handler(self):
        from pypdf.generic import NameObject

        data = original()
        for bad in (data[:-7], data + b"extra"):
            self.rejected(bad)
        # Simulate an unsupported reader report, leaving the original untouched.
        with patch("pypdf.PdfReader") as reader:
            reader.return_value.is_encrypted = True
            reader.return_value.trailer = {"/Encrypt": {"/Filter": NameObject("/Unknown"), "/R": 6}}
            self.rejected(data)
            reader.assert_called_once()

    def test_no_optional_provider_no_admission(self):
        # A fresh child has the readers but no AES provider. No global state change.
        program = """
import sys
for name in ("cryptography", "Crypto", "Cryptodome"):
    sys.modules[name] = None
import pypdf, pypdfium2
from tools.etl import local_pdf
from tools.etl.test_local_pages import source
data = sys.stdin.buffer.read()
try:
    with local_pdf.opened(data, source(data), 2):
        pass
except pypdf.errors.DependencyError:
    sys.exit(0)
raise RuntimeError("unexpected admission")
"""
        flags = ["-O"] if sys.flags.optimize else []
        subprocess.run([sys.executable, "-B", *flags, "-c", program], input=original(), timeout=15, check=True)

    def test_replay_binds_version_original_and_anchor(self):
        m, pdf = member(b"\r\n" + b"\0"*367)
        doc = m["documents"]["atlas"]
        self.assertEqual(doc["page_proof"]["padding"], 369)
        store = Objects(self.enterContext(TemporaryDirectory()))
        with self.assertRaises(ValueError):
            stage(store, m, pdf, enabled=False)
        seal = stage(store, m, pdf)
        self.assertEqual(stage(store, m, pdf), seal)
        part = doc["assets"][0]["parts"][0]
        for row, key, value in ((doc["source"], "version", "other"), (doc["source"], "sha256", "0"*64),
                                (doc["page_proof"], "security", "standard-r3"),
                                (part, "page", 1), (part, "quote", "A1: Blue strip.")):
            with self.subTest(key=key), patch.dict(row, {key: value}), self.assertRaises(ValueError):
                stage(store, m, pdf)
        with self.assertRaises(ValueError):
            stage(store, m, original())
        raw = core.canonical(dict(schema="editions/v1", scope="rig", members=[m], links=[]))
        mid = digest(core.canonical(m))
        access = {mid: dict(read=["viewer"], source=["viewer"])}
        with patch("pypdf.PdfReader.are_permissions_valid", False), patch.object(editions, "preflight") as model:
            with self.assertRaises(ValueError):
                editions.activate(store, None, raw, digest(raw), seal, access,
                                  expected=0, operator="viewer", local_pages=True)
            model.assert_not_called()
        self.assertIsNone(store.read("EDITIONS#rig"))
