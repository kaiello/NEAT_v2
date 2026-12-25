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

### Reproduced selection failures

The original `fda4708497bebdad636fe1fcf2fd786b40cc0d18` remains a failed
independent review despite its 47-position result. On the additional
synthetic original, the unchanged runtime returned 55 for an unqualified
duplicate row and 12 for English wording that matched both a literal
column and a shorter column with a unit qualifier. It also returned a
marked value for duplicate sparse columns and a range for an ambiguous
header over a shared cell. These returned original links passed full
and range reopening in both Python modes. The newly frozen fixture is
in `f3e2f5e1a51027988dff2a1637204ff1fb0eef2e`. The previous application
reader and parser are unchanged at that revision.

### Corrected selection evidence

The correction retains the reviewed axes while compiling the existing
signed-off data. Slot and evidence IDs, qualified segment identities,
grant checks and graph staging are unchanged. A longer English prefix
can veto a result. It cannot create support. An exact delimited query
keeps all characters of the supplied label. Use these additional local
commands with the same dependencies and environment described above.

```sh
python -B -m tools.tablexy.competition
python -OB -m tools.tablexy.competition
```

The second fixed PDF has SHA-256
`79667bc3f1f7fa821b3a65a8c23b7618df339a0ebe8f7c422652095c1397d1b3`.
The independent original reread and explicitly pinned test review use
the same gates as the first fixture. Its review digest is
`4947d3ec393394c2b8827d1d98e2c17ee02af05f09ff1bbffd57566099f5d4dc`.
Each application run uses a new local graph. Both modes at runtime
`851bd87afd26ca100dc81f92c2138253f39c9f46` passed 41 additional
questions. There were 13 source-free clarifications, nine absent or
contradictory requests, two blanks, two dashes and 15 exact answer
and full/range pairs. Ten distinct links were denied after review
withdrawal. The structural tests added at
`685eb2996361a0e918e6a8967f52298d1b176fed` also preserve completely
empty axes and blocked longer headers. All 17 focused tests passed
in each mode. Explicit ordinal filtering and source evidence remain
member-local. Independent MatrixAcceptance and collection competition
remain pending.

The original `tools.tablexy.check` also passed in both modes on the
corrected runtime. Each run kept 47 declared positions per syntax,
86 exact support and full/range pairs, two original page navigation
pairs, four blanks, four dashes, two absent corners, 20 negatives,
four duplicate clarifications and denial of all 43 distinct cell links
after grant rotation. The main exercise took 14.016 seconds normally
and 12.270 seconds optimized on the local Linux worker. No inference
from missing neighbors or expansion of the old query defaults is needed.

## Literal path preservation

R42 and R52. Independent review of `c63559d` reproduced both prior
fixes but rejected two answers on a third sparse original. Under
`Dry (kg)`, adjacent `Ready` and `Ready?` columns hold 12 and 18 for
Delta/Elm, 14 and 20 for Delta/Fir. Both English requests ending
in `Ready?` selected the shorter label and reopened its original.

Treat the full captured row and column paths as a pair before allowing
any conversational punctuation or qualifier to be discarded. Include
the complete literal spelling and each valid qualifier boundary.
A competing reviewed coordinate must veto support even when both
coordinates share a merged value or only one has a declared slot.
Request clarification without a source. These readings can never
supply a value. Keep row spelling, punctuation inside labels, and
explicit X/Y paths exact. Do not add new punctuation or qualifier
syntax. Require exact X/Y if English cannot identify the intersection.

Freeze the failures, a merged span, duplicate rows, punctuation in
either axis and a literal unit suffix. Check the approved originals,
qualified member handlers, current grants, and full and range reopens.
Keep MatrixAcceptance pending for independent collection review.

### Literal path checks

Freeze `6dbe0be859f762423b24eeea80c50c9885634e69` adds the third
synthetic original and controls on the unchanged rejected parser. Seven
subcases failed and the real handler failed the first ambiguity check.
The PDF SHA-256 is
`d3a8d2e6d92975340d64bfe796abfbffc2cbdbb623b55447fc7a40bacda0d10e`.
Its independently pinned synthetic review is
`caab3eb2deddff2992273e87ccccd714ca5485af096e2f96be005fa4957469a9`.

Measured `7a7fed99cec870b91b8e4f417cd0fa8e77800104`, tree
`12dede1df0f29a1eba71504791ca9597d1091f7b` on Linux CPython 3.12.14,
Neo4j Community 5.26.12, driver 6.0.3, local pinned E5, ONNX Runtime
1.23.2, tokenizers 0.21.4, PDFium binding 4.30.0, ReportLab 4.4.9,
Poppler 25.03.0 and Tesseract 5.5.0. Use the local archive and model
settings above and run each module in a fresh process.

```sh
for mode in -B -OB; do
  python "$mode" -m unittest tools.tablexy.test_contract tools.tablexy.test_question tools.indexed.test_integration tools.indexed.test_normalized
  python "$mode" -S tools/engineering.py --check
  python "$mode" -m tools.tablexy.literals
  python "$mode" -m tools.tablexy.check
  python "$mode" -m tools.tablexy.competition
done
```

The focused suite passed 19 tests in each mode. The new handler run
had six source-free clarifications and 11 exact supports with full and
range readback. Withdrawing review denied all eight distinct links.
The checks include ambiguous columns over one merged range, an exact
question mark before a page qualifier and two exact X/Y spellings.

The first original retained 47 declared positions per syntax, 86 cell
and two page full/range pairs, four blanks, four dashes, two absent
corners, 20 abstentions, four duplicate clarifications and 43 distinct
links denied after grant rotation. The second retained 41/41 with 13
clarifications, nine absent requests, two blanks, two dashes, 15
full/range pairs and ten distinct links denied after review withdrawal.
These results cover synthetic member lookups only. Independent review,
collection integration and MatrixAcceptance remain open.
