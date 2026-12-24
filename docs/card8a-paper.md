# PR #10 · Paper color and native lettering

R61, R62 and R67 development evidence. Independent review and native
verification remain open. The default reader, grants, original pins,
synthetic gold and thresholds are unchanged.

| Checkpoint | Commit | Tree |
| --- | --- | --- |
| Reviewed v6 | `60c11fe3571a3433fdc13cb28a8e4610f16d8cb1` | `671d9e1a34b5360edb7a58a1889375d114a985f5` |
| Contract and failing tests | `421f048b0ef4f71a8106f34dda3a850fa51048d3` | `a641456ff0c9bf429216566a72dbcd77671c6864` |
| Tested v7 source | `0181c989f533a9a87e4ce28d5af4697af6030b70` | `9532ee477ae6fd3c6bf30d7d32abc108a36e169e` |

## Reproduction and repair

On v6 the CLI rendered identical first-page PNGs with and without
a fully covered rectangle beneath native lettering. Yet adding that
rectangle created a continuation that survived export and full registry
reload. A pinned review then released a 440 × 200 crop of lettering.
The seven new tests and two profile controls produced 34 failed
assertions including subtests per mode before the repair.

| CLI input on gray 245 and on red | v6 | v7 |
| --- | --- | --- |
| Native text alone | No edge, page only | No edge, page only |
| Covered fill alone | No edge, page only | No edge, page only |
| Both together | One false edge and a region per color | No edge, page only |

All six v7 requests refused pinned review with exit 2 and no file.
Without review each opened the digest-verified page. First-page PNG
SHA-256 prefixes for the pairs with lettering were `3639ec6c81d4`
and `2ed0039a1419` on this renderer. The full two-page tests also
compared white, grays 247 and 248, dark blue and green. Five of seven
covered variants had false links on v6. None did on v7. Re-pinning a
text-only placement on gray, red or dark blue still yielded only a page.

V6 counted darker paper toward coverage and used unmasked lettering for
contrast. V7 requires all four one-pixel outer edges to agree in RGB.
One classification excludes PDF text and unexamined forms from both
measurements. Unexcluded paper counts toward contrast. Only pixels at
least eight luminance levels away from the paper can support geometry.
Inventory, including predecessor selection, and preview use the same
test for marks across both axes. Preview repeats it on the entire
requested rectangle of the verified frame and requires interior contrast.
A visible uniform swatch can support a location via four intact boundaries.
Lettering on it cannot supply crop detail.

The perimeter is an inference. It cannot prove that the interior has a
single background or distinguish lettering baked into raster artwork.
Uncertain borders force page retrieval. Retain separate inspection of
the original, the physical plan and the approval. Registry validation
checks consistency and does not re-extract the drawing.

## Measured limits outside the frozen benchmark

* Two genuine outline-and-diagonal pairs on light and dark paper retained
  both exact links and all four regions. Adding a mark on the outside edge
  of the gray page cost one valid link and two regions. The first page
  became ambiguous and the second lost its predecessor. A fill only four
  luminance levels away from the background also lost its location.
* In a separate normal-mode comparison, both profiles located table
  outlines with 0.5, 1 and 1.5 point strokes. A 2-point stroke left too
  much empty margin under the one-pixel allowance and yielded a page.
  This remains a recall cost.
* Preserve the [v6 measurements](card8a-support.md) separately.
  Re-extract with `docling47-pdfium430-en240-v7` from the original, bind
  fresh IDs and repeat review. A genuine v6 package carrying the gray
  false edge failed all eight reuse checks with zero store reads. The
  earlier test edits advance the current profile and add v6 rejection
  alongside v3 through v5.

## Linux replay

| Test group | Normal | Optimized |
| --- | --- | --- |
| New paper controls | 7/7 in 11.196 s | 7/7 in 17.355 s |
| Visible support | 8/8 in 3.342 s | 8/8 in 4.878 s |
| Qualifiers and visibility | 12/12 in 16.007 s | 12/12 in 27.424 s |
| Review regressions with the current profile | 32/32 in 101.506 s | 32/32 in 59.504 s |
| Earlier Card 8A groups | 50/50 in 71.296 s | 50/50 in 40.890 s |
| Cards 7A, 7B and 8 | 40/40 in 37.505 s | 40/40 in 14.241 s |

Each mode passed 149/149. Timings include shared host load.

* The frozen benchmark retained 22/22 observations and caption links,
  19/19 page frames, 2/2 exact continuations and 18/18 eligible crops.
  Minimum IoU was .9836. The two ambiguous and two unlocated cases
  fell back as expected. No missing or extra links.
* The four light and dark linework previews matched the original
  RGB rectangles at `[199,579,641,781]`. An initial scratch invocation
  used a different version from the synthetic store and export rejected
  it. Both modes used the matching version for the successful replay.
  All eleven earlier negative CLI probes refused review and returned
  correct pages without review. Both duplicate captions stayed page-only.
  The positive fixture crop matched its 720 × 400 rectangle.
* As on v6, M45 and C2 retained locations with page-only delivery,
  F1 remained unlocated and W12 remained page-only. Detailed A1
  retained its exact link and two regions. Eight rotated raster placements
  reopened. A separate full registry check joined 4/4 qualified pairs
  and refused 8/8 parent–child mismatches.
* Portable retry and single-page read passed with a 376-byte pointer.
  OCR retained 2/3 phrase hits on the original and 3/3 on a separate
  derivative with nine mapped pages. Derivative digests differed by run.
* Lexical search and E5 each reopened 6/6 regions. The reader recorded
  three E5 calls, five denials and successful revocation and rollback.
  Synthetic Neo4j projection reopened 2/2 and denied 8/8 invalid lookups.
  Second-part withdrawal and stale-writer controls passed.

