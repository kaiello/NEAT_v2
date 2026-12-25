# Card 16 · Source-backed navigation across local editions

R07–08, R13, R15, R17, R46–48, R71. This opt-in synthetic experiment
connects [collection search](card16-search.md) and the [printed evidence
policy](card16b.md). The incumbent collection and indexed readers, approved
release boundaries and outstanding evaluation gates stay in place.

## Contract before measurement

* Only a trusted local caller may bind a collection reader. Authenticate
  the active scope and subject. Screen the complete input before member
  searches. Decline calculation, table details, interpretation, partial
  source pins and compound requests. One question may request one printed
  item, a fully witnessed description or one explicit printed reference.
* Bind each eligible member to its own current ticket, exact catalog and
  read and source grants before enabling its local reader. Preserve its
  native full-text and E5 nominations, local budget and path verification.
  An exact suffix `in DOCUMENT EDITION VERSION` restricts the origin.
  A hidden sibling cannot promote an unpinned revision.
* Check the entire eligible set for competing printed headings, captions
  and descriptive witnesses, including rivals whose local reader abstains
  or omits the owner. No owner key, score or member order breaks a tie.
  Never substitute a catalog match for a nominated verified route.
  Clarify two or three complete alternatives using exact qualified choices
  without citations. Otherwise abstain on incomplete or conflicting proof.
* Following a reference requires a verified printed origin, the approved
  directed link and the exact printed destination under its own grant.
  Never invent a link or infer a value from a page. Use existing Search
  and Source to recheck tickets, versions, ordered support and locators.
* Require exact positive evidence with no wrong or extra rows, complete
  full and range reads, ambiguity without evidence, negative refusals,
  stale and revoked access controls, scoped ranking and unchanged default
  controls. Exercise the synthetic workflow in both Python modes with
  disposable Neo4j and pinned local E5. Report any misses.

This is a bounded engineering check. It cannot establish independent NLQ
acceptance, corpus coverage, production access, cost, deployment approval
or the suitability of inferred relationships or table answers.

## Local use and limits

Pass an existing trusted [edition reader](../tools/etl/edition_reader.py)
to [the opt-in binding](../tools/grounded/collection.py). The following
example uses a synthetic release and a host-supplied session callback.

~~~python
from collections import Counter
from tools.etl.edition_reader import Reader
from tools.grounded.collection import enable

stages = Counter()
client = enable(Reader(live, session), counts=stages)
answer = client.ask("What does G2 refer to?")
if answer["status"] == "sources":
    for row in answer["evidence"]:
        response = client.open(row["locator"], "bytes=17-40")
        if response.status == 206:
            sample = b"".join(response.body)
~~~

The counter measures member activity and final collection outcomes.
Count bytes separately. No caller request field enables the experiment. The existing
structured `search` and authenticated `open` remain available. The original
collection binding keeps its ordered multi-clause grammar.

The [scope check](../tools/grounded/scope.py) uses the complete typed
assets of each authorized source. The member build, document, key and
kind determine an asset ID. Only pure description checks use these IDs
as owner tokens across books. Each member retains its original routing
keys and its own native ranking. A global veto can prevent ranking.
A surviving proof still needs its exact owner and evidence on the local
verified path. Match all local proposals to the required proofs before
returning options or reopening the selected originals. No member score
can promote a missing proof. Search stays bound to the initial subject
through delivery. Source rechecks the grant for every locator read.

This narrower English route accepts one request of at most 240 printable
characters. It supports printed ID and heading lookup, complete purpose
or caption wording, bounded event time and location, and an explicit
one-hop printed reference. The shorthand “What is L1?” requires a
definition and no competing kind. Use “What does G2 refer to?” to request
both pages of the approved link. An exact origin pin never changes the
printed target. Simple numeric-bearing IDs are the tested reference form.
Word-only links, partial source qualifiers, compounds, inferred joins,
ambiguous descriptions and other unsupported wording may abstain.
Whole-table navigation yields caption evidence only. No cells, inferred
values, crops or interpretation are added.

## Development findings

The first focused implementation rejected the collection's short
definition question before ranking. Four of seven controls failed. The
narrow definition form restored them without accepting an untyped visual
request. A live normal-mode run on `23c9fbc` then passed 25 requests,
but two additional controls on `28d582a` exposed an end-of-Search session
change and standalone delivery of a printed pointer. Both failed before
`e409415`. A stricter timing control on `4a78f86` also showed general
refusals could visit member metadata before rejection. General screening
now precedes that loop and catalog-specific screening precedes ranking.
The printed-destination disagreement check passed on first run. All
earlier controls and [single-member misses](card16b.md) remain visible.

