# Card 16A · Local PDF page evidence

## Scope and checks

R01–R04, R07–R08, R11 and R70–R71. This isolated trusted-host
experiment extends [collection delivery](card16-search.md). Preserve
the approved raw bytes, observed key, version, length, SHA-256, page
order, sealed member, grant and original-delivery checks. Leave the
portable inventory, ordinary extractors, payload budgets, selection and
production paths unchanged. No silent conversion or automatic fallback.

* Require explicit host opt-in and a reviewed `page_proof` inside a local
  `qualified/v3` document. Pin the classification, padding count, full
  transcript and quarantine count in the approved manifest. A failure
  must prevent preparation and activation of the candidate.
* Accept only an original PDF header, a valid structural cross-reference
  and a terminal EOF followed by at most 1,024 bytes of PDF whitespace
  including NUL after the optional EOF line ending. Reject extra
  payloads, conflicting markers, repaired
  tables, incorrect declared lengths, changed versions and parser
  disagreement. Never trim, rewrite or replace an original.
* Require ordinary no-password opening. Allow plain PDFs and confirmed
  Standard handlers with effective user extraction permission. Reject
  required passwords, denied or ambiguous rights and unknown handlers.
  Never pass credentials to a reader or attempt recovery. Independent
  operator approval of access and use remains mandatory.
* Verify physical counts and exact, unique native passages with PDFium
  and Docling. Bind the one-based page and line, zero-based viewer index,
  printed label if established, literal text and original version. Only
  text and definition passages qualify. Never generate a region,
  occurrence, figure claim or table value. Account for all pages and
  quarantine captions, conflicts, duplicates and pages without usable
  native evidence. No OCR substitution. A requested quarantined anchor
  or member with no verified evidence cannot pass.
* Use synthetic originals for permission, padding, structure, locator
  and grant controls. Exercise local indexed collection delivery and
  original full/range readback in both Python modes. Load pinned E5
  before mixed parser imports. No system-wide renderer or runtime change.
  Keep the separate evaluation, full migration and cloud gates open.

### Review constraints

A selected definition must carry its printed key. A text passage needs
its exact printed heading or a neutral physical page and line key.
Reconcile explicit labels with isolated footer numbers. Exclude pages
with nonpainting native text and require independent visible-page review
for other rendering ambiguities. Recheck the original's structural and
permission classification on every build replay, including attachment.

## Operator contract

