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
  M --> S[Versioned root and per-page registry shards]
  S -. document version only .-> C[Optional catalog export]
```

The [v7 receipt](card8a-paper.md) records how the paper color and
native lettering affect locations, continuation links and previews.
The [v6 receipt](card8a-support.md) records the stricter pixel check
and which earlier examples now return pages.
The [v5 re-review receipt](card8a-rereview.md) covers qualified captions,
competing grids and visible pixel support. The [v4 receipt](card8a-review.md)
preserves the earlier repair results.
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

## How to use the local experiment

See the [measurement log](card8a-acceptance.md) for gates and dependencies,
[OCR mapping](card8a-ocr.md), [portable package](card8a-portable.md) and
[optional OpenMetadata projection](card8a-catalog.md). The executable
[entry point](../tools/assets8a/__main__.py) is outside the reader.
Use only trusted test material. PDF processing here has size and geometry
bounds but no untrusted-file sandbox. Keep outputs private and outside
Git. Choose a fresh directory. The following is a POSIX example.

```sh
set -eu
export OMP_THREAD_LIMIT=1
umask 077
D=$(mktemp -d)
python -B -m tools.assets8a fixture --edition r1 --output "$D/book.pdf"
HASH=$(sha256sum "$D/book.pdf" | cut -d' ' -f1)
python -B -m tools.assets8a inventory --pdf "$D/book.pdf" --sha256 "$HASH" \
  --scope pavilion --edition r1 --document manual --version "$HASH" \
  --pages 1 2 --output "$D/inventory.json"
PIN=$(sha256sum "$D/inventory.json" | cut -d' ' -f1)
ID=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["assets"][0]["id"])' "$D/inventory.json")
python -B -m tools.assets8a preview --pdf "$D/book.pdf" --manifest "$D/inventory.json" \
  --pin "$PIN" --asset "$ID" --output "$D/page.png"