## Reproduction

Linux x86-64. The two parents merged without conflicts at
`6d676d370058b1d5efdbb4884026da58bc7a31c7`. Synthetic expectations were
in place at `058d6780b46a71999e2fa73c1fd4683ac08bde9e`. Corrected runtime
`21d2f43fe415cf160f400bc1bb32321c3b6d1844`, tree
`0f9deea4b02c68ad961196528060c342c83c8ec5`. Use Python 3.12.14, Neo4j
Community 5.26.12, OpenJDK 21.0.13, Python driver 6.0.3, Docling Parse
4.7.1, Docling Core 2.51.1, ReportLab 4.4.9, pypdfium2 4.30.0,
PDFium 126.0.6462.0, NumPy 2.2.6, ONNX Runtime
1.23.2 and tokenizers 0.21.4. Set `NEAT_NEO4J_ARCHIVE` to the checked
Unix archive and `NEAT_MODEL_DIR` to the pinned local E5-small-v2 files
at revision `ffb93f3bd4047442299a41ebb6fa998a38507c52`. Each live
command creates its own disposable loopback graph.

~~~sh
export OMP_THREAD_LIMIT=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export AWS_EC2_METADATA_DISABLED=true
export NEAT_RANK_TEST=1
for mode in "" -O; do
  python -B $mode -S -m unittest discover -s tools/grounded -t .
  python -B $mode -S -m unittest discover -s tools/indexed -t .
  python -B $mode -c 'from tools.etl import embeddings; embeddings.initialize(); import unittest; unittest.main(module=None)' tools.etl.test_grounded_search tools.etl.test_collection_search tools.etl.test_edition_lifecycle tools.etl.test_editions tools.etl.test_source_blocks
  python -B $mode -S tools/engineering.py --check
done
python -B -m tools.grounded.collection_check
python -B -O -m tools.grounded.collection_check
python -B -m tools.grounded.printed_check --standalone
python -B -m tools.etl.collection_smoke
python -B -O -m tools.grounded.printed_check --standalone
python -B -O -m tools.etl.collection_smoke
python -B -I -S tools/verify.py --offline --expect "$(git rev-parse HEAD)"
~~~

## Synthetic Linux results

Both Python modes agreed on the [three-original exercise](../tools/grounded/collection_check.py).
The 14 anchors include a duplicate figure ID across editions, a shared
printed heading under different routing keys, conflicting purpose and
time passages, an explicit printed reference and a destination that also
exists in a different edition. Each positive checks ordered row equality,
including exact part ID, source version, digest, physical and printed
page, occurrence, role and locator prefix. The reader reopens the full
original and a range for every returned row.

| Per mode | Result |
| --- | ---: |
| Requests matching expected outcomes | 25/25 |
| Supported / exact clarifications | 7 / 2 |
| Abstained / withheld | 10 / 6 |
| Wrong or extra evidence rows | 0 |
| Full original and range pairs | 9/9 |
| Denied locator reads returning no bytes | 5/5 |
| Native full-text / vector calls | 25 / 25 |
| Controls explicitly requiring zero ranking calls | 9/9 |
| Same-build grant rotations | 1 |

The count of nine covers four intent controls and five eligibility
controls with explicit no-call assertions. It is not a count of every
early exit. The explicit follow returns two ordered source rows. The
pinned figure query searches only its specified edition. Revoked readers
and stale locators cannot recover evidence after rotation.

Both modes passed 41 grounded controls, 76 indexed controls and 49
focused collection, lifecycle and streaming controls. The latter include
11 new scoped-reader checks. Four new pure scope checks are among the
41. The engineering board remained at 37 cards and 69 results. The
offline verifier passed 54 controls in each mode plus 22 reader checks.

For comparison, the existing printed-identity exercise passed 20/20
with six readback pairs, no wrong supports and no extras per mode.
The incumbent collection exercise passed 18/18 with 11 pairs, four
denied locator reads, one reattachment, one grant rotation and one
rollback in each mode. These separate live regressions started at
`23c9fbc` and ran alongside the opt-in follow-ups. All files they use
are identical at the corrected runtime. Their requests are excluded
from the 25 integrated requests.