Use a fresh isolated local store and graph. In addition to the
[pinned Linux environment](card14b-acceptance.md#reproduction), install
the [local metadata dependency](../tools/etl/requirements-local-pdf.txt)
in the pilot interpreter only. In a process shared with E5, call
`tools.etl.embeddings.initialize()` before importing Docling, PDFium,
PyArrow or the graph driver. The [smoke entry point](../tools/etl/local_pages_smoke.py)
checks this order without changing font selection. Keep third-party
parser diagnostics and the review callback inside the trusted host.

1. Verify the approved provider key, version, size and SHA-256 against
   the unchanged original. Freeze through `source_blocks.freeze` and
   reopen that exact receipt. The existing 64 MiB input, 1,024 pages
   per document, aggregate limits and E5 token budget apply.
2. Call [local_pages.review](../tools/etl/local_pages.py) with the
   unchanged bytes, observed reference, independently established page
   count and a private `observe` callback. For each physical page it
   receives `(page, label, accepted, excluded, unmatched)`. The maps
   use one-based Docling nonempty line numbers. Zero marks a page
   without native passage evidence. Each eligible line must also appear
   uniquely and exactly on the same PDFium page after stripping outer
   whitespace. Layout engines may order lines differently. The last
   argument counts surplus PDFium observations. Review the original
   page independently for clipping, overpainting and visibility. A
   text match or painting mode alone cannot establish pixel visibility.
3. Record the returned `transcript` and `page_proof` alongside
   `source`, `size`, `pages` and `assets` in the reviewed document.
   The transcript commits to both readers' line sets in order, original
   identity, classifications and exclusions. The proof holds schema
   `local-pages/v1`, security class, trailing padding length and total
   excluded observations. This count includes surplus lines, duplicate
   or conflicting candidates and pages with no usable native text.
   It does not measure full coverage. Never promote a quarantined
   alternative or claim uniqueness from an incomplete inventory.
4. Each approved asset has one native `passage` part with exact label
   or null, page, line, quote and null occurrence and region. A
   definition must literally begin with its key followed by a colon,
   space and content. A text key may also equal the whole line or use
   `page-2-line-3` for physical page 2, line 3. A document with no
   approved passage cannot activate. Keep unresolved objects and scans
   in private review. No page label is inferred from the viewer index.
5. Independently approve the canonical member and collection. Pass
   `local_pages=True` only as a trusted operator to [editions.stage,
   activate, attach and rollback](../tools/etl/editions.py). Staging
   rechecks every selected anchor and seals the exact proof. Build
   replay verifies source bytes, policy and immutable receipts, reusing
   the completed transcript. Changed policy or parser versions require
   fresh review. Use exact document, edition, version and key pins for
   isolated readback. Keep broader selection and evaluation separate.

The [admission check](../tools/etl/local_pdf.py) accepts only PDF
whitespace bytes 00, 09, 0A, 0C, 0D and 20 (hex) after an optional
terminal line ending. It checks an exact initial header, terminal
`startxref` offset and table or stream boundary, PDFium xref validity,
strict pypdf metadata and physical page count. The plain class requires
agreement on absence of security metadata. The Standard class requires
a parsed handler name, matching revision and positive effective user
extraction rights from both libraries. A required password, unavailable
reader capability or disagreement closes the job. Never use this check
as general file sanitization or to infer permission to redistribute.

## Synthetic measurements

Base `227d295cc9b157b6f7a40e69882df550f36de811` had prior native
parity on the bounded collection exercise. This successor needs its
own independent and native checks. Earlier strict extraction remains
unchanged. At `8784289` the first live run succeeded. Further controls
at `f8ada33` reproduced five failures involving unsupported key aliases,
a conflicting footer, invisible text and missed permission drift on
replay. All controls remain.

Runtime `724b984f697a2bd552ffeefbc6f23efb02e4102c`, tree
`44ad149ac511913bcffd20392cc223e9c2afdf66`, passed both Linux modes.
The test-only extension at `da8d6a0` added parser disagreement,
per-page reporting and import order checks. Run each Python command
again with `-O` after `-B`. Use Python 3.12.14, pypdf 6.21.4 and the
pinned environment above.

~~~sh
export OMP_THREAD_LIMIT=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false AWS_EC2_METADATA_DISABLED=true
export NEAT_RANK_TEST=1
python -B -m unittest -v tools.etl.test_local_pages
python -B -c 'from tools.etl import embeddings; embeddings.initialize(); import unittest; unittest.main(module=None)' -v tools.etl.test_editions tools.etl.test_edition_lifecycle tools.etl.test_source_blocks tools.etl.test_collection_search tools.etl.test_volumes tools.etl.hybrid.test_volumes
python -B -m tools.etl.local_pages_smoke
~~~

Per mode, 12/12 focused checks expanded to 15/15, and 48/48 related
controls passed. Generated Standard R2 and R3 originals with extraction
permission opened normally. Denied, password-required and unknown
handlers failed before Docling extraction. The padding boundary passed
at 1,024 NUL bytes and failed one byte over. No AES compatibility
claim is made.

Each live Neo4j/E5 run used a padded original and a permitted Standard
R3 original, two pages each. Four pinned questions and an ordered
two-source lookup verified six full files and six 32-byte suffixes
including the unchanged terminal padding. Read-only attachment and
one grant rotation succeeded. Three searches and four original opens
were denied. The synthetic graph had no optional relationships and
Neo4j reported absent optional edge types. No live OCR, visual-region
review, private ingestion, sealed evaluation, deployment or full-corpus
acceptance was exercised. The [migration gates](build-plan.md#card-16a--legacy-pilot-and-staged-integration)
remain in force.

## Standard R6 local compatibility contract

R01, R02, R04, R07 and R08. Exercise the existing admission checks
with pypdf's optional AES provider on newly authored synthetic Standard
R6 PDFs. The only runtime change allowed here is the optional local
dependency. Keep the default strict readers and all payload limits.

* Require ordinary no-password opening and recognized Standard R6
  metadata. Check both effective user extraction rights and permission
  validity before Docling. Printing alone cannot authorize extraction.
  Reject required passwords, unknown handlers, denied or uncertain
  rights, missing capabilities and reader disagreement.
* Verify both physical pages, exact independent line evidence, the
  original provider reference and immutable receipt. Deliver the same
  original bytes including padding. Check full and suffix reads,
  reattachment, rotation and denial through the existing collection.
* Use fresh synthetic files only. Never give credentials to readers,
  create alternative copies for access or change protections on an
  existing document. Retain the earlier failures and separate native,
  private, selection, full coverage and adoption gates.

## Standard R6 synthetic results

The earlier isolated review at `ecd3da15` remains separate. Its local
reader already checks the named handler, matching revisions and
extraction rights. In a clean process with pypdf alone, an otherwise
eligible R6 fixture failed with a missing provider and no page proof.
The [optional local requirements](../tools/etl/requirements-local-pdf.txt)
now select `pypdf[crypto]==6.21.4` and `cryptography==50.0.0`.
No credentials, reader policy changes or alternate originals are needed.

Tested Linux revision `7dc0e49c80a2c3ee3e98647bed9b784f35e134b0`,
tree `310881d69168de51cff0016a6f0ff3c0be9195ef`. Use the same
environment above with the optional requirements. Repeat with `-O`
after `-B`.

~~~sh
python -B -m unittest -v tools.etl.test_local_pages tools.etl.test_local_r6
python -B -m tools.etl.local_pages_smoke --r6
~~~

Each mode passed 21/21 checks including six new R6 controls. Print-only
and password-required originals stopped before text extraction. Missing
or inconsistent permissions, an unknown handler report, invalid tails,
changed identity or anchors and a failed permission recheck blocked
acceptance. The live Neo4j/E5 collection used two fresh two-page
originals, permitted Standard R3 and Standard R6. The R6 file had 369
bytes of trailing padding. Four pinned questions and one ordered lookup
returned six exact full originals and nine exact ranges, including three
R6 reads spanning EOF. Read-only reattachment and one grant rotation
succeeded. Three searches were withheld and four original opens denied.

This measures the generated cases only. Require independent review,
native parity, authorized scope and private page verification before
pilot use. Wider selection, full-corpus coverage, independent evaluation
and deployment remain separate gates.
