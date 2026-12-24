# PR #10 · R61, R62 and R67 re-review

This bounded development replay covers three additional review findings.
The [v4 receipt](card8a-review.md), [earlier acceptance record](card8a-acceptance.md),
source digest pins, benchmark gold and thresholds remain unchanged.
The repair changes only the isolated research implementation, tests and
documentation. The default reader and its source gate are unchanged.

| Checkpoint | Commit | Tree |
| --- | --- | --- |
| Reviewed public head | `5ac8d84681108330b691b60b80d687109dc5fc7b` | `69ecd99741075c082e82e1c499f89373e00fabcb` |
| Tested repair | `93473a970af49c901f0989ec54467bc5b0fca703` | `ca4dcf6a908111f629dbe23607cc5685983699ec` |

## First misses and corrections

The unchanged v4 review suite passed 32/32 in both modes on the public head.
At `f1896b6803f616ed64de2700be6270375f683b4a`, ten new tests and
two profile controls against the unchanged implementation produced 49
failed assertions including subtests per mode. The first repair at
`520a042` passed those twelve tests. A further punctuation probe at
`b663946` found six ambiguous marker tails per mode still treated as
ordinary titles. A detailed qualified crop passed in the same probe.
The final parser withholds those uncertain captions.

| Probe | Reproduced on v4 | Tested v5 behavior |
| --- | --- | --- |
| `B23(J)` followed by `B23(J) (continued)` | Lost qualifier and edge. Isolated second page released 440 × 200 pixels | Exact child edge after full load. Isolated second page retains its ID, refuses review and opens as a page |
| Child followed by a parent continuation | Incorrectly linked `B23` to `B23(J)` and `2.1` to `2.1-A` | Zero edges between parent and child in either order. A colon followed by “Continued operation under load” supplies an ordinary title |
| Two grids on one white carrier | Table label released a 920 × 670 region | Both figure and table require the full page |
| Two panels with a white decoration | Identical page PNG, newly approved 920 × 670 carrier | Both variants refuse approval. Filter unsupported parts before assessing relative size and separation |
| Blank predecessor | White vector, covered vector and white raster could support a false edge. Covered raster already withheld | All four variants retain observations, zero eligible predecessors, no continuation edge after full load. All four page PNGs match the caption-only reference |

The rendered grayscale frame supplies the existing ink threshold of 248.
A visible solid swatch can establish a page location when all four
adjacent one-pixel strips contrast by at least eight levels. A matching
background fails that control. An interior with uniform luminance cannot
supply a region even after review. Preview returns the verified whole
page, including for a re-pinned blank crop. A qualified plate with
visible detail reopens as a region. Repeated rectangles share pixel
checks, with a cumulative scan budget of four page areas. Missing
support withholds selection. Once unsupported components are excluded,
the minimum end and maximum start on each axis bound the gap of every
eligible pair. The dominant-body and spanning-outline controls remain.

## Compatibility

`docling47-pdfium430-en240-v5` changes the profile component of each
asset ID. Re-extract from the original, revalidate the whole package
with a trusted selection plan and obtain new review decisions. Preserve
older packages and receipts separately. Keep `original-asset-v2` and the
v1 envelopes. The earlier 32-test group advances one expected current
profile and adds explicit v4 rejection alongside v3. No other existing
test changed.

V5 rejected eight attempts per mode to reuse a genuine package created
and reopened by the reviewed v4 checkout. Export, full read and page
read failed before store I/O with default settings and with explicit v4.
Old review and preview failed too. Fresh extraction produced a distinct
asset ID.

## Linux measurements

| Group | Normal | Optimized |
| --- | --- | --- |
| New qualifier and visibility modules | 12/12 in 15.311 s | 12/12 in 46.186 s |
| Five prior review modules, current profile | 32/32 in 65.066 s | 32/32 in 63.995 s |
| Eight earlier Card 8A modules | 50/50 in 44.447 s | 50/50 in 54.030 s |
| Four earlier Card 7A, 7B and 8 modules | 40/40 in 24.722 s | 40/40 in 22.057 s |

Both modes passed all 134 targeted tests. Additional checks below
are separate from those totals.

* All five direct CLI probes that wrote regions on v4 returned exit 2
  with no output on v5 when supplied a pinned decision. Each original
  page reopened with the expected digest without review. The fixture CLI
  returned a 960 × 800 page and 720 × 400 approved region. Decoded RGB
  matched the exact page rectangle (120, 220, 840, 620). Both duplicate
  captions remained page-only.
* A full portable replay with a separate two-page plan verified 4/4
  exact joins and 8/8 denials across both kinds and both parent/child
  directions. The portable CLI verified a 376-byte pointer, single-page
  read and retry. OCR retained 2/3 baseline and 3/3 derivative phrases,
  with all nine physical pages mapped.
