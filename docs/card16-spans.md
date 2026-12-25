# Card 16A · Isolated native span projection

## Contract before implementation

R01–R04, R07, R08, R11, R70 and R71. Extend only the explicit
[local page profile](card16-local-pages.md). Keep previous policy,
originals, grants, one active ticket, ordinary manifests, payload limits
and the separate selection and evaluation gates intact.

* Inventory every physical page under the exact provider reference,
  version, digest and independent page count. Preserve the printed label
  if known, zero-based viewer index, line dispositions, caption candidates
  and conflicts. An unverified edition is inventory only. Never infer an
  edition, promote a raw receipt or require every caption to activate text.
* Require a separate operator-reviewed, canonical, edition-bound projection.
  Reproduce it from unchanged bytes before sealing. Use one-based nonempty
  Docling native lines after outer stripping. Confirm literal unique lines
  in PDFium and group only contiguous runs in both orders on one page.
  Join with one ASCII space, preserving internal spacing and case.
  Bind each fragment to its exact source line and character interval.
  Keep the existing qualified part shape and authenticate additional
  coordinates with a versioned document sibling and member digest.
* Retain prior span coordinates and provenance separately. Require an
  independent, exact, unique same-page native match. Disallow ambiguous,
  unsupported or changed anchors and any inferred method, crop, cell,
  continuation or figure claim. Explicitly approved captions can navigate
  to a page only. Preserve all other candidates as held.
* Pack bounded E5 passages including prefix and special tokens, without
  truncation. Preflight limits before graph writes. For this profile alone
  bound each member at 8,192 assets and parts, the collection at 32,768
  assets and parts, and either canonical manifest at 32 MiB. Persist
  oversized manifests as individually verified blocks within the existing
  3 MiB object limit. Reject oversized or incomplete inventories, conflicting
  originals and missing or damaged blocks. Never repair a sealed release.
* Limit a reviewed discovery overlay to one explicit step between exact,
  authorized, verified endpoints. Keep it separate from printed redirects.
  Never turn a discovery edge into support. Verify immutable original
  delivery, changed grants, stale links, restart and rollback.
* Test with self-authored synthetic sources, including whitespace, held
  captions, conflicting and legacy anchors, dense structural boundaries,
  explicit edition approval and authentic local graph Search and Source.
  Record measured results and unresolved gates separately.

### Additional controls from review

Preserve page dispositions in the verified member graph even for a page
with no admitted evidence. Such pages have no passage, vector or locator.
Count possible printed keys before holds and across both streams. Keep
partial fragments as navigation under a neutral page key when a run is
split. Associate a legacy ID with a returned fragment only when that
fragment covers the entire original match. Check membership authorization
before testing whether a discovery source key exists.

## Local operator handoff

