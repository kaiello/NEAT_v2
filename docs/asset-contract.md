# Asset contracts

This [specification](spec.md) distinguishes the operator's manifest,
the machine-checked index and the response seen by a reader. All text and
illustrations in the tests are fictional.

## Immutable inputs

The single-document manifest has `schema` equal to 1, `scope`, `edition`,
`source`, `labels` and `assets`. Scope and edition are bounded lower-case slugs.
Source is a reference with `key`, `version` and lower-case hexadecimal `sha256`. For
S3 the version is its exact VersionId. Resolve inputs under the configured
bucket and scope. Reject unversioned or null versions. Hash original
bytes before decoding. A different edition or different byte identity
cannot reuse the same evidence.

Use canonical UTF-8 JSON with sorted keys, compact separators, no duplicate
keys and no nonfinite numbers. Domain-separated SHA-256 identifiers bind
the build to the manifest pin, scope, edition, source pin and extraction
profile. Bind the asset to that build and its declared identity. Bind
evidence to the asset and the checked locator and literal text. Exclude
volatile request IDs, generation, timestamps and local paths from those IDs.
Changing the contract or extraction rules requires a new profile and build.

## Source locations

- One label entry per original physical page in file order. `index` starts at
  zero and the PDF viewer page equals `index + 1`. A known printed label must
  match a unique exact page marker. Use null only when no marker is present.
  Never derive it from a neighbor. A printed label is not a viewer index.
- Each asset has `key`, `kind` and ordered `parts`. A part specifies the page
  `index` and a unique exact `quote` on that page. Preserve the visible
  caption, line or definition as extracted. Record page method, line number,
  text digest and locator. OCR text must match the trusted transcription.
  An OCR confidence score alone never verifies a quote.
- Native extraction uses the page text layer. OCR uses a fixed raster scale
  on a textless page. Fonts, glyph shapes, detected boxes and OCR layout
  do not authorize interpreting or isolating a panel. This version emits
  whole-page locators only. Reject region or font assertions. A future
  region requires source verification, explicit coordinates and units,
  page rotation, crop box, origin and a reversible transform to PDF space.

## Asset and relationship rules

A `definition` binds its literal term and wording. A separate `text` asset
can hold prose. A `figure` or `image` binds a visible caption to the
original page. A `table` can bind its title and verified lines to their
source pages. It makes no claim about unstated cells. OCR is provenance
for any of these types, never a substitute for the type.

A declared `see` must be explicitly supported by a source line and resolve
to one known target in this build. The order of a redirect and its
destination matters. Ordered subsequent pages are continuations of the
same asset. The original page links represent verified supports. Related
text search hits remain candidates. Keep these meanings distinct.

| Request | Required evidence |
| --- | --- |
| Pull angle | Literal redirect followed by the drag angle definition |
| Toe temper | Explicit reference to B23(J) and the referenced caption |
| B23(J) | Ordered source pages with their own printed labels, no invented crop |
| B16A, B16B or B16C | Only the exact named variant |
| B16 | Alternatives for the family, no selected variant |

The [acceptance cases](acceptance.md) check versions, source bytes,
locators, ambiguity, access changes and rollback independently.

## Operator and reader interfaces