* Synthetic scoring retained 22/22 named observations and caption links,
  19/19 pages, 2/2 exact continuations and 18/18 eligible crops with
  minimum IoU .9836. Two ambiguous and two unlocated observations
  returned pages. No surplus links appeared.
* Reader lexical and E5 lanes each reopened 6/6 regions over three
  searches. Each run included three E5 calls, five denials, successful
  revocation and rollback.
* The two approved cached NASA Figure 2.1-1 anchors retained IoU .9976
  and .9977 on Rev 1 physical page 23 and Langley Rev 2 physical page 19.
  The disposable graph projected, replayed and reopened both locators
  and denied eight invalid lookups. No other handbook pages were scored.

Normal public discovery exited 1 in 128.748 s with 291 passes, two
errors and one skip out of 294. The same Linux failures remain visible.
`test_graph_sample` and `test_selectors` failed on frozen original PDF
checks before scoring. Their cause remains unverified.
`test_windows_scoring_after_docling_import` requires Windows. Optimized
full discovery was not run.

## Reproduce and independently review

Use Python 3.12.14 and the dependency versions and one-thread settings in
the [v4 Linux receipt](card8a-review.md#measured-results-at-the-tested-repair).
This run used those same versions, authenticated local Neo4j Community
5.26.12 on Java 21 and pinned E5 revision
`ffb93f3bd4047442299a41ebb6fa998a38507c52`. A temporary local adapter
supplied a loopback graph in place of Podman startup. Docling emitted
annotation deprecation warnings. Timings include host contention.

1. At `f1896b6` run the first command below, then repeat with `-O`.
   At `b663946` run the two additional qualifier tests in the second
   command. Inspect the original CLI behavior using the synthetic
   builders independently of the asserted results.

   ```sh
   python -B -m unittest tests.card8a_qualifiers tests.card8a_visibility tests.card8a_registry_review.Registry.test_sparse_plan_and_independent_reader_control tests.card8a_registry_review.Registry.test_old_profile_cannot_be_selected_even_explicitly
   python -B -m unittest tests.card8a_qualifiers.Qualifiers.test_ambiguous_marker_is_never_an_ordinary_parent tests.card8a_qualifiers.Qualifiers.test_qualified_pair_with_detail_reopens_a_region
   ```

2. At the tested repair run both new modules under both Python modes.
   Repeat all [previous Linux commands](card8a-review.md#reproduction)
   including the 32, 50 and 40 groups, CLIs and normal public discovery.
   Run graph users serially. Only use the separately authorized cached
   originals for the optional one-page-per-edition rehearsal.

   ```sh
   python -B -m unittest tests.card8a_qualifiers tests.card8a_visibility
   python -B -O -m unittest tests.card8a_qualifiers tests.card8a_visibility
   ```

3. Use `sheets` from [occurrences](../tests/card8a_occurrences.py) and
   `carrier` and `blank_first` from [visibility](../tests/card8a_visibility.py).
   Repeat the [inventory and preview](card8a.md#how-to-use-the-local-experiment) sequence on
   `sheets("Figure B23(J)", "Figure B23(J) (continued)")` with
   `--pages 2`. Repeat on page 1 of `carrier("Table", grids=True)`,
   `carrier("Figure", decoration=True)`, `blank_first("vector")` and
   `blank_first("raster")`. Require pinned review refusal, no output
   file and a digest-matching page without review. Independently vary
   the qualifier, carrier order and overpaint. Verify complete registry
   endpoints against an independent physical plan.
4. Require a fresh [native replay](card8a-acceptance.md#replay-the-eleven-historical-native-checks)
   with scorer preflight, both additional review groups (32 and 12)
   in each mode and public discovery 294/294 without skips. Keep Linux
   OCR and the optional public originals separate. No new Windows or
   Podman result is claimed. In the native receipt’s PowerShell session,
   add these calls inside its loop after the five existing steps.

   ```powershell
   Invoke-NeatAssetCheck @flags -m unittest tests.card8a_occurrences tests.card8a_competing tests.card8a_registry_review tests.card8a_metrics_review tests.card8a_release_review
   Invoke-NeatAssetCheck @flags -m unittest tests.card8a_qualifiers tests.card8a_visibility
   ```

The operator pins remain a local trust boundary. Pixel checks cannot
prove what an object depicts or distinguish every overlay. Hold corpus
expansion pending independent Docling witness dereferencing,
occurrence-aware truth, versioned coverage and overlap reconciliation,
cross-window continuity and bounded reads before allocation. No broader
ingestion, unseen evaluation, deployment or client entitlement was tested.