Normal public discovery exited 1 after 134.162 s. Of 294 tests,
291 passed. The original-PDF checks in `test_graph_sample` and
`test_selectors` failed before scoring on Linux. The cause remains
unverified. `test_windows_scoring_after_docling_import` was skipped.
No optimized full discovery was run.

## Independent reproduction

Use the [Linux setup and commands](card8a-review.md#reproduction) and
[v6 replay](card8a-support.md#independent-reproduction). Omit public
documents. Run graph users serially. Use CPython 3.12.14, Docling
Parse 4.7.1, Core 2.51.1, pypdfium2 4.30.0, Pillow 11.3.0, ReportLab
4.4.9, Tesseract 5.5.0, OCRmyPDF 16.7.0+dfsg1, Neo4j Community
5.26.12 on Java 21 and pinned offline E5 revision
`ffb93f3bd4047442299a41ebb6fa998a38507c52`. A temporary loopback
adapter supplied the authenticated local graph in place of Podman startup.

1. Run the first command on the failing checkpoint. Run all four
   on the tested source. Repeat each with `-O` after `-B`. The profile
   controls also belong to the 32-test group. Count them once.

   ```sh
   python -B -m unittest tests.card8a_paper tests.card8a_registry_review.Registry.test_sparse_plan_and_independent_reader_control tests.card8a_registry_review.Registry.test_old_profile_cannot_be_selected_even_explicitly
   python -B -m unittest tests.card8a_paper
   python -B -m unittest tests.card8a_support
   python -B -m unittest tests.card8a_qualifiers tests.card8a_visibility
   ```

2. Use the [synthetic paper builder](../tests/card8a_paper.py) from
   the failing checkpoint in private scratch. For gray and red try
   `paper(rgb, False)`, `paper(rgb, True)` and
   `paper(rgb, True, text=False)`. Compare the [CLI inventory and preview](card8a.md#how-to-use-the-local-experiment)
   on both versions, omitting `--pages`. Use both physical pages,
   `studio`, `r1`, `book` and `v1`. Pin the first asset separately for
   review. Also request its unreviewed page. Compare PNG bytes.
   Export and fully load with `page_count=2` and `pages=[1,2]` supplied
   independently. Check the exact edge endpoints. Repeat with visible
   linework on gray and dark blue. Vary the paper and text placement
   independently before accepting the fix.
3. Retain a genuine v6 export privately. Attempt export, load and
   single-page load under v7 with both default and explicit old profiles.
   Check old review and preview rejection and the new ID.
4. Add `Invoke-NeatAssetCheck @flags -m unittest tests.card8a_paper`
   to the [native loop](card8a-acceptance.md#replay-the-eleven-historical-native-checks)
   alongside the prior 8, 12 and 32 groups. Require 294/294 without
   skips and keep the isolated scorer preflight separate.

No Windows/Podman run, new public or client ingestion, blind evaluation
or deployment. Earlier NASA results are historical. Keep wider corpus
work on hold pending independent layout and coverage checks.

## Independent engineering review and final native replay

2026-12-24 UTC. A separate review of exact head
`df796f481806f66feda3a38fbc1d7b9393b92fed` (tree
`7fbc9627f73efa381c35c168e9146bf01d8ec5cb`) returned GO for the opt-in
engineering experiment. The reviewer reproduced the former colored-paper
false continuation and text-only crop conditions and checked all seven paper
colors, mixed borders, real light/dark linework, package rejection and
scope/version/revocation/rollback. The reviewer independently passed 149/149
targeted tests per Python mode, retaining 18/18 eligible benchmark crops.
Both historical Linux original-PDF errors and the Windows-specific skip
remain visible. This is not blind generalization or full-corpus acceptance.

The exact same head and tree passed the final native Windows CPython 3.12.7
and Podman 5.7.1 replay using the cached pinned Neo4j and local E5. A first
native run was interrupted by a session reset after 27 passing normal-mode
new tests; it was not a test failure. A fresh dedicated replay completed
all 16 steps, including the scorer preflight, on the identical source.
Reproduction follows the native command groups linked above. The POSIX-only
OCR tests were exercised separately on Linux, not counted here.

| Native group | Normal | Optimized |
| --- | ---: | ---: |
| New paper, visible support, qualifier and visibility tests | 27/27 (13.079s) | 27/27 (27.905s) |
| Prior review modules | 32/32 (86.551s) | 32/32 (83.603s) |
| Earlier native Card 8A subset | 42/42 (173.380s) | 42/42 (168.432s) |
| Prior Cards 7A, 7B and 8 | 40/40 (339.697s) | 40/40 (337.771s) |
| Synthetic, reader and portable CLI | 3/3 commands | 3/3 commands |
| Unchanged full public discovery | 294/294 (690.770s), zero skipped | Not run |

Both modes passed 141 explicit native tests and all three CLI commands.
The synthetic CLI reopened 19/19 pages, 22/22 observations and caption
links, 2/2 continuations, 18/18 eligible crops (minimum IoU .9836), and
four expected page fallbacks, with no wrong boxes, extra links or missing
pages in this fixture. Each real lexical and E5 reader lane reopened 6/6
regions, and both modes verified five denials, revocation and rollback.
Portable single-page read and retry passed with a 376-byte pointer.
The preflight and all measured commands exited zero. The verified worktree
was clean before and after execution.

The v7 profile remains experimental: preserve old editions and extraction
receipts, re-extract and re-review from pinned originals, and prefer a
whole-page link when graphic support is unclear. No new NASA or client
corpus ingestion, independently authored blind retrieval run, AWS deployment,
or production authorization was performed. The earlier independent retrieval
acceptance miss is unchanged; this review clears only the bounded engineering
experiment on the stacked feature branch.