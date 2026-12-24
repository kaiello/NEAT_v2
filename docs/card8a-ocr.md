# R64 · Mixed page extraction

This offline experiment accepts only the generated pavilion r1 PDF. It does
not alter ingestion. The original stays in memory. OCR can suggest candidate
text. All reader links, approved coordinates and previews remain tied to the
original bytes and grants. Neither a derivative nor its page map grants
access, selects a source, or establishes that a caption is correct.

## Comparison fixed before running

1. Run the existing `neat.extract.extract` on the complete original.
   It uses Docling Parse and falls back to the pinned English Tesseract
   model on a scan with no native text or only a page stamp. Count the
   actual method per page. Expect two OCR pages and seven native pages.
2. Run the optional local OCRmyPDF executable separately, one worker,
   English, `--redo-ocr --output-type pdf --optimize 0`. Leave deskew,
   rotation correction, cleanup and forced rasterization off. The
   [advanced options](https://ocrmypdf.readthedocs.io/en/latest/advanced.html)
   describe how redo masks visible text and searches embedded images.
   Skipping every page with existing text would miss the mixed case.
   Read the resulting PDF text layer directly with PDFium, without
   calling the fallback OCR again. Do not request a sidecar. The
   [cookbook](https://ocrmypdf.readthedocs.io/en/stable/cookbook.html)
   explains why a sidecar omits existing text and skipped pages.
3. Count these literal, case-sensitive phrases once on the correct physical
   page and nowhere else. Collapse whitespace only. Require all nine
   corresponding `Page L-n` labels. Score after extraction. No phrase
   or label enters the OCR command.

| Viewer page | Source | Pixel phrase | Baseline expectation |
| --- | --- | --- | --- |
| 5 | Scan | MAPLE CANOPY | OCR recovers |
| 6 | Native heading and caption over raster | CEDAR LINTEL | Native misses |
| 9 | Native stamp with scanned body | STONE ARCH | OCR recovers |

The comparison requires both baseline scan hits, all labels, no lost hits
and recovery of the mixed phrase on the derivative. Report the change
separately. This tests three phrases in one synthetic edition. It cannot
establish caption accuracy, layout quality or general OCR recall.

## Correspondence before scoring

Bind full original and derivative SHA-256, exact page count, zero-based
indices and one-based viewer numbers. Require equal MediaBox, CropBox
(default MediaBox), effective bounds and clockwise rotation at every
ordinal. The rotated seventh page has an offset crop. Compare SHA-256 of
rendered RGB pixels at 72 dpi too, to catch swaps between equal-size pages.
The [PDFium API](https://pypdfium2.readthedocs.io/en/v4/python_api.html)
documents box inheritance limitations. This check covers the fixture's
explicit MediaBoxes and direct crop or default, without generalizing to
arbitrary inherited page trees. Same pixels at one scale cannot prove
PDF equivalence. Reject wrong revisions, changed bytes, reordered pages,
geometry drift, altered maps and incomplete reads. Verify the private
files again against the in-memory original before publishing counts.

## Reproduction

Run under Python 3.12 in a local ingest environment with OCRmyPDF on PATH.
Use a fresh owner-only empty directory outside the checkout for each run.

```sh
python -B -m unittest tests.card8a_ocr
python -B -O -m unittest tests.card8a_ocr
python -B -m tools.assets8a.ocr --output "$PRIVATE_OCR"
python -B -O -m tools.assets8a.ocr --output "$PRIVATE_OCR_OPT"
```

The optional `--baseline-only` switch skips OCRmyPDF and leaves the folder
empty. A baseline-only result cannot satisfy the comparison. Use fresh
private scratch space and fixed arguments for the subprocess. This is
process separation for trusted synthetic material, with no security
sandbox for arbitrary PDFs. Keep `derived.pdf` and `map.json` private.
Stdout contains fixed status, counts and hashes only. Exit 0 indicates
the requested checks passed, 1 a text miss or unexpected baseline, and
2 a blocked or invalid run, including tool absence or correspondence
failure. Never silently switch to baseline-only on failure.

## Local receipt

The commands above used Python 3.12.14, Docling Parse 4.7.1, pypdfium2
4.30.0 (PDFium 126.0.6462.0), ReportLab 4.4.9, Pillow 11.3.0,
Tesseract 5.5.0, Ghostscript 10.05.1 and OCRmyPDF 16.7.0+dfsg1.
The contract at `56c8ff0` initially failed to import the unimplemented
module as expected. Both CLI runs used the implementation bytes committed
at `d2f7b16d121d061bb9a0c19ed284382491381484` and the r1 lettering
committed at `6a52824`. The working tree included those edits before
commit. Both OCR runs used English, page segmentation mode 6, a 20 second
per-page OCR timeout and a 120 second process timeout.

| Lane | Labels | Scan | Mixed | Stamp | Mapped pages | Exit |
| --- | --- | --- | --- | --- | --- | --- |
| Baseline, 7 native and 2 fallback pages | 9/9 | 1/1 | 0/1 | 1/1 | Original | 0 |
| OCRmyPDF | 9/9 | 1/1 | 1/1 | 1/1 | 9/9 | 0 |
| OCRmyPDF with optimized harness | 9/9 | 1/1 | 1/1 | 1/1 | 9/9 | 0 |

The native mixed page missed one phrase as predicted. Both derivatives
recovered it, retained both scan hits and matched all nine original
renders and page geometries. The PDFs differed between runs. Pin each
output separately. The SHA-256 values below identify the measured bytes.

| Artifact | SHA-256 |
| --- | --- |
| Original r1 | `2ff821048ac69eccb45a5f945f784bc2fbe3c7e8647ba0dde9bbda3c1e2ca2d9` |
| Normal derivative | `da0e82d909be1f38629381395a36ed8a20f9d0b46f16564227ea0bbeab174b75` |
| Optimized harness derivative | `10538fc6ab2fcc6441ae39b1f72f74d189d276193650a0194963a5dd641fcf98` |

The first suite passed 7/7 in each mode. At `217a787` with the added
PDF mutation test, an unchanged reserialization passed and four altered
documents failed correspondence as required (same-size page swap, changed
rotation, crop and media). The expanded suite passed 8/8 normally.
The optimized run passed 7/8 in 91.492 s under concurrent OCR load.
`test_real_baseline_and_no_private_output` received exit 2 instead of 0.
The sanitized result does not establish why. Repeating with
`OMP_THREAD_LIMIT=1 python -B -O -m unittest tests.card8a_ocr` passed
8/8 in 23.642 s with unchanged OCR, assertions and timeouts. Prefer this
thread cap on shared hosts. Keep the uncapped failure visible.

An explicit `python -B -m tools.assets8a.ocr --output "$PRIVATE_BASE" --baseline-only`
also exited 0. Repeating the normal CLI command against its now occupied
directory stopped at the folder check with exit 2. A supplementary Poppler
26.05.0 visual inspection produced font cache warnings. The inspected
pages 5, 6, 7 and 9 were legible. Pixel equality above uses PDFium.
No real document, reader integration, cloud run or deployment was tested
in this comparison.
