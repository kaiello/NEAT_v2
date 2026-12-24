# R67 · Portable inventory packages

This local experiment extends [Card 8A](card8a.md). One package holds one
bounded page selection from one immutable original. A producer calls
`export(store, manifest, original, previous=None)`. A consumer calls
`load(store, invocation, scope=trusted_scope, original=trusted_original, profile=trusted_profile)`.
Each store operation exchanges bytes with an exact object reference containing
`key`, `version` and lower-case SHA-256. A trusted caller supplies the selected
invocation and the expected original independently. No request can authorize
a scope or switch the publication.

## Wire contract

* The invocation has exactly `schema`, `scope`, `profile`, `package_id` and `root`.
  `root` is a versioned reference. Canonical UTF-8 JSON is limited to 2 KiB.
  It contains no file paths, credentials, URLs, PDF bytes or extracted text.
* Export copies the extraction profile from the validated manifest. All
  operations use a trusted profile supplied independently or pinned by
  default. Full reads, single-page reads and retries reject missing,
  malformed or mismatched invocation profiles before any store I/O. This
  includes earlier four-field pointers. After reading the root, check
  `header.profile` against the same trusted value before fetching the PDF
  or any shard. The `portable8a/v1` envelope now supports only the
  `assets8a/v1` payload with profile `docling47-pdfium430-en240-v7`.
  V6 could combine colored paper with text contrast to infer a false
  continuation. See the [v7 replay](card8a-paper.md) for migration checks.
  V5 could count lettering as graphic support. V4 also lacks qualified
  identifier checks. V3 lacks the page plan, component bounds and caption
  occurrence. Preserve earlier packages separately. Re-extract from the
  original and re-review under v7 before publishing a new root.
* The private root contains the package schema `portable8a/v1`, package ID,
  original reference, document header and ordered shard references. The
  header preserves the R61 schema, profile, scope, edition, document slug,
  source version and digest, physical page count and required `plan`.
  Limit the root to 64 KiB.
* Each canonical shard contains schema, package ID, one physical page record,
  its candidate registry and all relations **originating** on that page.
  Keep original page numbers, geometry, text, placements, validation status,
  caption references, candidate IDs and cross-page continuations intact.
  Support 1–16 distinct pages in increasing order, up to 1024 in the original.
  Each shard is at most 2 MiB. A validating reader rejects oversized,
  missing, reordered, substituted or noncanonical objects.
* The package ID is the domain-separated SHA-256 from `core.identify` over
  `portable8a/v1`, the original reference and the portable inventory. The
  inventory retains all R61 fields except the redundant Docling `layout`
  tree. Local layout references remain opaque locators. A package digest
  cannot replace a review decision or a full preview-manifest pin.
* Validate all source and destination bindings and the original bytes
  before returning any inventory. Reject changed candidates, missing or
  extra relations, inconsistent page or caption provenance, and unsupported
  profiles. Validation checks transport and structure. It cannot establish
  that a publisher's observations match the source pixels. Keep extraction,
  manual review, grant checks and original access under their existing gates.

### R67 · Registry checks

The plan contains `page_count` and `pages`. The count must match the header
and the ordered physical selection must match the shards, including gaps.
For promotion, supply an independently recorded `plan=` for the pinned
original to `export`, `load` and any `load_page`. Without that argument the
reader checks internal consistency only. A byte-only reader cannot verify
the true PDF page count or infer which pages the operator intended.

Before the first write and on both read paths, validate exact nested
fields, frame and box bounds, text lines and placement links. Preserve raw
off-page or subpixel placements with null pixels as unselectable. Require
each vector's component bounds to span its box. A foreground placement
references one earlier carrier and may list distinct subordinate vector
members. A selected placement belongs to only one caption. Compare each
pixel edge to the recorded page transform within one device pixel. Match
PDFium's single-precision page extents before rounding up the frame size.
These checks cannot rediscover visible ink or authorize a crop.

Check each literal caption against its parsed identifier, continuation,
zero-based page-local caption ordinal and occurrence-bound ID. Check text
and picture/table references in source order within each shard. Export and
full load also check reference ownership across the window and exact
continuation targets. Only unique localized candidates can link to a
unique candidate of the same name and kind on the preceding physical page.

After a full validation and a trusted choice of root, use
`load_page(store, invocation, scope=trusted_scope, original=trusted_original, profile=trusted_profile, page=n)`
for one physical page. It verifies the root, original and one shard only.
It leaves cross-page targets as opaque IDs. It cannot recompute the logical
package ID from one shard, establish completeness or authorize a preview.
Use the full `load` for promotion and all cross-page validation.

## Storage and conditional publication

A future trusted S3 adapter would use a fixed private versioned bucket. The
following are logical object keys. No bucket or endpoint is accepted from
the invocation.

```text
sources/{scope}/{edition}/{document}.pdf
asset-packages/v1/{scope}/{package_id}/pages/{physical-page-0001}.json
asset-packages/v1/{scope}/{package_id}/root.json
```

1. Resolve the source by exact immutable version and verify its digest and
   PDF envelope within 64 MiB. Retain any lower adapter limit. A remote
   adapter must enforce byte limits while reading. Do not use latest reads.
2. Write and read back each page, then write and verify the root last.
   Return a pointer only after validation. Retry with the saved invocation
   as `previous` to verify the same package without another write. An
   uncheckpointed retry may make new object versions under the same logical
   identity. Incomplete writes remain private and unpublished.
3. A separate authorized publisher should compare the current release,
   expected generation, grants and original reference, then conditionally
   advance one active pointer. A conflict leaves the current head alone.
   The consumer must recheck active generation and grants after I/O.
   The byte adapter provides no compare-and-swap, identity or grant service.
4. An optional access-filtered catalog may receive document-version metadata
   after publication. No reader, graph, catalog, cloud SDK or layout engine
   is required to validate the portable data. Nothing is deployed here.

## Local acceptance

Run `OMP_THREAD_LIMIT=1 python -B -m unittest -v tests.card8a_portable tests.card8a_registry_review`
and repeat under `-O`. The tests use the native L-1 and L-2 synthetic pages
and a versioned in-memory store. Check round-trip equality, independent
digest verification, immutable retries, scope and version isolation, byte
bounds, candidate identities and cross-page relation integrity. Report only
aggregate counts from the optional local smoke check.

The local release simulation uses two exports of one package. Both root
manifests share a logical key and have distinct immutable versions and
digests. One unchanged reader loads each pinned version before switching
an in-memory active pointer. Pairing the first version with the second
digest must fail and leave the second release readable and active. This
simulation exercises no AWS services, Lambda builds or atomic publication.
