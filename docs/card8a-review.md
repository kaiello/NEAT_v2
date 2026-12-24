# PR #10 · Review repairs and replay

This is a development handoff for independent re-review. It covers the
isolated [Card 8A tools](card8a.md). The [original receipt](card8a-acceptance.md)
and its Windows results apply to the earlier source only. No original PDF
digest, benchmark truth, IoU threshold, default reader, deployment
configuration or packaging changed.

| Revision | Git object |
| --- | --- |
| Reviewed PR #10 head | `4da3e1b203462fa3bfa4b16f1e065e591b847e69` |
| Reviewed tree | `19e0e778390f888c185878cdf293a8bf2ef1a9fd` |
| First tests, implementation unchanged | `00621416cb4b07796cc366245639e17f08924322` |
| All five review probes, implementation unchanged | `017aaab90ea9505760e13c66cdc8a7c6db715e9b` |
| Tested repair source | `b0214dabd0941953344a4384c29172da71b50c0e` |
| Tested repair tree | `87926607f2f252a5e01eee1d3733f9b22afba7de` |

## Before and after

The initial 18 caption, geometry and benchmark tests produced 27 failed
assertions and 15 errors in each Python mode. The first eight transport
tests produced 43 failed assertions per mode. Those totals include
subtests, missing interfaces and test schema differences. The following
observations use the actual old and new interfaces independently.

| Control | Reviewed version | Repaired version |
| --- | --- | --- |
| Bare `Figure A1 (continued)` with no previous page | Approved a region | Unresolved, local review refused, original page available |
| `Figure 2.1-3` followed by `Figure 2.1 (continued): Bright red.` | One false continuation survived full load | Distinct names, zero edges between them, second region withheld |
| Two separated vector plates on a white rectangle | Approved the whole carrier | Unresolved, only the page available |
| Two equal literal captions on one page | One ID, preview and export blocked | Two distinct IDs in overlapping windows, both page-only, full registry load succeeds |
| Borrowed text reference, inverted pixel rectangle, invalid carrier, cross-page reference or altered count | Each export wrote three objects and loaded | Five rejections before any writes. Separately re-pinned malformed packages also rejected |
| A continuation targeting itself | Two approved crops, one counted continuation | Zero approved crops, zero valid continuations, comparison incomplete |
| Revision page omitted from the second edition | Comparison exited 0 on nine pages | Comparison exits 1. The independent plan includes all ten |

R61 parses the whole identifier before consuming a continuation marker.
R62 checks each requested observation and its exact chain before accepting
an approval. The immutable identity now includes a page-local caption
ordinal. Re-extract and review under `docling47-pdfium430-en240-v4`.
Preserve old roots and decisions under the historical profile. The
current reader rejects v3 profiles even if selected explicitly.

R67 validates native and device rectangles, component envelopes, carrier
membership, label and caption ownership and edge endpoints. A full load
verifies references across the selected pages. A single-shard read
requires an already validated root and cannot establish sibling
relationships. Supply an independent `plan=` with the physical count and
ordered selection for promotion. Without it the byte reader checks only
internal consistency. The [package contract](card8a-portable.md) records
the limits. No remote service or transactional promotion was exercised.

## Geometry and safety

* Docling provenance is now local to the rotated visible page. Native
  coordinates remain in the source manifest. In the offset CropBox
  control, the original box [185, 300, 405, 400] maps to [35, 150, 255, 250]
  on a 300 × 300 page. A 25 × 0.1 point fill stays unselectable.
* The independent crop transform uses actual raster dimensions and
  explicit half-up device rounding. Eight quarter-turn and fractional
  tests cover two frame sizes. Two further controls caught an overly
  strict floating-point extent comparison and unrelated carrier/pixel
  rectangles before the final validation change.
* The rotated OCR probe uses a synthetic raster caption strip with
  repeated image placements. It checks sides and IDs and allows only a
  whole page on unresolved locations. Unclear gaps block a merged crop.
  R63 adds second-fetch and second-render withdrawal and a delayed
  writer after rollback. These check local return of both images together.
  No remote streaming or new authentication boundary was tested.
* The first v4 public run at `1c3b0db` kept Rev 1 on the whole page
  because the enclosing contour was treated as a background. Rev 2
  passed. A new synthetic positive failed at `ba964e1`. The final
  rule requires a spanning, closed, filled and stroked curved contour
  before treating separated interior details as subordinate in that
  case. A plain rectangular carrier and competing large bodies remain
  negative controls. Geometry can only support a review proposal.

## Measured results at the tested repair

| Linux group | Normal | Optimized |
| --- | --- | --- |
| Five new modules | 32/32 in 55.337 s | 32/32 in 40.916 s |
| Eight existing Card 8A modules | 50/50 in 42.312 s | 50/50 in 46.146 s |
| Four earlier Card 7A, 7B and 8 modules | 40/40 in 15.053 s | 40/40 in 17.078 s |

All listed CLI modes exited 0 on intended valid inputs. The unmodified
reader and the two public locator projections ran against authenticated
local Neo4j Community 5.26.12 with Java 21 and driver 6.0.3. As in the
prior Linux run, a temporary local test adapter supplied a loopback
database in place of Podman provisioning. Python 3.12.14, Docling Parse
4.7.1 and Core 2.51.1, pypdfium2 4.30.0, Pillow 11.3.0, ReportLab 4.4.9,
Tesseract 5.5.0, Ghostscript 10.05.1, OCRmyPDF 16.7.0+dfsg1,
NumPy 2.2.6, ONNX Runtime 1.23.2 and tokenizers 0.21.4 were used.
The existing scorer verified the cached E5 model and tokenizer at
`ffb93f3bd4047442299a41ebb6fa998a38507c52`. No download was needed.
Docling emitted annotations deprecation warnings. Standalone timings
include shared host contention and are not performance guarantees.

