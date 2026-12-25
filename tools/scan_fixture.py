"""R69. Diagnose native PDFium parity independently of the checked-in scans."""
import argparse
from contextlib import closing, contextmanager
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch
import zlib

import pypdfium2 as pdfium

from neat import bench, fixtures, relay, scans, valve
from tests.relay_gate import PINS


def write(path: Path, packed: bytes) -> None:
    scans.check_packed(packed)
    with path.open("xb") as out:
        out.write(packed)


def compare(report: dict) -> bytes:
    channels = {}

    @contextmanager
    def render(label, source):
        spec = scans.bind(label, source)
        with closing(pdfium.PdfDocument(source)) as doc, closing(doc[0]) as page:
            with closing(page.render(scale=3)) as bitmap, bitmap.to_pil() as image:
                report["renders"] += 1
                if scans.matches(spec, image):
                    report["rgb_matches"] += 1
                    channels[label] = image.tobytes()[::3]
                yield image

    # Only this diagnostic substitutes the original renderer for the scan loader.
    with patch.object(scans, "sheet", render):
        for scope, module in (("stage", fixtures), ("bench", bench),
                              ("relay", relay), ("valve", valve)):
            for edition in ("r1", "r2"):
                sample = module.sample(edition)
                docs = {None: sample} if module is fixtures else sample
                pins = PINS[scope][edition]
                if docs.keys() != pins.keys():
                    raise ValueError("unexpected native inventory")
                for name, (raw, _, _) in docs.items():
                    report["pdfs"] += 1
                    if sha256(raw).hexdigest() == pins[name]:
                        report["pdf_matches"] += 1

    if not (report["renders"] == report["rgb_matches"] == 8 and len(channels) == 4
            and report["pdfs"] == report["pdf_matches"] == 20):
        raise ValueError("native rendering mismatch")
    packed = zlib.compress(b"".join(channels[key] for key in scans.SHEETS), 9)
    scans.check_packed(packed)
    return packed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--write", type=Path, metavar="PATH", help="create a new file only on exact parity")
    args = parser.parse_args()
    report = dict(renders=0, rgb_matches=0, pdfs=0, pdf_matches=0, packed_match=False, written=False)
    try:
        packed = compare(report)
        report["packed_match"] = True
        if args.write:
            write(args.write, packed)
            report["written"] = True
    except (ValueError, OSError, pdfium.PdfiumError, zlib.error):
        print(json.dumps(report))
        return 1
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
