# PR #10 · Visible graphic support

R61, R62 and R67 development evidence for independent final review.
The [v5 receipt](card8a-rereview.md), original PDF pins, synthetic
gold and scoring thresholds are unchanged. No default reader, grant,
package envelope or deployment change.

| Checkpoint | Commit | Tree |
| --- | --- | --- |
| Reviewed public head | `990fb70cd2bb1c664ced45cc66325ffc02c081ce` | `b05b6bc028381c04d34c05169e404f57e5acf2d1` |
| Tested source | `b33664ba9d1ced2083e44e2abd2df7a6db2010ff` | `1783eac483c7d4b5ddf6b7f08922084de568f0ad` |

## What failed

At `879b256`, five new tests and two profile controls produced 16
failed assertions including subtests per mode. A capital H spanning the
entire proposed rectangle also passed as a drawing. At `7ef737a`, six tests
and the two profile controls produced 18 failures per mode against v5.

In each pair the first page PNGs were byte-identical. On v5 the CLI
refused pinned review of each control and emitted a crop for each
variant. The digest prefixes identify pages on this Linux renderer.

| First-page control and variant | PNG SHA-256 prefix | Variant on v5 | Both on v6 |
| --- | --- | --- | --- |
| Two panels, with or without inset white carrier | `8d0eb972b780` | 920 × 670 crop | Ambiguous, page only |
| Two grids, same inset | `12244ce30de6` | 920 × 670 crop | Ambiguous, page only |
| Native text, with or without fully covered fill | `309d06433e0a` | 440 × 200 crop and false edge | Unlocated, page only, no edge |

The first repair at `10a8c9e` blocked those cases. A local operator
who rewrote the manifest and all pins could still obtain a text-only
crop by naming unrelated graphics as members of a split drawing. At `556d5df`, the re-pinned case and a real
split drawing with interior gaps both returned regions against the new
page-only expectation. Two of eight tests failed in each mode. The
intermediate run was stopped and restarted on the tested source.

## Boundary and measured cost

In a grayscale copy of the original frame, mark pixels darker than 248. Discount
top-level PDF text and unexamined forms within their transformed bounds
plus one pixel. Require remaining ink in every interior row and column,
allowing one outer pixel per side for stroke bounds. This veto applies
to the dominant component before it can raise the competing-area cutoff
and to the proposed location before linking. For an explicitly split
location, check the carrier and its members separately. At delivery
check the entire requested rectangle again on the verified frame.
No supplied member can stand in for that rectangle. Only original
RGB pixels can be returned. A uniform interior still returns a page.

**Separate development controls.** A comparison of v5 and v6 previews
gave the following results in both modes. Keep these outside
the benchmark totals.

| Control | v5 | v6 |
| --- | --- | --- |
| Earlier M45 split drawing and C2 outlined drawing with separate blocks | 2 reviewed regions | 2 located candidates, both page-only |
| New F1 paired posts in a single disconnected path | 1 region | Unlocated, page only |
| Detailed A1 linework with ordinary text | 2 regions and exact edge | 2 regions and exact edge |
| Rotated reused raster placements | 8 regions | 8 regions |
| Solid W12 swatch | Whole page | Whole page |

This deliberately loses disconnected or sparse crops. Pixel coverage
cannot prove object identity, interpret artwork or settle every overlay.
A local digest is meaningful only with an independently trusted source
and decision. Registry validation checks consistency. It does not run
a second PDF extractor. Preserve old artifacts separately. Re-extract
from original bytes, verify the full physical plan and review again under
`docling47-pdfium430-en240-v6`. The only edits to older tests advance the current
profile assertion and add v5 to the v3/v4 rejection checks.

## Linux replay

| Group | Normal | Optimized |
| --- | --- | --- |
| New pixel support tests | 8/8 in 2.875 s | 8/8 in 5.127 s |
| Qualifier and visibility tests | 12/12 in 14.904 s | 12/12 in 22.046 s |
| Prior review modules with current profile | 32/32 in 65.339 s | 32/32 in 78.765 s |
| Earlier Card 8A modules | 50/50 in 53.400 s | 50/50 in 39.781 s |
| Card 7A, 7B and 8 modules | 40/40 in 24.993 s | 40/40 in 12.718 s |