No broad benchmark, Windows parity run, separate projection or cell
adapter integration, private release, legacy or independent questions,
external inference, cloud operations or hosted CI were attempted here.
The existing [pilot gates](card16-search.md#pilot-gates) remain open.
Full catalog checks and member-local readback have no measured
large-collection latency or cost guarantee.

## Pointer and projection correction contract

R07, R08, R13, R15, R17 and R71. Independent review of `db962110`
blocked adoption. An unlinked period-delimited See entry yielded standalone
support without destination access. Following an approved link could also
claim an unresolved See entry as its terminal witness.

* Use the printed heading grammar for colon, period and spaced en or em
  dash openings. Reject a See instruction as standalone support or as the
  end of a traversal, including mixed case and alternate spacing. Keep
  ordinary terms such as "Seed" distinct.
* Only follow one approved, exact directed link on an explicit request
  with both grants. Require a unique, non-pointer printed destination.
  Withhold or abstain without citations for any incomplete route. Never
  follow an inferred second edge. Keep authorized structured navigation.
* Integrate the reviewed span projection without changing its tests,
  policy, evidence IDs or discovery-only overlay. Navigation-only bindings
  cannot become grounded support. Preserve explicit original-page access.
* Reproduce both review failures on the unchanged reader. Exercise fresh
  valid and denied lookups, exact ordered source identities and full and
  range readback with synthetic originals and live local indexes in both
  modes. Preserve earlier results and independent acceptance gates.

The same synthetic requests exposed both failures in the older local
collection binding. Apply the same terminal and grant rules there.
Preserve its explicit multi-item navigation grammar. A named, approved
pointer requested for navigation may retain its own page with the role
`navigation` only after the destination passes the same checks. A
definition request still abstains. No changes to the default indexed
reader, structured Search, Source, link approval grammar or payload limits.

A supplemental check covers captions whose printed abbreviation contains
a period. In this bounded profile, hold a caption or continuation with
a standalone See token. A caption may omit its title delimiter and the
period in an abbreviation cannot establish a terminal title. Preserve
ordinary caption words such as "Seed".

## Pointer and projection results

Base `db9621107281a8408c4e07805784b8e7e3009b1e`. The [two-book live
fixture](../tools/grounded/pointer_check.py) uses new synthetic originals
and independent per-row and byte expectations. Both Python modes on
the unchanged runtime at `2d8c7dd` returned P8 to a user without the
catalog source grant. Both also returned K2 and Z3 as support despite
the unresolved reference at Z3. The grounded and older local bindings
both failed. The earlier local binding also presented a linked pointer
alone to a reader lacking access to the destination.

The integration at `8952aee` applied the exact source and test delta
from `9ede2824` through `c87c2f74`. Both additions to the acceptance
log were retained. The [projected live check](../tools/grounded/span_check.py)
on `f58e87d` reproduced support for a final sentence split from a
33-line run. The grounded route now checks the projected binding before
nomination. The ordinary reader retains its binding check. Three
supplemental caption controls failed on `22bfb5d` and passed after the
caption guard. A standalone See token in a caption may conservatively
withhold a legitimate title.

Use the Linux setup and grounded, indexed and focused commands under
[Reproduction](#reproduction). Also use the [isolated writer and PDF
setup](card16-linear.md#focused-verification). Repeat with `-O` after `-B`.

~~~sh
python -B -m tools.grounded.pointer_check
python -B -m tools.grounded.span_check
python -B -m tools.grounded.collection_check
python -B -m tools.etl.collection_smoke
python -B -c 'from tools.etl import embeddings; embeddings.initialize(); import unittest; unittest.main(module=None)' tools.etl.test_local_manifest
~~~

The corrected runtime is `21a5ca209214c3a8ad33cc090fe8e669dcacf890`,
tree `836d71d751b8102719c5b1138b5091270e725fc7`. Each mode passed
41 grounded, 76 indexed, 52 collection and access, 47 projection and
5 manifest controls.

Each route passed 13/13 live pointer requests per mode. Six abstained
and four withheld without evidence. Two direct results and one approved
follow verified four ordered original and range pairs per route. Both
the denied full and range reads returned no bytes. The three-original
exercise retained all 25 expected outcomes, nine readback pairs,
five denied reads and one grant rotation.

At `81bd0e4`, before the final caption-only guard, both modes also
passed the projected sentence check with one abstention, one explicit
navigation result, one intact support and two readback pairs. The older
collection passed 18/18, including restart, grant rotation, rollback,
11 readback pairs and four denied opens. Both live projection
commands reproduced the prior split and linearized outputs byte for
byte in each mode. The caption guard changes no code in those fixtures.

Keep the [fresh projection and visual review requirements](card16-linear.md#focused-verification).
Structured Search and discovery remain navigation interfaces. Neither
creates a factual claim from a printed pointer. Independent review,
native parity, actual corpus and separate evaluation gates remain open.

## Wrapped reference contract

R07, R08, R13, R17 and R71. Independent review of `528c7241` reproduced
the original controls but found that parentheses could turn a printed
See instruction into standalone or terminal support. No unauthorized
original bytes were reported.

* Retain the exact printed heading and original text. For the veto only,
  compare the first complete word after opening punctuation, whitespace,
  brackets and quotation marks. Use Unicode compatibility normalization
  and caseless comparison. Reject a leading See or missing word. Preserve
  genuine words such as Seed and ordinary later uses of see in prose.
  An unparsed opening cannot authorize an implicit reference.
* Both local collection routes must use the same decision for direct
  requests and the end of a link. Keep approved explicit origins,
  caption checks, independent endpoint grants and navigation-only
  fragments intact. Never infer or traverse an additional edge.
* Exercise punctuation mutations, case and Unicode forms, two new
  synthetic originals, both partial grants and a real approved follow
  in normal and optimized Python. Check exact full and partial original
  reads and reject unsupported results without partial evidence.

Preserve a veto on either the printed token or the compatibility form.
A symbol next to a word can expand into letters and erase a boundary
when normalized. Check both forms on definitions and captions.

## Wrapped reference results

The [live check](../tools/grounded/wrapped_check.py) at `e1f1a26` ran
the unchanged `528c7241` lookup code on two new synthetic originals.
Each route in each mode returned seven incorrect results. Both D2 and J5
were supported alone, even when the reader lacked the other original.
The approved D5 link also returned J5 as support for an unresolved
second step. Quoted and bracketed variants failed. The denied Source
opens still withheld all bytes.

Runtime `9ac05ce17d9320aeb686ee93c80d965417653f80`, tree
`78e1a86ee66a0d6e69811eb9ccfd157c81d8dca5`. Only the shared printed
terminal check changed. It examines complete alphanumeric words on
the original and NFKC forms with case folding. Modifier apostrophes
and punctuation act as word boundaries. The printed heading, source
identity, approved links and quote remain unchanged. Keep captions,
continuations and unparsed definitions conservative if See occurs
anywhere. This can withhold a legitimate ambiguous passage.

Use the [Linux setup](#reproduction) with Python 3.12.14 and its
Unicode 15.0.0 database. Repeat with `-O` after `-B`.

~~~sh
python -B -S -m unittest discover -s tools/grounded -t .
python -B -S -m unittest discover -s tools/indexed -t .
python -B -c 'from tools.etl import embeddings; embeddings.initialize(); import unittest; unittest.main(module=None)' tools.etl.test_grounded_search tools.etl.test_collection_search tools.etl.test_edition_lifecycle tools.etl.test_editions tools.etl.test_source_blocks tools.etl.test_local_spans.Spans
python -B -m tools.grounded.wrapped_check
python -B -m tools.grounded.pointer_check
python -B -m tools.grounded.span_check
~~~

Both modes passed 46 grounded, 76 indexed and 64 collection, access
and projection controls. The [mutation checks](../tools/grounded/test_terminal.py)
include all 842 punctuation characters, colon and period headings,
nested quotes, mixed case and compatibility forms. Folding alone missed
seven supplemental symbol cases before the original-word veto was kept.

On live Neo4j and local E5, each binding passed all 16 new requests per
mode. Ten abstained, three withheld and three returned exact evidence.
The two Seed definitions and the approved D6 follow produced four
ordered full and range pairs. Four denied reads returned no bytes.

The prior 13-request pointer exercise passed per binding, with four
readback pairs and two denied opens. The split fragment remained
navigation-only, its question abstained, and the intact passage still
returned support. Both original and range pairs passed. The earlier
pointer and fragment result lines matched byte for byte in each mode.
Independent review, native parity and separate table integration remain
open. This synthetic evidence grants no release approval.

## R07/R08/R13/R17/R71 · Exact navigation contract

Freeze these synthetic controls before changing lookup. Only the opt-in
grounded route may recognize one explicit open, show, find or look up
command for an exact numeric-bearing text key. A text key such as
`text-Z8` or `P3` names a catalog item. It implies neither a printed
heading nor a physical page number. Require complete authorized competition,
nomination of the exact owner, a direct verified path and the current
original. Return the passage with role `navigation`. Never infer a definition,
object, cell or pointer destination from this operation.

A separate `Open physical page N in DOCUMENT EDITION VERSION` or
`Show page N in DOCUMENT EDITION VERSION` request must pin one authorized
original and a positive one-based physical page with a verified part there. Resolve this address
by structured Search without ranking. Return only page coordinates and
the authenticated source locator as navigation. Do not expose an object
match, caption, cell, quote or answer. A missing figure never triggers
page fallback. Unpinned numbers, qualifiers, incomplete or conflicting
identities, unsupported detail and missing anchors must fail closed.

Use the inventory caption grammar for the printed ID, maximal suffix
and continuation at proposal and admission. Cover colon and dash forms,
including different catalog keys. Preserve strict title, route, cell and
source checks. Record aggregate rejection stages separately from rank and
delivery. No diagnostic text belongs in the caller response.

Check both Python modes with disposable native indexes, synthetic originals,
full and range readback, denied and stale access, cross-edition ambiguity,
terminal pointers and the frozen 99-coordinate table exercise. Keep the
previous results and log any regressions. No private or held evaluation.

## Exact navigation results

R07/R08/R13/R17/R71. On the unchanged runtime at `2e0b0d83`, the new
[live exercise](../tools/grounded/navigation_check.py) stopped after 29
requests with nine mismatches. Seven expected sources and one clarification
abstained. A hidden sibling also produced abstention in place of withholding.
The same-key dash and colon tables already opened. The
[selector controls](../tools/grounded/test_navigation.py) exposed the dash
failure when a catalog key differed from a printed ID. Qualified staging
still requires a verified occurrence and its own exact printed key.

At `26d4408` both modes passed the 31 live requests. Further controls
then found a passage containing a wrapped See instruction could still
open as navigation. A colon inside a dash title also let a member selector
promote a continuation on a partial title. The global route abstained.
Unmarked legacy rows entered the caption proposal and complete generated
line keys tripped the multiple-number screen. These findings remain
separate from the earlier [wrapped reference results](#wrapped-reference-results).

Runtime `6766f4aee55bc089e7e337931fd7ea5fa4ea0ddd`, tree
`6a85762c080a976f003d6ccde4fdc3bbd1b58883`, uses the complete parsed
title. It excludes plain rows and conservatively rejects even incidental
whole-word See in a catalog passage. A complete native page-line key can
identify a text asset. The supported commands begin with `open`, `show`,
`find` or `look up` and accept an optional `text` before a text key.
Split and unresolved bindings remain ineligible for a text answer.
Use a separate pinned physical page command to open
an anchored sheet without resolving an object. For example, compare
`Show P3 in guide n1 v1` with `Open physical page 3 in guide n1 v1`.
Check for `role=navigation` in both responses. Only the latter returns
`kind=page` with the minimal page fields and locator. Pages without an eligible
part abstain. The ground truth for `P3` is on page 1.

In both modes the final run passed 31 requests. Ten sources reopened
byte-for-byte in full and by range, including three page-only results.
One collision clarified, 16 requests abstained and four were withheld.
Eight additional denied opens returned no bytes. The split projection
retained one explicit navigation result, an abstention and an intact
answer with two original readback pairs. Each mode passed 56 grounded,
76 indexed and the 86 focused tests from the [combined suite](table-collection.md#combined-results).
Counts refer to suites, which overlap.

The preceding `26d4408` regression outputs matched the supplied base
receipts in both modes for the 13 pointer and 16 wrapped requests per
binding, the 25-request collection, the four-book mixed exercise and
99 verified table coordinates. The final focused rerun above covers the
subsequent guards. The cell resolver, approvals, grant logic and
authenticated Source provider remain unchanged.

Use the [pinned environment](#reproduction) and run the following at
the final runtime, along with the 86-test command in the combined suite.
The preceding regression used the five corresponding
live commands in [combined results](table-collection.md#combined-results),
excluding the split projection run separately here.

~~~sh
for mode in -B -OB; do
  python "$mode" -S -m unittest discover -s tools/grounded -t .
  python "$mode" -S -m unittest discover -s tools/indexed -t .
  python "$mode" -m tools.grounded.navigation_check
  python "$mode" -m tools.grounded.span_check
done
~~~

With the optional operator counter, `input_rejected`, `scope_rejected`,
`page_rejected`, `terminal_rejected`, `member_rejected` and
`delivery_rejected` distinguish collection refusals. Member
`identity_rejected` marks a veto of a proposed witness. Member counts
include nonmatching books. Only `collection_delivered` counts final
successes through the grounded binding. The outer table wrapper may
reject a request before that binding runs. No diagnostics enter responses.

Synthetic Linux checks only. Independent successor review, native
parity, actual source coverage, regression and fresh cross-document
acceptance remain open. No deployment approval follows.

## R07/R08/R13/R17/R71 · Typed text prefix contract

Independent review of `7321e8a0` found seven safe misses. An optional
`text` prefix left a complete native line address or dotted key in the
generic parser. Its numeric and punctuation guards then rejected the key.

Freeze the comparison on synthetic originals. After normal preflight, one
explicit `open`, `show`, `find` or `look up` command with the `text` prefix
must resolve the same exact text address as the unprefixed command. Bind
one nominated owner per member before generic parsing. An absent, competing
or wrong-kind literal cannot trigger a different lookup. Preserve full
authorized competition, ambiguity without links, exact pinning, terminal
checks, typed navigation and original full/range readback. Keep the
arithmetic screen unchanged, including its conservative hold on `Q35-2`.
Exercise both Python modes and retain the prior navigation controls.

## Typed text prefix results

The [paired exercise](../tools/grounded/prefix_check.py) at `172bc577`
used the unchanged `7321e8a0` runtime. Six expected navigation responses
and one duplicate-edition clarification abstained in each mode. The
[selector tests](../tools/grounded/test_navigation.py) also exposed a
member-local fallback to a definition whose key included the word
`text`. The collection had already vetoed that fallback.

Runtime `1b72de197100c39d562e461e14a3f40a31c34dee`, tree
`782671ddbb8788baf5173772f3aa08ad4dd12cf9`, resolves the complete
typed address through the existing exact lookup and budget checks.
It rejects colliding literals and does not retry a missing typed key
as another request. Catalog identity, printed references, grant checks
and authenticated Source remain separate checks. The arithmetic screen
still withholds `Q35-2` before nomination, with or without the prefix.

Each Linux mode passed 32 live requests. All eight pairs gave identical
responses with and without the prefix. Fourteen navigation results
reopened the exact original in full and by range. Two clarifications,
13 abstentions and three withheld requests carried no evidence. Both
denied opens returned no bytes. The original 31-request navigation
exercise matched its previous output byte for byte. Each mode passed 59
grounded, 76 indexed and 24 collection tests.

Use the [pinned environment](#reproduction) with three synthetic
originals and disposable loopback Neo4j. Run the first live command on
`172bc577` to reproduce the seven baseline misses. Run the full sequence
at the corrected revision.

~~~sh
for mode in -B -OB; do
  python "$mode" -m tools.grounded.prefix_check
  python "$mode" -m tools.grounded.navigation_check
  python "$mode" -S -m unittest discover -s tools/grounded -t .
  python "$mode" -S -m unittest discover -s tools/indexed -t .
  python "$mode" -c 'from tools.etl import embeddings;embeddings.initialize();import unittest;unittest.main(module=None)' tools.etl.test_grounded_search tools.etl.test_collection_search
  python "$mode" -S tools/engineering.py --check
done
~~~

Independent successor review, native parity and actual-corpus acceptance
remain separate gates. No broader interpretation or release is authorized.

## R07/R08/R13/R17/R71 · Authorized literal competition

The independent review of `09214dac` found an ownership mismatch.
A member containing both `P3` and the literal `text P3` abstained on
`Show text P3`. Splitting those keys between two eligible members
let the stripped key supply navigation. A local abstention is insufficient
evidence that the other member has no competing owner.

Freeze a synthetic comparison before changing selection. Check the full
command, its verb-stripped payload and the actual address, including raw
and normalized spellings, against every eligible asset of every kind.
Use one collision rule in the collection and member selector. A collision
must abstain before nomination and without a locator. A document, edition
and version pin restricts eligibility. Exclude unauthorized members while
preserving the hidden-sibling veto. Two eligible text owners of the actual
address alone still need qualified clarification and both nominations.

Check member order, same-member and split catalogs, different kinds,
dotted and native line addresses, exact original full/range bytes, grant
rotation, stale releases and membership changes in both modes. Keep
arithmetic, pointer, navigation role and source constraints intact.

## Literal ownership results

R07/R08/R13/R17/R71. The [live comparison](../tools/grounded/ownership_check.py)
at `1e0aa66` used the unchanged `09214dac` runtime. Both Python modes
returned a source on all ten cross-member collision probes. Two same-member
collisions abstained only after ranking. The six review cases included
all four verbs, a dotted address and a literal owned by a second text
asset. The additional probes covered native line key syntax, a whole
command, punctuation and varying spaces.

The [selector controls](../tools/grounded/test_navigation.py) initially
failed all 720 variants. Combining repeated spaces and a question mark
then exposed 30 further misses in an interim fix for the two-word verb.
Runtime `5315cef79c7fb21a0c0930010b6af16a5ae22764`, tree
`a2c37ce4b28e5b2866a693f2b97f94a38c0146f3`, passed all 840 combinations.
One shared predicate checks literal owners in the eligible collection
and each local selector. Folding whitespace can block a collision. It
cannot establish a positive match. The optional question mark survives
for this veto only. Ordinary pin, nomination, budget, terminal and
original checks still apply.

Both modes passed 46 new live Search requests across four generations.
The 30 abstentions and four withheld requests made no lexical or vector
calls. Two duplicate-key clarifications returned no links. Ten navigation
results reopened the exact original in full and by range. Ten denied
opens returned no bytes. Grant changes, reversed member order and removing
the competing catalog invalidated earlier tickets. An authorized caller
could still open the exact pinned member. The unpinned address became
available when the rival was outside the eligible set.

The earlier 32-request prefix and 31-request navigation exercises retained
byte-identical output in each mode. The unit suites passed 62 grounded,
76 indexed and 24 collection tests per mode. Use the same
[pinned environment](#reproduction) and
[prior commands](#typed-text-prefix-results) at the corrected revision.
Add the following live comparison. At `1e0aa66` it stops on the first
generation's mismatches.

~~~sh
python -B -m tools.grounded.ownership_check
python -OB -m tools.grounded.ownership_check
~~~

These are Linux synthetic results. Independent successor review, native
parity and actual-corpus acceptance remain open. The arithmetic hold on
`Q35-2` remains in force.

## R07/R08/R13/R17/R71 · Polite text navigation contract

On the opt-in route, allow one whole `please` at either edge of an
otherwise exact `open`, `show`, `find` or `look up` text command. Allow a
separating comma and the existing final question mark. A trailing
`please` may precede or follow a complete document, edition and version
pin. Keep the optional `text` type and every character of the address.
This rule supplies no other verbs, aliases, answer types or pin defaults.

Before ranking, check the entire eligible inventory for competing literal
keys. Preserve the original command and the forms exposed by removing
framing, the verb or the explicit type, with and without final punctuation.
A rival of any kind vetoes the lookup. Duplicate actual addresses still
require clarification. Enforce identical competition on the local member,
even for an omitted nominee. Keep the native-line exception limited to
intact addresses. Arithmetic, unsupported detail, unverified figures and
terminal pointers stay outside text navigation.

Freeze paired synthetic checks first. Compare exact results and authorized
full and range bytes, include denied and stale access, and repeat in both
Python modes. Leave earlier exercises and receipts intact.

## Polite text navigation results

R07/R08/R13/R17/R71. The [paired exercise](../tools/grounded/framing_check.py)
at `2f54842` ran on the unmodified `2b4f266` reader. Both modes missed
13 expected navigation results and returned two unwanted sources on
literal collisions. The [selector controls](../tools/grounded/test_navigation.py)
at `199eb83` missed all 200 paired variants and 186 of 450 collision
variants. An initial draft could remove framing twice
from `Open P3 please please`. The final rule checks a complete command
in one pass and keeps exposed literals for the ownership veto. The verb,
type and original address still need independent validation. An exact
version named `please` remains a version.

At `1e6eb4d` all 38 requests passed in both modes. Two further synthetic
catalogs at `14ed4e6` exposed a fallback to a printed definition when
another member owned the complete polite phrase or its payload. Both
returned an unwanted source in the normal-mode rehearsal. The same
literal veto now applies before that fallback.

Runtime `c09c8218398a298c5053f8014757ea9e0fd67d2f`, tree
`1bbe675d76d8dca197e26497e405ee1242736670`, passed the 200 paired and
450 collision variants in both Linux modes. Each mode passed 40 live
requests. All 22 navigation results reopened the correct full original
and exact byte range. Two duplicate-address clarifications carried no
evidence. Fourteen abstentions and two withheld requests made no member
nominations. Four denied opens returned no bytes. The 46 ownership, 32
typed-prefix and 31 navigation requests produced byte-identical reports
to the prior revision. The 68 grounded, 76 indexed and 24 collection tests
also passed in each mode.

Use the [pinned environment](#reproduction) and the
[earlier exercises](#literal-ownership-results) plus these commands.
The first prefix rerun stopped during synthetic staging with pypdf
absent from the import path. It passed with the existing pinned pypdf
6.21.4 and cryptography 50.0.0 dependencies available to that process.

~~~sh
for mode in -B -OB; do
  python "$mode" -S -m unittest tools.grounded.test_navigation
  python "$mode" -m tools.grounded.framing_check
done
~~~

The arithmetic restriction on `Q35-2` remains. A missing printed figure
identity still cannot establish a figure match. This synthetic result
leaves independent successor review, native parity and actual acceptance
open.

## R07/R08/R13/R17/R71 · Printed literal ownership contract

For an exact text-shaped command, compare every preserved command and
payload with both catalog keys and independently verified printed
identities. A heading may have an unrelated internal key. Check complete
identities with the existing heading and opening-caption parser. Words
in a passage, definition body, row, title or continuation cannot become
a heading. Folding case and spaces may veto a lookup. It cannot supply
evidence.

Apply the same rule before ranking on the eligible collection and the
local reader, and before falling back to a short printed ID. Missing
local text is distinct from a competing owner. A veto returns abstention
without links. Keep duplicate-address clarification, exact pins, current
grants, native nomination, terminal and verified Source checks intact.

Freeze synthetic direct and collection controls before correction. Vary
the routing key independently of the original, the member partition and
order, the printed role and both grants. Compare both Python modes and
reopen the selected original in full and by range.

## Printed literal ownership results

R07/R08/R13/R17/R71. Independent review rejected `880fd50a`. The
[synthetic exercise](../tools/grounded/heading_check.py) at `54ce7a8`
reproduced all six cross-member wrong links with unrelated routing keys.
Across both member orders the expanded exercise found 20 wrong links
per mode, including those six. Fourteen came through the collection
and six through the direct reader. With matching routing keys three
direct refusals still ran the indexes. The [selector matrix](../tools/grounded/test_navigation.py)
at `021f2bf` varied punctuation, spaces, case, placement, role and alias.

Runtime `f119ee5b54c87181f520eda20d76d00161f92925`, tree
`7a552797e2189e6a3aed1d418fbf32b23103ffe6`, checks the same complete
forms against both keys and verified printed identities before ranking.
Only an exact printed heading or opening ID participates. A title,
body word or routing alias cannot establish printed evidence.

Both Linux modes passed 57 collection and 18 direct requests on the
same two synthetic PDFs across three generations. All 39 abstentions
and three withheld results returned no evidence and ran neither search
lane. The 18 support and 15 navigation results each reopened the correct
full original and bytes 17 through 40. Ten denied or stale opens returned
no bytes. The prior 149 requests in four exercises produced identical
reports. All 70 grounded, 76 indexed and 24 collection tests passed per
mode.

Use the [pinned environment](#reproduction), [earlier commands](#polite-text-navigation-results)
and the new exercise.

~~~sh
for mode in -B -OB; do
  python "$mode" -m tools.grounded.heading_check
done
~~~

The `Q35-2` arithmetic hold remains. Exact text navigation supplies no
figure, cell or technical claim. Independent successor review, native
parity and actual acceptance remain open.

## R07/R08/R13/R17/R71 · Punctuation contract

A terminal question mark can belong to a competing literal. For every
exact command, preserve the original wording, command, payload and
complete address with and without the supplied terminal punctuation.
Removing the optional type or politeness must preserve that competition.
Never add punctuation absent from the request or broaden the command
grammar. These alternatives can only veto a shorter lookup.

Freeze synthetic controls before correction. Compare all four verbs,
plain and polite, with and without the type. Include a competing key,
a heading with an unrelated key, a local rival and an excluded member.
Require abstention before ranking when both alternatives are eligible.
Check full and range readback when a pin or grant excludes the rival.
Retain the existing nomination, role, edition, terminal and Source gates.

## Address punctuation results

R07/R08/R13/R17/R71. Independent review rejected `bcbb7e31` for plain
typed commands that lost the final question mark on the address.
The [live comparison](../tools/grounded/punctuation_check.py) at `533d0ae`
reproduced all four reported deliveries. Across four verbs and a pinned
same-member case, 13 collection requests and four direct requests
returned unwanted navigation links per mode. The [selector matrix](../tools/grounded/test_navigation.py)
at `1e08922` missed 48 of 384 collision cases per mode.

Runtime `5fb8ae941d2233f03264f0e95544fd78e8bc716c`, tree
`65bde0b920f22d4810bf89fd4297d83cd1c54ddb`, uses the same complete
address forms for plain and polite commands. It preserves punctuation
for the collision check only. The exact address still needs a nomination
and an authorized original. The arithmetic restriction on `Q35-2` and
the figure and terminal checks remain.

Both Linux modes passed the 384 cases and all 112 new live requests
per mode. All 102 abstentions and two withheld results had no links or
ranking calls. Eight navigation results reopened the exact full original
and bytes 17 through 40. Ten denied opens returned no bytes. The prior
75 printed-heading and 40 polite-command requests produced byte-identical
reports. All 72 grounded, 76 indexed and 24 collection tests passed per
mode. Independent successor review, native parity and actual acceptance
remain open.

Use the [pinned environment](#reproduction) and run the following.

~~~sh
for mode in -B -OB; do
  python "$mode" -S -m unittest tools.grounded.test_navigation
  python "$mode" -m tools.grounded.punctuation_check
  python "$mode" -m tools.grounded.heading_check
  python "$mode" -m tools.grounded.framing_check
done
~~~
