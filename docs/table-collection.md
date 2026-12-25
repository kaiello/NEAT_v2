# Reviewed table lookups across local editions

R07, R08, R17, R42, R43, R51, R52 and R71. This opt-in exercise extends
the [reviewed member adapter](table-xy.md) to the active local collection.
Independent MatrixAcceptance remains pending.

## Contract

* Stage approved reviews by member digest under the exact new ticket
  before publication. A failed review must leave the prior head alone.
  Readers and attachment cannot prepare or repair missing graph evidence.
* Dispatch one raw English row and column request or explicit X/Y request
  before generic routing. Keep an optional full document, edition and
  version pin separate from the printed paths. Partial pins, unsupported
  arithmetic, missing evidence and malformed cell requests must never
  fall back to a caption or a scalar estimate. Ordinary navigation stays
  available under the original qualified reader.
* Check both grants and the live session before consulting any matching
  inventory. As with structured collection lookup, an unpinned exact
  lookup requires access to the entire collection. Use a full pin for a
  narrower grant. Resolve competing printed table identities first.
  Repeated editions, identical values, incomplete reviews, qualifications
  and empty coordinates cannot choose a surviving member. Clarify multiple
  eligible owners without links. Never combine axes from different owners.
* Within a unique owner use the reviewed axis resolver on the original
  question. Keep competing paths even when only one has a cell. Require
  explicit disambiguation for duplicate printed coordinates. Resolve only
  declared combinations. Preserve scope, continuation, units, conditions,
  notes and source anchors. Blank, dash, missing, unresolved and blocked
  positions provide no scalar support.
* Deliver exactly one verified cell and an opaque, caller-bound collection
  locator. Recheck session, member ticket, both grants, review, slot, graph,
  source version and digest on reopening. Stream the immutable original
  through the authorized physical page anchor. Recheck authorization during
  streaming. Withhold stale, swapped, withdrawn or wrong-principal links.

## Synthetic acceptance

Use real local Neo4j, pinned E5 and three versioned originals. Check two
editions of a ledger plus a separate guide. Test unpinned collisions and
an unambiguous third table, exact pins, competing paths, sparse and merged
coordinates, both syntaxes, printed conditions, negatives, full and range
bytes, attachment, withdrawal and changed grants. Repeat with optimized
Python. Retain earlier failed measurements and the independent release gates.

## Trusted binding

