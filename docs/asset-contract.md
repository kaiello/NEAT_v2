# Asset contract 1

This [specification](spec.md) distinguishes the operator's manifest,
the machine-checked index and the response seen by a reader. All text and
illustrations in the tests are fictional.

## Immutable inputs

A manifest has `schema` equal to 1, `scope`, `edition`, `source`, `labels`
and `assets`. Scope and edition are bounded lower-case slugs. Source is
a reference with `key`, `version` and lower-case hexadecimal `sha256`. For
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