Use the isolated [reader environment](card16-local-pages.md#operator-contract)
including the [optional local provider](../tools/etl/requirements-local-pdf.txt).
Initialize pinned E5 before mixed PDF or graph imports. Keep private review,
parser diagnostics and manifests inside the authorized host. Use a fresh
store with version-bound receipts. Nothing in this adapter changes the
portable reader, visual extraction or Lambda.

1. Freeze the unchanged stream with `source_blocks.freeze`. The observed
   provider key, version and SHA-256 must match the separately approved
   reference. Call [stage_inventory](../tools/etl/local_spans.py) with
   `(store, ref, byte_count, receipt, physical_page_count)` to record a
   `page-inventory/v1` registry. The inventory always has `edition=null`.
   A placeholder segment such as `unverified` in the immutable storage key
   confers no authority. This checkpoint grants no access and creates no
   answer ticket. An unknown edition stays here. Do not relabel an original
   or guess its edition to obtain a release.
2. For a separately verified edition call
   `local_spans.project(data, ref, pages, edition=edition, captions=[], holds=[], legacy=[])`.
   The exact reference must already match the approved document and
   edition. Review every proposed passage against the visible source,
   including clipping and reading order. Add explicit `{page, line}`
   holds for unsafe text and rerun. Caption approval takes an exact
   `{page, line, quote}` for page navigation. A continued caption requires
   its own witness. It gives no evidence of an occurrence, crop or parent
   relationship. A member with no verified part stays in inventory.
3. Inspect `documents[name].projection` in the returned `qualified/v3`
   member. The `native-spans/v1` sibling commits to E5, the source-bound
   page inventory, dispositions, review inputs and ordered bindings.
   A binding corresponds to the same ordinal single-part asset. The
   physical page is one-based and its index zero-based. Each line ID
   binds the provider reference, physical page, one-based nonempty
   Docling line and its full literal text. Half-open `start` and `stop`
   count Unicode code points within that stripped line. A passage joins
   up to 32 adjacent pieces with one space. At an E5 split, only separating
   ASCII spaces fall outside fragment intervals. No case folding, interior
   space collapsing, dehyphenation or OCR substitution occurs. The inherited
   native review quarantines lines above 2,048 characters. Missing safe
   token boundaries stop the job.
4. The page `states` string has one character per nonempty native line.
   `m` marks a page label, `t` eligible native text, `h` an explicit hold,
   `c` a held caption, `n` reviewed caption navigation and `x` a conflict
   or unusable line. The original proof counts exclusions before review.
   Keep `extra`, `unmatched_captions` and the caption candidate IDs for
   reconciliation. Only a verified answer release adds its physical
   pages to the ticket graph. The reader checks every page property.
   Inventory-only pages have no passage index entry or source locator.
5. For each prior receipt use the exact [legacy contract](../tools/etl/legacy_spans.py).
   Each record contains `schema="legacy-span/v1"`, `source`, `id`,
   `method`, `line`, `page`, `index`, `label`, `quote` and `sha256`.
   Pin SHA-256 over canonical JSON without that last field in a separate
   trusted review. The hash checks integrity. Authorization and provenance
   must come from that review. Nonempty LF or CRLF lines are stripped and
   joined with a single space. Both native streams must have the same
   unique literal passage, full contributing lines and offsets. Preserve
   a null prior label, a matching label or a literal matching printed
   `Page N`. Incompatible conventions stay unresolved. Keep each prior
   record beside its new native intervals in `projection.legacy`. Only a
   part covering the entire verified span carries its legacy ID. Any
   requested match failure blocks this projection. Keep unresolved items
   separately for reconciliation and review a new candidate explicitly.
6. Freeze a canonical collection with `schema="editions/spans-v1"`,
   `scope`, `members`, `links=[]` and `discovery`. This isolated profile
   uses only span members. Use one member per distinct approved original.
   Each optional discovery edge has `source` and `target` pinned by
   document, edition, version and key. Require separate owner approval of
   the complete canonical digest including this overlay. No missing or
   duplicate endpoint, automatic inference, branching or chain is allowed.
   Never call a navigation edge a printed relationship.
7. Map each canonical member SHA-256 to its frozen source receipt. Use
   [editions.stage and activate](../tools/etl/editions.py) with the approved
   raw collection, SHA-256 and `local_pages=True`. Staging re-derives the
   full member, including all coordinates, from its original. Attachment
   and rollback reuse sealed immutable receipts and recheck the original
   and permission policy. Use the same trusted opt-in on both. Rebuild
   under fresh approvals after changes to the parser or review policy.
8. Use [Reader.search](../tools/etl/edition_reader.py) with pinned targets
   and `follow=False`. The indexed `ask` path withholds navigation-only
   evidence. Explicit `discover(pin)` rechecks both endpoints and returns
   only discovery roles. Original full and range reads use `open` with
   the returned subject- and generation-bound locator. A fresh attachment
   is required after rotation. See the [live synthetic example](../tools/etl/local_spans_smoke.py).

### Resource gates

One original remains limited to 64 MiB and 1,024 physical pages. One
collection covers at most 16 originals and 2,048 physical pages. Each
review list is limited to 8,192 entries per original and 2,048 per page.
A projected asset holds one passage of at most 2,048 characters and 512
prefixed E5 tokens. The limits above allow two former part budgets per
member and four dense members at their individual maxima. Both manifests
are capped independently at 32 MiB. At most 11 verified blocks of at
most 3 MiB plus a descriptor are needed per manifest. The descriptor
binds ordered block digests and size. Its immutable version is the
whole-manifest digest. Small manifests retain their ordinary identity.
No changes to original streaming or inline payload budgets are required.
The 384-dimensional vectors, full ticket validation, graph memory and
reader latency at the maximum combined limits remain unmeasured.

## Synthetic checks

Base `9ede282403ea08aca35f3473cfe18d6d89f2e0ae` is unchanged. The first
projection exposed a document name retaining its file extension in three
checks. Removing the suffix restored the expected identity. The first
4,097-part fixture fit under 3 MiB. Lengthening its synthetic lines
forced the block path while preserving the count. At `dc28d8d` the
initial live probe passed. Three added controls reproduced incorrect
uniqueness after a hold, a partial definition promoted as complete, and
different discovery dispositions for restricted present and missing keys.
All three passed at `5f3dd41`. Additional controls then exposed unrecorded
PDFium-only captions and missing model initialization in direct projection.
An intermediate proof check at `50aa71d` omitted the physical page count
and stopped both dense and live staging in both modes. The successor
retains the count and all prior controls.

Test the runtime at `11c60e38598e06e6b2dc0243066bd4e3c4979718`,
tree `3f9f6fabda4eed1d70d1c53cc3342e8b0f5fb0d7`. Use the
[offline environment](card14b-acceptance.md#reproduction) with Python
3.12.14, pypdf 6.21.4 and cryptography 50.0.0. Keep E5 initialized
before the mixed parser suite. Repeat with `-O` after `-B`.

~~~sh
export OMP_THREAD_LIMIT=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false AWS_EC2_METADATA_DISABLED=true
export NEAT_RANK_TEST=1
python -B -c 'from tools.etl import embeddings; embeddings.initialize(); import unittest; unittest.main(module=None)' -v tools.etl.test_local_pages tools.etl.test_local_r6 tools.etl.test_legacy_spans tools.etl.test_local_manifest tools.etl.test_editions tools.etl.test_edition_lifecycle tools.etl.test_collection_search tools.etl.test_volumes tools.etl.hybrid.test_volumes tools.etl.test_source_blocks tools.etl.test_local_spans.Spans
python -B -c 'from tools.etl import embeddings; embeddings.initialize(); import resource, atexit, unittest; atexit.register(lambda: print("peak_kib", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)); unittest.main(module=None)' -v tools.etl.test_local_spans.Capacity
python -B -m tools.etl.local_spans_smoke
python -B -S -m unittest discover -s tools/indexed -t .
python -B -S -m unittest tools.etl.hybrid.test_r70 tools.etl.hybrid.test_import
python -B -S tools/engineering.py --check
~~~

Both Linux modes passed 89 focused checks, one dense check, 76 indexed
checks and nine earlier bridge checks. The synthetic 86-page PDF supplied
4,097 distinct printed passages. Both canonical manifests exceeded 3 MiB.
The dense test includes generation, projection, verified staging, replay,
sealed readback, tokenizer preflight and overflow rejection. Concurrent
local tests took 79.575 s with 496,552 KiB peak process RSS normally and
84.359 s with 502,908 KiB optimized. This exercise stopped before graph
preparation at that density. The unmodified object ceiling held.

Each live local Neo4j/E5 run used two documents and editions, four
physical pages including two with only held material, and four stable
native line IDs across two ordered multiline passages. One reviewed
caption allowed explicit page navigation. Two pinned asks, one ordered
pair and two discovery steps checked eight exact full originals and
eight suffix ranges. Attachment, rotation and rollback preserved grants.
Four abstentions, four withheld lookups and four denied original opens
passed. The graph reported absent optional edge types and staging query
planner notices.

The earlier R6 reader has a separate native result. This projection
still requires independent review and native verification. The strict
envelope at this revision does not accept linearized forward cross-reference
chains. Nonpainting pages stay held, with no OCR promotion. No real source,
held evaluation, maximum-density graph, legacy parity, selection expansion,
deployment or cloud approval is claimed.