Use the [member review contract](table-xy.md#operator-binding). Each key in
`reviews` is the SHA-256 of an approved canonical member. Its value is a
`Review` with an independently approved digest, a byte reader and an
approval callback for that exact member ticket. Review pins belong in the
operator's configuration. Never take them from the request or approve a
proposal by hashing it on demand.

```python
from tools.etl import edition_reader, editions
from tools.grounded import collection as grounded
from tools.tablexy import collection

live = editions.activate(store, graph, raw, digest, seal, grants, expected=generation,
                         operator=operator, table_reviews=reviews)
api = collection.enable(grounded.enable(edition_reader.Reader(live, session)), reviews=reviews)
pin = dict(document="ledger", edition="r1", version="v1")
hit = api.ask("Find the value in table T8 for row West/Lime and column Dry (kg)/Low?", source=pin)
exact = api.search(dict(question="XY T8 | X Dry (kg)/Low | Y West/Lime", source=pin))
if exact["status"] == "sources":
    locator = exact["evidence"][0]["locator"]
    full = api.open(locator)
    part = api.open(locator, "bytes=11-49")
```

The X/Y port uses a separate source field. It never strips a possible
literal label to infer a document pin from free text. Omit the field to
check all members. A printed table ID with multiple owners requires a
pin even if one owner has no reviewed cell or differs in its axes. With
a unique table, the member resolver compares every eligible printed path
before joining declared slots. Only table and axis identities establish
the lookup. Index scores cannot certify values.

The [activation hook](../tools/etl/editions.py) builds the reviewed slots
under the unpublished member ticket. Supply current ticket approvals again
on rotation or rollback. Attachment only reads. A missing review cannot
remove a competing table. Missing or withdrawn authority withholds the
selected owner's cell lookup. A reviewed cell locator commits to the
principal, collection-bound member ticket, review digest, logical slot and
caption or continuation ID. The reader verifies the graph and original
again, then reuses authorized collection streaming with a review guard.
The legacy standalone URL is discarded. Existing structured page search
and ordinary grounded navigation remain separate.

## Development findings

The first attempt to reuse the mixed single-member fixture failed full
collection inventory placement. Its distant captions and mixed third
page could not establish every required anchor. The new [synthetic
fixture](../tools/tablexy/collection_fixture.py) uses three fresh native
printings with adjacent captions, a single vector path per ruled grid and
independent Poppler word, rule, blank, note and page readback. All 16 pages,
including F12 and its continuation in each book, enter volume staging.
The prior scanned fixture remains a separate single-member check.

At freeze `c0500d4` the grounded reader abstained on the exact and English
unique T9 cells and the two unpinned T8 collision controls. Original page
requests still worked. The first implementation `3317a61` returned an extra
absent-cell disposition for an unknown source version. Both live runs
stopped at that check. Its dispatch guard also swallowed an ordinary
definition request containing the word “entry”. The regression in
`fb250ad` failed there. The correction in `336e416` preserves ordinary
entries, returns plain abstention for unknown pins and rechecks approval
after reading the review before writing slots.

## Reproduction

Use the [local collection environment](card16-grounded-collection.md#reproduction)
with the pinned Neo4j archive and offline E5 files. On Linux the checks used
CPython 3.12.14, Neo4j Community 5.26.12, driver 6.0.3, ONNX Runtime 1.23.2,
tokenizers 0.21.4, Docling Parse 4.7.1, pypdfium2 4.30.0, ReportLab 4.4.9,
Poppler 26.05.0 and Tesseract 5.5.0. Run each command in a separate
process, then repeat with `-OB` in place of `-B`.

```sh
python -B -S tools/engineering.py --check
python -B -c 'from tools.etl import embeddings; embeddings.initialize(); import unittest; unittest.main(module=None)' tools.tablexy.test_collection tools.tablexy.test_contract tools.tablexy.test_question tools.indexed.test_integration tools.indexed.test_normalized tools.etl.test_grounded_search tools.etl.test_collection_search tools.etl.test_edition_lifecycle tools.etl.test_editions tools.etl.test_source_blocks
python -B -m tools.tablexy.collection_check
python -B -m tools.tablexy.check
python -B -m tools.tablexy.literals
```

## Synthetic Linux results

At `f5519906b1b79b37d31fa6cf68eea8348135ec7c` the [live check](../tools/tablexy/collection_check.py)
agreed under normal and optimized Python. Each run used disposable
Neo4j and pinned local E5 with three synthetic originals. Indexes were
built for the collection. Reviewed identities alone resolved the cells.

* Across seven table fragments, 107 declared coordinates comprised
  99 exact values or ranges, four blanks and four dashes. The five
  adjacent holes were absent. All 99 returned one matching witness,
  representing 93 distinct physical value cells because of merged spans.
  All 99 original PDFs and byte ranges 11 through 49 matched. No blank,
  dash or absent coordinate emitted a witness.
* The 41 focused requests overlapped this grid. They gave 15 correct
  full and range pairs, nine clarifications without links, nine absent,
  one blank, one dash and six other abstentions. Checks included duplicate
  paths, literal punctuation, qualifiers, ordinals, span scope, units,
  continuation, applicability and footnotes. There were no wrong or
  extra supports. A stricter replacement review separately blocked one
  lookup and left another unresolved.
* Both original page links and one cell after read-only attachment
  reopened exactly. All 99 distinct cell links denied full and range
  reads on review withdrawal and again after generation and grant
  rotation. Withdrawal before the first streamed block emitted no
  bytes. An attempted activation with withdrawn approvals left the
  previous head intact.
* The standalone member checks retained 86 full and range pairs,
  two page pairs and 43 revoked links. Literal controls retained
  11 pairs, six clarifications and eight revoked links in each mode.
  The focused unit suite passed 69 tests in each mode.

The concurrent live collection runs took 106.667 and 111.189 seconds
respectively including setup, indexing and shutdown. These times do
not measure request latency. The checks used the local reader API.
No hosted handler, CLI for this opt-in port, native parity, external
CI, independent real-cell review or deployment was exercised. The
separate pointer and projection changes require their own combined
rehearsal. [MatrixAcceptance](table-xy.md#acceptance-still-pending)
and the collection pilot gates remain open.

## Combined collection contract

R07, R08, R17, R42 and R52. The [combined synthetic check](../tools/tablexy/combined_check.py)
uses two table books and two pointer originals in one approved collection.
A matrix review establishes placement. It cannot turn a printed
reference into terminal evidence. Check the selected table's caption
and continuations and the selected slot's printed evidence in both
lookup and reopen. Preserve every competing table and axis until the
ordinary identity checks have run. Keep qualified page navigation
available without presenting a reference as a cell answer.

The test uses only the approved source and review digests for these
fixtures. Replacing the collection removes authorized explicit hops.
Rollback must restore them under current grants and fresh table tickets,
without reviving any old locator. Reattach read-only before rechecking.
The separate spans schema remains text and definition only. Its
navigation fragments must never become matrix cells.

## Combined regression

The exact two-parent merge `5508e9bd3d217e2fb56376bfbeb8352990236f60`
retained both reviewed implementations. Only the acceptance log needed
a manual conflict resolution. The [edition loader](../tools/etl/editions.py)
retained the sealed manifest, complete page inventory and review staging
under unpublished tickets, including fresh checks on rollback.

The merge alone missed a contract boundary. Two original-backed and
separately reviewed positions yielded support in both Python modes.
One cell printed “(See J4)” and the other belonged to a table whose
continuation instructed the reader to see J4. Both links delivered
the exact originals in full and by range. The ordinary terminal guard
did not participate in these X/Y decisions. The frozen reproducer
`8da53071bbe5536eaae8666db0b4b696a180dc5d` rejects those outcomes.

## Combined results

At `c511e063624022f12f1bf7727c9bf6ce2caeaa09`, the only runtime
change since the merge is the [table collection guard](../tools/tablexy/collection.py).
After resolving owners and axes, the reader now checks the entire
caption sequence and the selected cell, headers, note and span rule
for printed references using the [shared classifier](../tools/grounded/printed.py).
It repeats the check before reopening the exact slot. A legitimate
standalone word “See” can conservatively block support. “Seed” still
passes. The policy does not infer paraphrases or follow a second hop.

Normal and optimized Linux runs agreed. The mixed four-original check
withheld both unresolved instructions, retained the unpinned collision
and allowed an adjacent verified cell. It verified seven cell, six
ordered reference and two structured page full/range pairs across
the exercise, plus 13 denied pairs returning no bytes. Review withdrawal
did not affect an unrelated table or granted reference. Replacing
the manifest removed the printed hop. Rollback restored it under
current grants, preserved the cell evidence and rejected retired links
after read-only attachment. The checks count readbacks, including
repeated lookups across generations.

The earlier three-book grid output remained byte-identical in
both modes. All 99 supported coordinates returned the expected
full and range bytes. All 99 links were denied after review withdrawal
and again after grant rotation. A separate comparison used the same
synthetic caller, live graph, approvals and tickets across the pre-fix
and corrected readers. Both pre-fix links reopened on the old reader.
Both returned 404 with no bytes on the corrected reader, in full and
by range.

The merged pointer and wrapped-reference tests matched the earlier
13 and 16 requests respectively on each local binding. The projected
fragment remained navigation only, its unsupported question abstained
and the intact definition reopened. The grounded collection retained
25 outcomes and nine readback pairs. These four exercises ran on the
unmodified merge. They do not import the optional X/Y reader.
The [mixed exercise](../tools/tablexy/combined_check.py) uses that reader
on top of the grounded binding. The focused suite passed 86 tests per mode.

Use the [reproduction environment](table-collection.md#reproduction) and repeat in both
modes. Each live command runs a separate disposable local graph with
the pinned E5 model.

~~~sh
for mode in -B -OB; do
  python "$mode" -S tools/engineering.py --check
  python "$mode" -c 'from tools.etl import embeddings;embeddings.initialize();import unittest;unittest.main(module=None)' tools.tablexy.test_collection tools.tablexy.test_contract tools.tablexy.test_question tools.grounded.test_terminal tools.etl.test_grounded_search tools.etl.test_collection_search tools.etl.test_edition_lifecycle tools.etl.test_editions tools.etl.test_source_blocks tools.etl.test_local_manifest tools.etl.test_local_spans.Spans
  python "$mode" -m tools.grounded.wrapped_check
  python "$mode" -m tools.grounded.pointer_check
  python "$mode" -m tools.grounded.span_check
  python "$mode" -m tools.grounded.collection_check
  python "$mode" -m tools.tablexy.combined_check
  python "$mode" -m tools.tablexy.collection_check
done
~~~

The independent combined review, native parity, real-cell review and
MatrixAcceptance remain pending. No corpus acceptance, NLQ, deployment,
external CI or new PDF compatibility claim follows from these controls.
