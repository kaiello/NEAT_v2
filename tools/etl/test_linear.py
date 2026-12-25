"""R01/R02/R07. Linearized originals generated in memory. No reader credentials."""
import re
import unittest
from unittest.mock import patch

from . import local_pages, local_spans
from .linear_fixture import original
from .test_local_pages import pdf_bytes, source


def field(data, key, value):
    """Corrupt a structural integer on a plain synthetic fixture only."""
    match = re.search(rb"/" + key + rb" +([0-9]+)\b", data)
    number = str(value).encode().zfill(len(match[1]))
    return data[:match.start(1)] + number + data[match.end(1):]


def boundary(data, value):
    """Vary only /E on plain fixtures, using first-dictionary padding to retain every xref."""
    offset = int(data.rsplit(b"startxref", 1)[1].split()[0])
    header = data[:data.index(b"endobj")+6]
    changed = field(header, b"E", value)
    return (changed+b"\n").ljust(offset, b" ") + data[offset:]


class Linear(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plain = original()
        cls.stream = original(stream=True)

    def rejected(self, data):
        with patch("docling_parse.pdf_parser.DoclingPdfParser.load") as parse:
            with self.assertRaises(ValueError):
                local_pages.review(data, source(data), 2)
            parse.assert_not_called()

    def test_ordinary_native_proof_and_unchanged_tail(self):
        for stream in (False, True):
            for revision in (0, 2, 6):
                data = original(revision, stream=stream) + b"\r\n" + b"\0"*367
                rows = []
                with self.subTest(stream=stream, revision=revision):
                    proof = local_pages.review(data, source(data), 2, observe=lambda *r: rows.append(r))
                    self.assertEqual(rows, [(1, "1", {2: "Sample strips."}, {}, 0),
                                            (2, "2", {2: "A1: Green strip."}, {}, 0)])
                    self.assertEqual(proof["page_proof"]["security"], f"standard-r{revision}" if revision else "plain")
                    self.assertEqual(proof["page_proof"]["padding"], 369)
                    with self.assertRaises(ValueError):
                        local_pages.review(data, source(data[:-1]), 2)
                    with self.assertRaises(ValueError):
                        local_pages.review(data, source(data), 3)

    def test_required_password_or_print_only(self):
        for stream in (False, True):
            for revision in (2, 6):
                for options in (dict(locked=True), dict(copy=False)):
                    with self.subTest(stream=stream, revision=revision, options=options):
                        self.rejected(original(revision, stream=stream, **options))

    def test_pointer_cycle_wrong_length_and_identity(self):
        for data in (self.plain, self.stream):
            first = int(data.rsplit(b"startxref", 1)[-1].split()[0])
            main = int(re.search(rb"/Prev +(\d+)", data)[1])
            for key, number in ((b"Prev", first), (b"Prev", 0), (b"Prev", main+1), (b"Prev", 9999),
                                (b"L", len(data)-1), (b"T", 1), (b"O", 1), (b"N", 1),
                                (b"E", 1), (b"Linearized", 2)):
                with self.subTest(key=key, value=number, first=first):
                    self.rejected(field(data, key, number))
            for bad in (data[:-7], data+b"other", data+b"\x00"*1025, data+data[data.rfind(b"startxref"):],
                        re.sub(rb"/H \[ \d+", b"/H [ 000", data, count=1)):
                self.rejected(bad)
            # Insert a second Prev in the terminal trailer or XRef stream,
            # preserving all original positions and fixing L for this malformed case.
            fault = data[:main]+data[main:].replace(b"/ID [", b"/Prev "+str(first).encode()+b" /ID [", 1)
            self.rejected(field(fault, b"L", len(fault)))

    def test_forward_stream_cannot_fall_back_to_ordinary_admission(self):
        self.rejected(self.stream.replace(b"/Linearized", b"/LinearizEd", 1))
        self.rejected(self.stream.replace(b"/Linearized", b"/OtherEntry", 1))

    def test_complete_opening_section_for_table_and_stream(self):
        for data in (self.plain, self.stream):
            # The generated first page has one content stream. The first
            # lower-numbered object is the second page, followed by its stream.
            page = int(re.search(rb"/O +(\d+)", data)[1])
            offsets = {int(m[1]): m.start() for m in re.finditer(rb"(?m)^([0-9]+) 0 obj\b", data)}
            early, stop, late = offsets[page+1], offsets[1], offsets[2]
            self.assertEqual(stop, int(re.search(rb"/E +(\d+)", data)[1]))
            self.assertEqual(data[stop-7:stop], b"endobj\n")
            for end in (stop-1, stop):
                with self.subTest(stop=stop, accepted=end):
                    good = boundary(data, end)
                    self.assertEqual(len(good), len(data))
                    proof = local_pages.review(good, source(good), 2)
                    self.assertEqual(proof["page_proof"]["quarantined"], 0)
            for end in (early, early-1, stop-2, stop+1, late-1, late):
                with self.subTest(stop=stop, refused=end):
                    bad = boundary(data, end)
                    self.assertEqual(len(bad), len(data))
                    self.assertEqual(bad[offsets[page]:], data[offsets[page]:])
                    self.rejected(bad)

    def test_impossible_first_section_and_wrong_hint_object(self):
        data = self.plain
        hint = int(re.search(rb"/H \[ (\d+)", data)[1])
        self.rejected(field(data, b"E", hint))
        self.rejected(data.replace(b"/S ", b"/Q ", 1))

    def test_no_forged_placeholder_or_duplicate_object_offset(self):
        data = self.plain
        self.assertEqual(data.count(b"%%EOF"), 2)
        self.rejected(data.replace(b"startxref\n0\n", b"startxref\n1\n", 1))
        self.rejected(data.replace(b"%%EOF", b"%%BAD", 1))
        first, second = re.findall(rb"(?m)^\d{10} 00000 n ", data)[:2]
        self.rejected(data.replace(second, first, 1))
        extra = data.replace(b"startxref\n0\n", b"more\nstartxref\n0\n", 1)
        self.rejected(field(extra, b"L", len(extra)))
        other = pdf_bytes()
        self.rejected(other + other[other.rfind(b"startxref"):])

    def test_nonpainting_layer_cannot_be_promoted(self):
        data = pdf_bytes(hidden=True)
        record = local_spans.inventory(data, source(data), 2)
        self.assertTrue(all("t" not in row["states"] for row in record["pages"]))
        with self.assertRaises(ValueError):
            local_spans.project(data, source(data), 2, edition="r1")

    def test_known_good_structure_still_requires_independent_checks(self):
        with patch("pypdfium2.raw.FPDF_DocumentHasValidCrossReferenceTable", return_value=0):
            self.rejected(self.plain)
        with patch("pypdf.PdfReader.are_permissions_valid", False):
            self.rejected(original(6))
        with patch.object(local_pages, "_visible", return_value=[]):
            result = local_pages.review(self.plain, source(self.plain), 2)
            self.assertGreater(result["page_proof"]["quarantined"], 0)
