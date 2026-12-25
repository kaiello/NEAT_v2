# Reviewed matrix lookup v1

R03, R07–08, R11, R35, R42, R52 and R71. This is a trusted, optional
per-member adapter for an existing qualified table. The default reader,
its simple reviewed rows and its refusal of unreviewed details stay intact.

## Contract

Keep an original caption or continuation as the page anchor. A separate
canonical review manifest binds scope, edition, build, per-document source
key, immutable version, SHA-256, page, printed label, caption line,
occurrence and region of text. Each physical cell has a literal, a local
source line, a top-left point box, zero-based half-open row and column
spans and a review disposition. Bind each logical axis to an ordered path
of verified header cells, retaining duplicate labels and local ordinals.
Index explicitly declared combinations only. One physical cell may serve
several positions only under reviewed printed scope. Preserve the literal
unit, range, marker, condition and footnote with their original evidence.

A separately trusted verifier must approve the complete manifest digest
under the active ticket after checking the original, all relevant headers,
blocked competitors and each binding. No OCR result, native extraction,
model confidence, historical entry or event field can grant approval.
Keep qualified anchors and paths unchanged. Reauthorize read and source,
ticket, grant, review and exact original at lookup and reopen. A caption
alone never provides scalar support. Unresolved, blocked, blank and dash
are dispositions without answer facts. Allow explicit page navigation
when the original anchor remains authorized. Ambiguous paths need
clarification without a guess or link. Do not calculate or interpret.

## Independent synthetic acceptance

Use the six-page generator and separate declared matrix in
`tools/tablexy/fixture.py`. A separate renderer checks printed edges,
literals, spans, page labels, notes and the missing corner on the original.
Exercise the real local REST handlers in normal and optimized Python.
For each of 47 scoped positions, ask both exact and English row/column
questions. Expect 41 literal results, two references to one printed range,
two blanks and two dashes per syntax. Check each returned body identity,
row and column header paths, units, qualifiers and original full/range
bytes. Require duplicate paths to clarify and withhold absent neighbors,
unreviewed positions, missing or stale proof, contradictions, unsupported
operations and wrong pins. Deny revoked links, including byte ranges.
Record failures and keep collection-wide acceptance separate.

## Operator binding

Use the existing qualified/v2 `Reader` after its normalized manifest,
original verifier and native graph have been attached. The trusted
operator supplies `Review(digest, read, approved)`. The read callback
returns canonical JSON bytes. The approval callback accepts the release
ticket and reviewed SHA-256 and must consult independent current approval.
Never implement approval by computing a digest from a candidate on demand.
The local tests use two frozen, deliberately different review digests.

```python
from tools.tablexy import reader

# Trusted preparation on a disposable writer, after independent review.
reader.stage(rt, review, operator=operator)
# Per-authorized-member runtime, with no writer on the request path.
matrix_rt = reader.enable(rt, review=review)
```

The opt-in member port implements `current`, `lookup` and `reopen` and
retains the same qualified adapter. Only route explicit table lookups
and the narrow whole-table navigation commands to this port. Use the
unmodified runtime for ordinary questions. Unsupported syntax abstains
here. The collection owner must preflight the whole request, pin each
eligible member and resolve competing members and versions before
returning anything. A miss or partial failure cannot remove a competitor.
No cross-member ranking, combined Card 16A/16B behavior or UI is claimed.

The existing Search body still accepts only question, edition and
generation. The following fictional forms refer to the same cell.

```text
XY T8 | X Wet (kg)/Low | Y West/Lime | page 4 | ordinal 3 | unit kg | for blue bins
What is the value in table T8 for row West/Lime and column Wet (kg)/Low on page 4 at ordinal 3 in kg for blue bins?
```

X is the column path and Y the row path. Use slash-separated printed
labels in hierarchical order. Escape literal slashes with a backslash.
Paths, units and conditions are literal. A table key can vary in case.
Viewer page and local grid ordinal are one-based. The ordinal includes
header rows and stays separate from printed labels. Qualifiers are
optional in the displayed order, except that a conditioned fact needs
its exact approved condition. Missing qualifiers never choose between
duplicates. The sample supports a single marked footnote and printed
scope per binding. Other note forms require review outside this profile.
Use `Show table T8` to navigate the existing authorized pages.

The artifact is a complete approved snapshot for each included table.
It references the current qualified caption segments by ID and binds
their prior segment. Cells use fragment-local grid line numbers. The
caption line is the qualified original text line. The sample uses upright,
top-left point coordinates. Each row or column node stores its ordered
header cell IDs. Each explicit slot links the original caption evidence,
row, column and physical cell under ticket and digest. Replays compare
all nodes, proofs, membership and edge counts. Unverified neighbors must
be represented when reviewing a duplicate label. An omitted combination
has no edge and cannot be inferred. The source-specific cell link
resolves to the original caption locator only after rechecking the graph,
review, qualified release, exact PDF and both grants. Existing whole-page
citations keep their original authority.

## Synthetic results

