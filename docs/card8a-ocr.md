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
