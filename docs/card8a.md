# Card 8A · Asset inventory and original pixels

Research contract `assets8a/v1` begins at PR #9 head
`4adbe8917d16185a0ee25872b7976c9a5b8e64a7`, tree
`6f673a4979ce470427c4830aea3f43680189dc97`. Keep the deployed reader,
original approvals, limits and no-crop rules unchanged. This isolated
local experiment has no interpretation or generated answer step.

```mermaid
flowchart LR
  O[(Immutable original PDF)] --> I[Bounded physical page inventory]
  O --> D[Separate OCR derivative and page map]
  D -. candidate text .-> I
  I --> M[Candidate manifest with source locators]
  M --> V[Reviewed asset IDs and exact evidence]
  V --> G[(Evidence graph)]
  Q[Reader query] --> R[Authorized retrieval]
  G --> R
  R --> P[Recheck grants and render original]
  O --> P
  P --> B[Page PNG or approved region]
  M -. document version only .-> C[Catalog export]
```

The diagram shows intended boundaries. The spike uses a separate OCR
comparison, a synthetic reviewed reader manifest and local catalog
transport. No synchronization or remote dependency is introduced.

## Gates before implementation

* **R61 · Candidate inventory.** Use an independently generated fixture,
  paired revisions and predeclared page, caption and box truth. Pin full
  input bytes and original physical numbers. The research window accepts
  at most 16 distinct physical pages in an original of at most 64 MiB
  and 1024 pages. Keep the existing ingestion limits unchanged. Record
  page geometry, extracted lines, headings, raster placements and vector
  groups separately from named figure and table candidates. Use Docling
  Parse geometry, Docling Core picture, table and provenance objects,
  and original PDFium object positions. Keep unassigned shapes, unknown
  locations and missing continuation evidence explicit. A caption
  alone cannot certify a crop. A continuation needs a unique preceding
  caption on the adjacent physical page with matching kind and name.
* **R62 · Original preview.** Bind each asset ID to the scope, document,
  edition, immutable version, original digest, extraction profile,
  physical page, label evidence, kind, literal caption and geometry.
  Pin the private manifest separately. Keep the original PDF coordinate
  box, effective CropBox, MediaBox, rotation, units, origin, page-to-pixel
  transform and digest. Use the same PDFium device matrix as the original
  page render. Limit each render to 16 megapixels and each side to 4800
  pixels. Serve only complete pages or independently reviewed IDs whose
  proposed box meets the review boundary. Never accept user coordinates.
  Uncertain geometry gives a full page. Malformed pins, changed locators,
  stale approvals or out-of-page boxes must not return a guessed crop.
* **R63 · Authenticated synthetic lane.** Use the existing handlers, local
  store and real graph with original version and generation checks. Only
  the existing source grant permits pixels. Recheck after ranking, fetch
  and render. Match the selected page and caption to a verified search
  path and reopen original bytes. Require zero extra links or pixels on
  wrong scope, tampering, missing access, stale generation, rollback or
  in-flight revocation. Include lexical and pinned E5 search. Keep local
  file possession separate from authentication.
* **R64 · Mixed extraction.** Evaluate the existing native/Tesseract
  baseline and optional OCRmyPDF in isolation. No substitution of
  derivatives. Sidecars are partial. Preserve original and derivative
  digests and check page correspondence separately.
* **R65 · Catalog.** Project at most one typed document-version record
  per source to an access-filtered fake sink. No page entities, public
  PDF URLs, credentials, provisioning or network path.
* **R66 · Public rehearsal.** After the synthetic run, consult official
  NASA publication and distribution records. Pin the selected official
  original in each edition independently. Verify the physical page and
  printed folio visually. Freeze a narrow civilian layout window and
  hand-reviewed figure geometry before running the inventory. Keep full
  PDFs and rendered pages outside Git. Never renumber a sliced copy.
  The sample cannot establish broad coverage or reader permissions.

## Scoring and stop conditions

Report raw counts for discovery precision and recall of named assets by
kind, physical page, name and continuation. Compare the caption separately.
Record box intersection over union in original coordinates. Require at
least 0.90 and a unique, matching, manually reviewed placement before
issuing a fixture crop. Inspect page and crop pixels against independent
source truth, exercise repeated placements and rotation, report timing,
and count unknown locations and false positives. Preserve first misses.
Discovery misses keep review open. Stop on unauthorized release,
incorrect approved pixels or any unrequested evidence. Keep raw outputs
in fresh private paths and console reports aggregate-only. Use normal
and optimized Python. No packaging, independent evaluation or deployment.

## R61 and R66 · Second development pass

Keep the initial scores at `c426e18`. Neither the synthetic annotations
nor the two public windows change. The first run missed plates embedded in
scanned carriers, split vector groups, whitespace around diagram ink,
footer numbers and exact caption typography. Treat all subsequent runs
on these windows as development checks. Require additional independent
[layout controls](../tests/card8a_layout.py) before changing extraction.

* Recover original literal caption spelling only on a unique PDFium line
  agreeing with Docling after whitespace and typographic hyphen folding.
  Normalize lookup IDs separately. If a margin folio has no explicit page
  prefix, consider only isolated outer numeric runs in an unrotated footer.
  Withhold ambiguous numbers. All labels are observations pending review.
* Use original-render Tesseract word positions for scanned captions. Never
  convert a carrier spanning the caption into its own plate. On single
  figure pages, test a separated, continuous horizontal band of foreground
  supported by an underlying vector group or scanned carrier. Keep object
  rectangles and provenance alongside proposed visible bounds. No merging
  of side-by-side unsigned plates. Keep all review gates unchanged.
* Keep an observed placement stable if the preceding page is outside the
  selection. A missing predecessor still blocks review and promotion.
  An ambiguous pair and a completely absent plate remain different cases.
* Bump the extraction profile for changed proposals. Continue requiring
  exact original bytes, literal captions, labels, 0.90 minimum IoU and
  manual truth before the evaluator can approve a crop. Recheck rotated
  pages and tampered approvals. A new proposal grants no source access.

### R61 · Split drawings

At `ff7a1fc` one public placement remained unresolved. Treat multiple
adjacent vector fragments as a single candidate only when a separate,
dominant vector body supports a single visible band and every proposed
fragment is a small subordinate vector inside that band within one
point of stroke tolerance. Preserve the membership indices. Reject
standalone pairs, mixed raster/vector pairs and competing large bodies.
The caption, folio, approval, geometry and source checks still apply.
Record this as a separate development pass with a new profile.

### R66 · Optional graph rehearsal

After the complete two-edition layout and pixel gate, `public --graph`
may project only the reviewed locator from each pinned public window
to a disposable local Neo4j instance. First exercise the projection with
synthetic revisions. Require different original digests, matching lookup
names, unique pins, one reviewed physical placement per window and an
exact evidence path on two identical writes. Reject a wrong subject,
scope, edition or ticket. Reopen each authorized path against the pinned
original, verify its physical location and recheck the graph before
counting the observation. Return aggregate counts and discard pixels.
Keep the graph free of captions, original bytes, URLs, rendered images
and absolute paths. Use no published head, service credentials, production
reader, grant mutation or new upload route. A local graph test principal
can test lookup isolation only. It cannot certify reader entitlement.