Revision `738291c5d39af335008cbc0af548eceab0c1355a`, tree
`589f92c5042793bcfae5b3967e5ab31609bccf94`, based on PR15
`d3371573ad019956a813f0d50ecf47a0a9a6e5e0`. The measured source
and tests are unchanged from the runs. Local Linux CPython 3.12.14,
repository development and rank pins, Neo4j Community 5.26.12 with
driver 6.0.3, approved local E5, ONNX Runtime 1.23.2, tokenizers 0.21.4,
Poppler 26.05.0 and Tesseract 5.5.0. Set `NEAT_NEO4J_ARCHIVE` and
`NEAT_MODEL_DIR` to the approved local archive and weights. Use a new
process with the same local fonts. The fixed synthetic digest must fail
closed on different renderer identities.

```sh
export OMP_NUM_THREADS=1 OMP_THREAD_LIMIT=1 OPENBLAS_NUM_THREADS=1 HF_HUB_OFFLINE=1
python -B -m unittest tools.tablexy.test_contract tools.tablexy.test_question tools.indexed.test_integration tools.indexed.test_normalized
python -OB -m unittest tools.tablexy.test_contract tools.tablexy.test_question tools.indexed.test_integration tools.indexed.test_normalized
python -B -m tools.tablexy.check
python -OB -m tools.tablexy.check
python -I -B -S tools/verify.py --offline
```

Both modes passed 15 focused tests, including 17 structural rejection
variants. Early parser development rejected 49 examples because a
guard matched the required delimiter. Restricting the guard to captured
labels fixed those failures without dropping cases. Real disposable
Neo4j loaded the original qualified assets and lexical and E5 indexes.
Staging the reviewed slots twice produced no duplicates. The explicit matrix lookup
uses the declared key and reviewed graph directly. E5 scores never
establish the intersection.

| Per Python mode | Observed |
| --- | --- |
| Physical observations checked on originals | 87, including 42 headers and stubs |
| Scoped intersections per syntax | 31 native across two pages and 16 scanned |
| Search responses over both syntaxes | 86 verified, 4 blank, 4 dash and 2 absent corners |
| Verified support | 43 slot IDs over 41 distinct nonempty, nondash body cells |
| Source checks | 86 full/range pairs plus 2 page navigation pairs |
| Negative questions and ambiguous duplicates | 20 abstentions and 4 clarifications without answers |
| Revocation | 43 distinct cell links denied for both full and range after rotation |
| Main exercise time, excluding setup and denial suite | 15.218 s normal, 12.430 s optimized |

Wrong versions, changed bytes, absent approval, wrong locator pins,
missing header, note, condition or predecessor, blocked duplicates,
unresolved headers, unapproved proposals and stale review links were
also checked. Both runs used the same regenerated synthetic PDF digest
`cf6109b78d03ddda47cfa5e38885fb6491febad7a48798241f42ecc39e85f8fd`
and review digest
`16666127d9e6acb0a8fb88c0311fcae6ba0ed7559aab2c1e8fe4c4ffecc5ed20`.

## Acceptance still pending

The fixture has ruled grids and independently specified paths. Poppler
checks exact original words on native sheets and Tesseract checks original
scan tiles, including blanks and absent edges. The earlier targeted
OCRmyPDF experiment measured candidate text only. This handler test
uses no OCRmyPDF derivative. Full Docling layout and TableFormer remain
unmeasured. Route verified simple rows through their current path,
complex matrices through explicit review, and high-risk or repaired
material to manual review. Uncertain placement may retain authorized
original-page navigation.

Before Card 17, require independent full matrix acceptance on the
integrated collection, including competing authorized editions,
unresolved placements, original proof, stale grants and performance
on representative shapes. The full graph comparison is deliberately
bounded and expensive. Production throughput, deployment, actual
content and blind language coverage remain unverified. No earlier
failure or approval state is superseded by this synthetic result.

## Coordinate resolution correction

Independent review rejected the first synthetic candidate. It chose the
only populated slot for duplicate row paths and stripped a printed
column suffix as a unit qualifier. Both wrong supports reopened the
original page. Correct original bytes cannot resolve an ambiguous key.

Resolve the complete reviewed axes before eligibility or slot lookup.
A missing edge, blocked binding, blank, dash, shared merged cell or
identical value cannot disambiguate competing coordinates. Preserve even
an axis with no bindings. Narrow by viewer page, local row ordinal and
optional column ordinal first. A repeated header on a continuation with
no matching row is outside the selected fragment. Use a single declared
edge only after the exact row and column are unique. Retain original
denials, sparse topology and independent approval. Do not add filler
edges for testing or lookup.

In English, a longer printed header may include words that also introduce
a qualifier. Check those readings on reviewed axes, including any
remaining qualifiers. A competing literal reading requires clarification
or the explicit X/Y syntax. Never reinterpret a failed request as a
different answer. The optional one-based column ordinal follows the row
ordinal and precedes units. Use `| column 5` or `at column ordinal 5`.