Each mode passed 142/142 tests. The following measurements describe the
individual checks and supplemental CLI runs.

* All six paired CLI requests and the five earlier negative probes
  refused pinned review with exit 2 and no output file. All eleven
  unreviewed pages matched their original PNG digests. Re-pinned
  unsupported locations returned only the page. The fixture produced
  a 960 × 800 page and a 720 × 400 reviewed crop matching its exact RGB
  rectangle. Both duplicate captions remained page-only.
* The frozen synthetic benchmark retained 22/22 observations and caption
  links, 19/19 original pages, 2/2 exact continuations, 18/18 eligible
  crops, minimum IoU .9836 and four expected fallbacks. No extra links.
  A separate full registry check retained 4/4 qualified joins and refused
  8/8 parent–child mismatches. A genuine v5 package that had carried
  the false edge failed all eight reuse attempts under v6 with zero store
  reads. The portable smoke passed single-page read and retry with a
  376-byte pointer. OCR phrase hits remained 2/3 native and 3/3 on the
  separate derivative, with nine mapped pages.
* Lexical and E5 each reopened 6/6 regions. The reader recorded three E5
  calls, five denials and successful revocation and rollback. With synthetic
  documents, local Neo4j reopened 2/2 locators and denied 8/8 invalid
  lookups. Second-part withdrawal and stale-writer checks passed.

Normal public discovery exited 1 after 107.880 s. Of 294 tests,
291 passed. The known Linux original-PDF errors in `test_graph_sample`
and `test_selectors` still occur before scoring. The underlying cause
remains unverified. `test_windows_scoring_after_docling_import` was
skipped. No optimized full discovery was run.

## Independent reproduction

Use the [previous Linux setup and commands](card8a-review.md#reproduction)
and [v5 checks](card8a-rereview.md#reproduce-and-independently-review).
Omit the optional public-document rehearsal.
The same offline stack used Python 3.12.14, Docling Parse 4.7.1, Core
2.51.1, pypdfium2 4.30.0, Pillow 11.3.0, ReportLab 4.4.9, Tesseract
5.5.0, OCRmyPDF 16.7.0+dfsg1, Neo4j Community 5.26.12 on Java 21 and
the pinned E5 revision `ffb93f3bd4047442299a41ebb6fa998a38507c52`.
A temporary loopback adapter supplied the authenticated database in
place of Podman startup. Run graph users serially. Timings include
shared host contention.

1. At `7ef737a` run the first command. At `556d5df` and the tested
   revision run the second. Repeat with `-O` after `-B`.

   ```sh
   python -B -m unittest tests.card8a_support tests.card8a_registry_review.Registry.test_sparse_plan_and_independent_reader_control tests.card8a_registry_review.Registry.test_old_profile_cannot_be_selected_even_explicitly
   python -B -m unittest tests.card8a_support
   ```

2. Write private synthetic PDFs using
   [the paired builders](../tests/card8a_support.py). Run
   `nested("Figure", flag)`, `nested("Table", flag)` and `borrowed(flag)`
   for both boolean values. Use the [inventory and preview commands](card8a.md#how-to-use-the-local-experiment)
   on all physical pages, omitting `--pages`. Request the first asset
   with a separately pinned decision and then without it. Compare raw
   PNG bytes and full registry edges with an independent one- or two-page
   plan. Independently vary the inset and text position. Retain the
   `borrowed(False, visible=True)` control.
3. Recheck the positive examples using the split drawing in
   [layout](../tests/card8a_layout.py) and last outlined case in
   [competition](../tests/card8a_competing.py). Request the first
   reviewed region on each. Check the full page digest on fallback. Use
   `tests.card8a_competing.rotated_bays()` for the eight reused placements.
4. Require independent final review and fresh native verification.
   Add `Invoke-NeatAssetCheck @flags -m unittest tests.card8a_support`
   inside the [native loop](card8a-acceptance.md#replay-the-eleven-historical-native-checks)
   alongside the prior 32 and 12 groups. Require 294/294 with no skips.
   Keep the scorer preflight separate. No Windows/Podman, public
   originals, real ingestion, unseen evaluation or deployment ran here.
   Earlier NASA measurements remain historical. Hold expansion pending
   independent layout witnesses, occurrence truth, coverage reconciliation
   across windows and bounded reads before allocation.