* Both modes verified 22/22 named synthetic observations, all 19 original
  page PNGs, 22/22 caption links, 2/2 exact continuations and 18/18
  eligible crops at minimum IoU .9836. Two ambiguous and two unlocated
  observations returned the page. The revision page with no named asset
  counted toward coverage. No missing, surplus, duplicate or wrong-target
  edges appeared on valid inputs. All five original repro outcomes agreed
  between modes.
* The fixture → inventory → preview CLI produced a 960 × 800 original
  and a 720 × 400 reviewed crop byte-matched against decoded source RGB
  at (120, 220, 840, 620). Both duplicate IDs produced full pages.
  Each explicit duplicate approval and the orphan request exited 2
  with no region file. These checks used local fixture possession.
* Lexical and pinned E5 each reopened 6/6 original regions over three
  searches. Each run denied five invalid requests, passed revocation
  and rollback and invoked E5 three times. The second-part withdrawal
  probes returned no images. The delayed writer could not replace the
  active generation.
* The portable smoke emitted a 376-byte pointer for two pages, two
  observed assets and three relations. Both the single-shard check and
  checkpointed retry passed. The separate mixed OCR comparison retained
  2/3 baseline and 3/3 derivative phrase hits and all nine labels and
  mapped pages. Derivatives stayed separate and private.
* Both cached NASA originals passed the pinned one-page rehearsal in
  both modes. Figure 2.1-1 was on physical page 23, printed 5 in Rev 1
  and physical page 19, printed 6 in the Langley Rev 2 copy. Both captions,
  folios, pages, exact links and reviewed crops passed, at IoU .9976
  and .9977 respectively. The disposable graph projected, replayed and
  reopened 2/2 reviewed locators and denied all eight invalid lookups.
  The samples were visible throughout development. These are regression
  results, with no claim of broader layout accuracy or reader authority.

### Full public discovery remains open on Linux

Normal discovery on the exact reviewed base (168.654 s) and the repaired
source (118.281 s) each ran 294 tests with 291 passes, two errors and
one skip. Both exited 1. `test_graph_sample` and `test_selectors` stopped
on the frozen original PDF checks before scoring. Their cause remains
unverified. `test_windows_scoring_after_docling_import` requires Windows
DLL behavior. The source pins are unchanged. No optimized full discovery
or fresh Windows/Podman run was performed. The historical 294/294
Windows result must not be attributed to this repair.

## Reproduction

Use the offline dependencies and one-thread settings in the original
receipt. On Linux, enable the disposable graph and pinned scorer. Keep
model files, private scratch directories and any approved original PDFs
outside the checkout. Run graph tests serially. Capture each exit code.
The exact commands below are grouped by purpose. Use a fresh empty
owner-only directory for each OCR mode.

```sh
export OMP_THREAD_LIMIT=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export NEAT_GRAPH_TEST=1 NEAT_RANK_TEST=1 PIP_NO_INDEX=1 AWS_EC2_METADATA_DISABLED=true
for opt in '' '-O'; do
  python -B $opt -m unittest tests.card8a_occurrences tests.card8a_competing tests.card8a_registry_review tests.card8a_metrics_review tests.card8a_release_review
  python -B $opt -m unittest tests.card8a_checks tests.card8a_guard tests.card8a_catalog tests.card8a_ocr tests.card8a_portable tests.card8a_frame tests.card8a_layout tests.card8a_projection
  python -B $opt -m unittest tests.card7a_checks tests.card7b_checks tests.card8_checks tests.card8_lifecycle
  python -B $opt -m tools.assets8a synthetic
  python -B $opt -m tools.assets8a reader --model-dir "$NEAT_MODEL_DIR"
  python -B $opt -m tools.assets8a portable
  python -B $opt -m tools.assets8a.ocr --output "$PRIVATE_OCR$opt"
done
python -B -m unittest discover -s tests -v
```

For a separately approved check with the cached, pinned NASA originals
only, run `python -B -m tools.assets8a public --originals "$PUBLIC" --graph`
and repeat with `-O`. Only physical page 23 of Rev 1 and 19 of the Langley
Rev 2 copy enter the comparison. No other pages are evaluated.

### Independent re-review

1. Compare the source and tests with the reviewed head. At `017aaab`,
   run the first command above without the later release module.
   Reproduce the five issues directly on the reviewed implementation
   as well, including the previously successful false link and self-link.
2. On the repaired source repeat the same inputs, then run all five new
   modules in both modes. Independently vary caption order, equal names,
   continuation punctuation, carrier outlines and selection gaps. Rehash
   malformed transport objects before testing read rejection. Verify
   zero writes on invalid inputs and zero approved pixels on ambiguity.
3. Follow the original [Windows replay](card8a-acceptance.md#replay-the-eleven-historical-native-checks).
   Keep its scorer preflight and optional public commands separate.
   Additionally run the five new modules under normal and optimized
   Python. Preserve the Linux-only OCR checks. Require a fresh native
   294/294 discovery with zero skips and independent review before
   recommending engineering merge.
4. Hold any corpus expansion. A window has only a local plan. A future
   coverage ledger must distinguish unprocessed, failed, processed with
   no named observations, unresolved and reviewed pages, reconcile
   overlaps and cross-window continuations, and tie every review to its
   original version. Bound reads before allocation and measure resource
   use before considering untrusted input. No sealed evaluation, full
   public handbook ingest, client material, deployment or production
   entitlement is covered here.