```

For operator inspection, the review file has exactly the following JSON
fields. A reviewer must first inspect the original, page label, literal
caption, geometry and location against independent truth. Pass the
reviewer's separately pinned file via `--review FILE --review-pin SHA256`
and use a new output name. The tool never accepts a region from a caller.

```json
{"schema":"review8a/v1","manifest":"<inventory SHA-256>","ids":["<approved asset ID>"]}
```

File possession allows local inspection. These pins detect substitution
relative to a trusted decision. They do not authenticate a local caller
who can rewrite every pin. Never expose this interface directly as a
service. The synthetic [reader harness](../tools/assets8a/guard.py) uses
the original source route and checks the complete response, current
generation and source grants around both fetches and renders. A fallback
returns the original page only when the caller is entitled to that page.
No public handbook bytes enter that harness.

### Implementation choices

* [DoclingDocument](https://docling-project.github.io/docling/concepts/docling_document/)
  represents text items, captions, pictures, tables and provenance.
  This experiment combines Docling Parse cells and PDFium placements,
  then constructs Docling Core objects. It runs no pretrained layout
  detector. A table proposal identifies a region without interpreting
  cells. Uppercase and numbered lines are section hints only.
* Profile `docling47-pdfium430-en240-v7` records one-based physical
  location and zero-based source index. An extraction change needs a
  new profile and review. Each manifest pins the full original, page
  PNGs and exact scope, document, edition and immutable source version.
  Record provider-specific versions separately if a deployment cannot
  use the bounded ASCII version format. Never infer the latest version.
* [PDFium transforms](https://pdfium.googlesource.com/pdfium/+/refs/heads/main/public/fpdfview.h)
  use the render's dimensions and rotation. Boxes use the effective
  visible PDF frame in user space. PNG rectangles use a top-left origin,
  right and bottom exclusive, like pixel regions in
  [IIIF Image API 3](https://iiif.io/api/image/3.0/). No public IIIF
  server, arbitrary region API or URL template is exposed. Annotations
  and interactive forms are disabled. The preview crops the exact
  checked RGB frame. The pins depend on PDFium and PNG encoder versions.
* Tesseract's English word boxes support positioning in a scanned
  original. The separate OCRmyPDF comparison uses a derived searchable
  PDF and verifies its page map. No sidecar, OCR text, catalog property,
  graph hit or placement alone authorizes any pixels. Companion derivative
  and full manifest bytes need separate versioned records before any
  remote use. The portable registry omits the redundant layout tree.
* Geometric clustering, horizontal bands, isolated numeric footers and
  caption syntax are hypotheses. Sparse art, multi-column layouts,
  faint boundaries, invisible text or overlays, nested forms, inherited
  boxes, unusual units, multilingual material, duplicate text and
  missing captions can defeat them. Keep ambiguous objects and unexamined
  pages unresolved. Use separate reviewed examples before broadening scope.

## PR #10 review · R61, R62, R66 and R67

Keep the earlier measurements under extraction profile v3. This change
uses `docling47-pdfium430-en240-v4`. The envelope remains `assets8a/v1`
and `portable8a/v1`. V4 binds identity under `original-asset-v2` to the
ordinal of the caption on its physical page, starting at zero. Do not
reinterpret v3 IDs, manifest digests, roots or approvals. Retain those
with their historical reader and re-extract and review before promotion.
No change to default ingestion, authorization, reader or delivery.

Freeze independent controls before implementation. Fail closed on all
incorrect approvals. A valid original can still be viewed as a whole
page by the authorized holder of an unresolved observation.

1. Parse identifier, explicit continuation and optional title in order.
   Preserve the literal text. Do not backtrack through any numeric segment
   to manufacture a title. A continuation needs a unique localized source
   and exactly one matching localized predecessor on the preceding
   physical page. Require the same name and kind. Reject orphan, stale,
   self, duplicate, ambiguous, skipped and cross-kind continuations.
2. Keep native component rectangles in grouped vector placements. Large
   visibly separate bodies sharing a carrier compete for the caption.
   No unique review or crop may result. Retain the positive control
   requiring a dominant drawing and small supported fragments.
3. Keep duplicate captions as distinct page-local observations. Require
   stable IDs in overlapping windows, explicit ambiguity, whole-page
   preview only and successful portable round trip.
4. Preserve an extraction plan containing original page count and ordered
   selected physical pages. Require typed nested geometry, placement
   ownership, reference uniqueness and relation integrity on write and
   read. An independent trusted plan is required to vouch for coverage
   during promotion. Transport alone cannot verify PDF semantics.
5. Compare all selected pages, including pages with no expected assets,
   to an independent plan. Match exact caption and continuation endpoints
   and multiplicity. Disallow review on incomplete coverage or bad links.
   Report unresolved and fallback reasons. Retain all earlier gold and IoU
   thresholds. Use actual render dimensions and explicit pixel rounding.

Use original PDF coordinates for locators. Express Docling provenance
inside the rotated visible page. Keep subpixel shapes as unselectable
observations. Separate adjacent OCR captions only with sufficient
positional evidence. Require normal and optimized controls, existing
public regression probes, CLI replay and a separate review. Do not infer
full-corpus coverage from these checks. Keep expansion blocked until
planned pages, failures, overlaps and cross-window chains are reconciled.

### R61 · Distinguish enclosed details from competing plates

Preserve the first v4 public run. Rev 1 fell back to the whole page
because several internal panels competed after the spanning outline
was treated as a background. Rev 2 passed. Require an additional
synthetic control before refining this case. A group can claim a
dominant body when one closed, filled and stroked nonrectangular
vector path spans its bounds and all internal parts occupy at most
one quarter of those bounds each. Require a continuous visible band,
small subordinate neighbors and independent review as before. An
enclosing rectangular carrier, two large panels or missing visible
support must still withhold the crop.

## PR #10 re-review · R61, R62 and R67

Pin the following controls before changing the implementation. Keep
the v3 and v4 receipts and benchmark gold. Profile
`docling47-pdfium430-en240-v5` changes extraction and therefore all
profile-bound asset IDs. Preserve earlier packages separately. Reopen
the original, extract the selected pages again, validate the complete
registry against the independent plan and require fresh review. Do not
retag manifests or reuse approvals. Keep the v1 transport envelopes
and the v2 occurrence identity construction.

* Consume a complete identifier before an explicit marker or a title.
  Keep `B23(J)` distinct from `B23` and `2.1-A` distinct from `2.1`.
  A colon starts a title. An ordinary title beginning with “Continued”
  supplies no continuation evidence. Withhold recognition on uncertain
  suffixes. Check the exact edge in both directions and isolate page 2.
* Apply the same competing-body veto to tables and figures. Establish
  visible components before comparing their size and separation. A
  white decoration that leaves the rendered page unchanged must never
  turn competing grids or panels into a reviewable region. Retain
  dominant-body and spanning-outline positive controls.
* Check the final original frame, including overpaint. Retain blank
  vector and raster objects as placements only. They cannot establish
  a location or predecessor, even with a pinned decision. A solid
  swatch needs visible contrast with its surroundings to localize it.
  Never emit a uniform crop, even when the shape boundary is visible
  on the whole page. Recheck the verified pixels at preview time.

Exercise both Python modes and the actual inventory and preview CLI.
Keep the original reader, corpus limits and pending coverage gates.

## R61, R62 and R67 · Visible support before selection

Under `docling47-pdfium430-en240-v6`, keep the original page and
caption when graphic support is uncertain. Require the original frame
to show ink across the proposed width and height after discounting
native text. Allow one outer pixel per side for PDFium stroke bounds.
For an explicitly split drawing check its carrier and each named
subordinate placement. Preserve the existing competition, outline,
perimeter, approval and source checks. This is a veto only. Do not infer
a new location from the discounted image. Always return original pixels.

Freeze [paired controls](../tests/card8a_support.py) before changing
behavior. An invisible inset on a common white carrier must leave two
competing panels or grids page-only. Ordinary lettering over a covered
shape cannot create a region or predecessor. Check both pages and
the entire registry with an independent selection plan. Verify pixel
support again before an approved crop. Keep a detailed positive pair
and record the separate cost of withholding a real disconnected path.
Preserve all prior gold, thresholds and results. Re-extract and review
from the original under v6. Earlier roots and decisions remain historical.

For delivery, require the whole requested rectangle to pass the pixel
check. Separate members may support a page location, but cannot authorize
a crop with a blank row or column through its interior. A re-pinned
manifest pointing at unrelated marks must still return only the page.

## R61, R62 and R67 · Paper and lettering

Under `docling47-pdfium430-en240-v7`, require a uniform RGB perimeter
before inferring a page background. Withhold the location when it is
uncertain. Use one classification for band detection, competition,
location and delivery. Exclude native text and unexamined forms.
Keep valid paper pixels for contrast. Require graphic marks to differ
from paper by at least eight luminance levels in either direction.
Keep the v6 projection and one-pixel stroke allowance. A uniform
non-text remainder can support only a location with visible contrast
on all four sides. Release a crop only when the requested rectangle
itself also has non-text detail. Always use the original RGB pixels.

Freeze [the paired paper tests](../tests/card8a_paper.py) first.
A covered object on uniform paper must leave the same page, no eligible
predecessor and no continuation after full package reload. Include
white, near-white, saturated and dark paper, real contrasting linework,
a mixed perimeter and re-pinned review attempts. Report any loss of
crops separately. Preserve earlier pins, receipts and benchmarks.
Re-extract from the original and review again before using v7.
