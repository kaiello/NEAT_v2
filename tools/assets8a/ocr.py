"""R64. Compare the fixed pavilion original with private candidate-only OCR."""
import argparse
from contextlib import closing
from hashlib import sha256
from math import ceil
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

from neat import extract
from neat.core import canonical, require
from tests.card8a_fixture import fixture


def _pages(raw: bytes) -> list[dict]:
    import pypdfium2 as pdfium

    require(len(raw) <= 3 * 1024 * 1024 and raw.startswith(b"%PDF-")
            and raw.rstrip().endswith(b"%%EOF"))
    rows = []
    with closing(pdfium.PdfDocument(raw)) as doc:
        require(len(doc) == 9 and pdfium.raw.FPDF_GetSecurityHandlerRevision(doc) == -1
                and pdfium.raw.FPDF_DocumentHasValidCrossReferenceTable(doc))
        for i in range(len(doc)):
            with closing(doc[i]) as page:
                w, h = map(ceil, page.get_size())
                require(0 < min(w, h) and max(w, h) <= 4800 and w*h <= 16_000_000)
                media = page.get_mediabox(fallback_ok=False)
                crop = page.get_cropbox()
                require(media is not None and page.get_bbox() == crop)
                with closing(page.render(scale=1, may_draw_forms=False, draw_annots=False)) as bitmap:
                    with bitmap.to_pil() as image, image.convert("RGB") as rgb:
                        pixels = sha256(rgb.tobytes()).hexdigest()
                rows.append(dict(original=i, derivative=i, viewer=i+1, media=media, crop=crop,
                                 rotation=page.get_rotation(), rgb_sha256=pixels))
    return rows


def check_pages(source: list[dict], candidate: list[dict]) -> None:
    require(len(source) == 9 and canonical(source) == canonical(candidate))


def mapping(original: bytes, derivative: bytes) -> bytes:
    pages = _pages(original)
    check_pages(pages, _pages(derivative))
    return canonical(dict(authoritative=False, original_sha256=sha256(original).hexdigest(),
                          derivative_sha256=sha256(derivative).hexdigest(),
                          page_count=len(pages), pages=pages))


def verify(original: bytes, derivative: bytes, record: bytes) -> None:
    require(record == mapping(original, derivative))


def _layer(raw: bytes) -> list[str]:
    """No sidecar, fallback OCR or text copied from the original."""
    import pypdfium2 as pdfium

    texts = []
    with closing(pdfium.PdfDocument(raw)) as doc:
        for i in range(len(doc)):
            with closing(doc[i]) as page, closing(page.get_textpage()) as layer:
                texts.append(layer.get_text_bounded())
    return texts


def measure(texts: list[str]) -> dict[str, int]:
    require(len(texts) == 9)
    pages = [" ".join(text.split()) for text in texts]

    def unique(viewer: int, phrase: str) -> int:
        pattern = re.compile(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)")
        return int([i for i, text in enumerate(pages, 1) for _ in pattern.finditer(text)] == [viewer])

    return dict(labels=sum(unique(n, f"Page L-{n}") for n in range(1, 10)),
                scan=unique(5, "MAPLE CANOPY"), mixed=unique(6, "CEDAR LINTEL"),
                stamp=unique(9, "STONE ARCH"))


def derive(original: bytes, output: Path) -> bytes:
    """Fixed executable arguments and a private, temporary working directory."""
    binary = shutil.which("ocrmypdf")
    require(binary)
    with TemporaryDirectory(dir=output) as tmp:
        env = dict(PATH=os.environ["PATH"], HOME=tmp, TMPDIR=tmp, LANG="C.UTF-8",
                   PYTHONNOUSERSITE="1", OMP_THREAD_LIMIT="1",
                   TESSDATA_PREFIX=extract._english_data())
        args = [binary, "--jobs", "1", "--language", "eng", "--output-type", "pdf",
                "--redo-ocr", "--optimize", "0", "--tesseract-pagesegmode", "6",
                "--tesseract-timeout", "20", "-", "-"]
        return subprocess.run(args, env=env, cwd=tmp, input=original, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, timeout=120, check=True).stdout


def _private(folder: Path) -> None:
    require(folder.absolute() == folder.resolve(strict=True) and folder.is_dir()
            and not folder.is_relative_to(Path(__file__).resolve().parents[2])
            and folder.stat().st_uid == os.getuid() and not folder.stat().st_mode & 0o077
            and not any(folder.iterdir()))


def run(folder: Path, baseline_only: bool = False) -> tuple[int, dict]:
    report = dict(stage="folder", passed=False, baseline_only=baseline_only)
    try:
        folder = folder.absolute()
        _private(folder)
        report["stage"] = "baseline"
        original = fixture()
        report["original_sha256"] = sha256(original).hexdigest()
        native = extract.extract(original)
        report["pages"] = len(native)
        methods = [row["method"] for row in native]
        report["ocr_pages"] = methods.count("ocr")
        report["baseline"] = measure(["\n".join(row["lines"]) for row in native])
        passed = (methods == ["ocr" if n in (5, 9) else "native" for n in range(1, 10)]
                  and report["baseline"] == dict(labels=9, scan=1, mixed=0, stamp=1))
        if not baseline_only:
            report["stage"] = "ocrmypdf"
            candidate = derive(original, folder)
            report["derivative_sha256"] = sha256(candidate).hexdigest()
            report["stage"] = "mapping"
            record = mapping(original, candidate)
            report["stage"] = "readback"
            pdf, manifest = folder / "derived.pdf", folder / "map.json"
            for file, raw in ((pdf, candidate), (manifest, record)):
                with file.open("xb") as stream:
                    stream.write(raw)
            raw = pdf.read_bytes()
            require(manifest.read_bytes() == record and sha256(original).hexdigest()
                    == report["original_sha256"])
            verify(original, raw, record)
            report["mapped"] = len(native)
            report["stage"] = "text_layer"
            report["derivative"] = measure(_layer(raw))
            report["mixed_gain"] = report["derivative"]["mixed"] - report["baseline"]["mixed"]
            passed = passed and report["derivative"] == dict(labels=9, scan=1, mixed=1, stamp=1)
        report.update(stage="done", passed=passed)
        return (0 if passed else 1), report
    except Exception:
        # Native parsers and process exceptions can include text and paths.
        return 2, report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--baseline-only", action="store_true")
    with os.fdopen(os.dup(1), "wb") as out, open(os.devnull, "w") as sink:
        os.dup2(sink.fileno(), 1)
        os.dup2(sink.fileno(), 2)
        try:
            args = parser.parse_args()
            code, report = run(args.output, args.baseline_only)
        except SystemExit:
            code, report = 2, dict(stage="arguments", passed=False)
        out.write(canonical(report) + b"\n")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