Use the [single-PDF builder](../neat/fixtures.py) or the
[bundle builder](../neat/bench.py) for the exact object shapes.
A deployment fixes the bucket and scope. A trusted operator pins
`manifests/{scope}/{edition}.json` and the manifest pins
`sources/{scope}/{edition}.pdf` or each [bundle member](#schema-2-bundle).
The ingest event contains only `manifest` with the three reference fields
above. The returned build identifies
`artifacts/{scope}/{build}.json` through a completed build record.

Use this first Index event shape with a real build digest and approved
subject list only after console review. The examples are fictional.

```json
{
  "build": "<64 lowercase hex characters>",
  "expected": 0,
  "access": {"read": ["reader", "limited"], "source": ["reader"]}
}
```

Only members of `read` may receive quotes. Only the `source` subset may
obtain a whole PDF or any of its bytes. Each change compares `expected`
to the current generation and advances by one. To change access, submit the
current build and replacement grants. To promote a different build or roll
back, omit `access`. No release can restore a revoked grant. These are
whole-edition rights. Redacted or per-panel access needs a different contract.

Search accepts `POST /pilot/v1/search` with a JSON object containing
`question` and optionally `edition` and positive integer `generation` as
preconditions. Return the literal result, ambiguity, candidates, or
abstention. Missing or stale rights withhold evidence. For Source, use
the returned path and query unchanged. An approved client sends the
Cognito ID token in `Authorization` and `Accept: application/pdf` first
for each GET. An optional `Range: bytes=0-4` requests just the signature.
The viewer consumes the physical page fragment locally. Search and Source
reopen the manifest and original by version and digest and reconstruct
records from the completed extraction. No second OCR pass runs on a read.

## First profile limits

Reserve lines beginning with the standalone word Page for an exact
`Page <label>` marker. Use alphanumeric labels with optional internal
hyphens. Keep labels unique in one edition. Normalize page text to trimmed
nonempty lines joined by LF. Line numbers start at one and offsets are
zero-based Unicode code points with exclusive ends. The text digest covers
that normalized unit. Record the extraction profile in the index. Pin
the runtime and model hashes alongside the release.

Use a single literal line for a term, such as `pull angle: See drag angle.`.
A text key must occur in its cited line. Use `Figure B23(J): ...` followed
by `Figure B23(J) (continued): ...` in physical order. Image and table
captions follow the same grammar with their own type. Table rows follow
their title contiguously. Reject missing recognized continuations and
any declared region. The trusted manifest determines the inventory.
Unlisted illustrations are not automatically discovered.

Cap originals and checked artifacts at 3 MiB each. Enforce 1–16 pages,
4,800 pixels per edge and 16 million pixels per page at 240 dpi, up to
64,000 line characters per page, 128 assets, 16 parts per asset and
1,024 characters per quote. Mixed pages with a native text layer do not
receive region OCR. Review every scan against its trusted transcription.

## Schema 2 bundle

Keep one scope, edition, build ticket, generation and access policy.
The manifest at `manifests/{scope}/{edition}.json` has exactly `schema`
(integer 2), `scope`, `edition` and `documents`. Each of two to four
document slugs maps to a separate `source`, `labels` and `assets`.
Use the immutable key `sources/{scope}/{edition}/{document}.pdf` with
an exact version and SHA-256. All schema 1 PDF verification rules
apply per original. Keep at most 128 assets in total.

Require globally unique qualified asset keys and validate all explicit
references as one graph. For example a guide entry may point to an atlas
caption. A repeated short component name may require qualification.
Each part is bound to the document slug and its local page numbering.
A bundle result uses `sources` keyed only by the returned document
slugs, each carrying `version` and `sha256`. A schema 1 result keeps its
original singular `source` field. Every bundle link carries its document
in addition to build, edition, generation, evidence ID and physical page.
A different document must never be substituted, even when page labels
match. Read and source grants cover the entire bundle. Never bundle
documents with different reader populations.

## Relay extensions

A single-line text asset may explicitly cite one captioned figure, image
or table in the active build. Require a complete printed identifier and a
matching kind if printed. Reopen the prose and the destination separately.
A textual mention creates no edge without a validated declaration.

Treat a page with only a native page marker as a scan candidate. Preserve
the exact native marker once, reject conflicts and label the result OCR.
Never rewrite the PDF. A draft uses private temporary object versions and
is for operator review only. Replace its source pins with actual immutable
versions before ingestion. Verify omissions, inferred row boundaries,
labels, text keys and links against every page.

## Handoff pack

Use an immutable, operator-reviewed synthetic directory under ignored
`out/` or an external temporary directory. Do not use symlinks, junctions,
nested repositories, hidden inputs or an in-place output. Supply exactly
`manifest.json`, `cases.json` and `pdfs/`. JSON is UTF-8. Each PDF is at
most 3 MiB and 16 pages. The existing asset and extraction limits apply.

The manifest uses the same schema 1 or 2 fields and exact quoted parts
described above. For this local transport only, each `source` can be
`{"file":"guide.pdf","sha256":"<64 lowercase hex digits>"}` or a plain
SHA-256 digest. A draft's full source pin with the proper logical object
key is also accepted. Put only simple PDF filenames in `pdfs/`. With
digest-only or draft pins use the document slug plus `.pdf` for bundles
and the sole PDF for schema 1. Match files one to one and verify all
hashes before staging. Fresh local object versions replace transport
pins. Never trust an ambient bucket or fetch a missing original.

The cases array contains one or more required positive checks and can
also contain negative and ambiguity checks. For example, for a pack
defining P8 and both seals, use these three cases.

```json
[
  {"question":"Show P8", "mode":"support", "expected":["P8"]},
  {"question":"Show the seal", "mode":"ambiguous", "expected":["inboard seal","outboard seal"]},
  {"question":"Crop P8", "mode":"abstain", "expected":[]}
]
```

Use exact, distinct, case-sensitive seed keys for support (one to three)
and ordered choices for ambiguity (two to three). A positive requires all
named seeds, their complete routes and only their evidence. Recheck each
returned link against fresh extraction and the operator's quoted parts.
No negative or ambiguity may return evidence. The verifier leaves the
input unchanged. An independent operator should supply all three modes
and audit the draft's prose keys and table boundaries before sign-off.
