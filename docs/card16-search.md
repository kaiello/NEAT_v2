# Card 16A · Local collection search and lifecycle experiment

R01, R04, R07–R08, R11, R13–R17, R70–R71. Extend the
[local edition experiment](card16-editions.md) on synthetic sources
only. Keep earlier releases, the default indexed reader, payload budgets
and the private baseline unchanged.

## Acceptance contract

* Bind one immutable digest and length to each source key and version
  across all approvals. Competing or later different bytes must fail.
  Reopen persisted originals without trusting a new caller-supplied
  digest. Use a fresh experimental store. Refuse earlier ambiguous
  digest-keyed stores without attempting migration or repair.
* Validate the exact persisted collection head against the existing
  state size limit before any graph preparation. Test the allowed
  boundary and overflow, including sixteen members with maximum grants.
  One conditional switch still controls visibility. Read-only attachment
  must recheck the active generation, pins, originals, graph and indexes
  after reopening the store. Missing evidence must never trigger repair.
* Only an actual earlier active collection can be rolled back. Use a
  new generation, the current grants for each identical original and
  newly verified tickets. Reject missing or unmatched sources, stale
  operators and inactive candidates. Never restore earlier permissions.
* Authenticate the current organization and subject. Restrict eligible
  releases by both grants **before** any nomination, scoring or fusion.
  Use the existing indexed reader, full-text and pinned E5 routes on the
  bounded eligible members. Recheck after I/O and before returning.
  Exact source restrictions may narrow the request. Never silently
  choose an edition, substitute a missing source, infer a table value or
  interpret a figure. Preserve actionable ambiguity or abstain.
* Support bounded navigation questions, ordered independent lookups
  and an explicit request to follow a printed connection. Verify the
  printed relationship and both exact endpoints on their originals.
  Separate returned passages never establish a new relationship.
  No similarity score creates evidence. Return only selected witnesses
  and authenticated original locators. Never return a partial successful
  answer to an unsupported combined request.
* Exercise a three-original synthetic fixture with conflicting editions,
  scoped access, unseen-by-ranking denied members, open wording, mixed
  evidence, ambiguity, absence, printed links, full and range readback,
  grant rotation, read-only restart and rollback. Run focused controls
  in both Python modes. Keep wider corpus migration and independent NLQ
  evaluation behind the [existing gates](build-plan.md#card-16a--legacy-pilot-and-staged-integration).

## Local interface

Use a fresh trusted store. [Freeze](../tools/etl/source_blocks.py) binds
each observed key and version to one receipt in that store, even across
collection generations. A completed legacy digest-only marker blocks
both reads and freezes. Revalidate the provider originals independently
for a fresh store. One local builder stages and activates the exact
approved manifest with the [existing limits](card16-editions.md#contract).
The serialized head also has an independent 393,216-byte limit.

Bind [Reader](../tools/etl/edition_reader.py) to the release and trusted
session callback. Use `ask(question)` for [collection navigation](../tools/etl/collection_search.py).
For example, the synthetic rehearsal asks “Which definition mentions
the green strip?” and “What does G2 refer to?” Append `in DOCUMENT
EDITION VERSION` to restrict a clause to an exact original. To request
several passages, repeat the full command after each “and”. A connector
alone establishes no relationship. Only a single follow request may
traverse one approved printed reference with both endpoints authorized.

* At most 240 printable characters, three clauses and sixteen members
  give at most 48 single-ticket searches. Each retains its own native
  full-text and vector lanes, fusion and eight-owner selection budget.
  A whole-inventory check may veto an omitted competitor on an eligible
  ticket. It cannot supply a result. A denied sibling edition prevents
  an unpinned hit on that document. No scores compete across releases.
* `sources` preserves indexed support and context in `role`, the original
  typed `part_role`, quote, version, digest, page, evidence ID and locator.
  Pass the locator to `open` for authenticated full or single-range
  delivery. A single ambiguous question can return two or three exact
  choices. Unresolved, unsupported or over-budget requests abstain.
  Stale access or failed verification withholds delivery. Use the existing
  structured `search` for exact keys outside this English grammar.
* [attach](../tools/etl/editions.py) reopens the active release with a
  common authorized operator. It reconstructs the expected vectors and
  verifies the existing graph and ONLINE indexes without preparation.
  `rollback` reissues an observed earlier approval with the identical
  original set and current per-original grants. It prepares new tickets
  and advances generation through the same conditional activation.

## Earlier failures

Review of `2a21cd7` accepted the bounded trusted-host synthetic path
only. A maximum grant list exceeded the state budget after preparation.
The new controls also exposed competing bytes for one provider version,
missing attachment and rollback, and no question entry point. The first
test double lacked index metadata. The corrected double checks both
valid and absent index proof.

The first live rehearsal on `7e0eba0` passed 18 requests. Additional
controls at `89a5fd2` reproduced two incorrect selections. An omitted
or overflowing member could let another edition appear unique, and
punctuation cleanup could shorten a version or key. The corrected route
abstains in these cases. At `7ba8c6b` the result still lost the indexed
support role. Both role fields are now checked. All controls remain.

## Synthetic Linux results

Base `2a21cd735ee109f7d0041f45e7d0bcfd58f5e8db`. Run at
`ef3e75eb1cae48b011e13fcc67d6142a80d0dd95`, tree
`901542845931b0d1b38848756a029b12d5ece54a`. Use the [pinned Linux
environment](card14b-acceptance.md#reproduction) and run both commands
again with `-O` after `-B`.

~~~sh
export OMP_THREAD_LIMIT=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false AWS_EC2_METADATA_DISABLED=true
export NEAT_RANK_TEST=1
python -B -m unittest -v tools.etl.test_collection_search tools.etl.test_edition_lifecycle tools.etl.test_editions tools.etl.test_source_blocks
python -B -m tools.etl.collection_smoke
~~~

Each mode passed 38/38 focused tests. With real local storage and a
graph double, sixteen members accepted exactly 393,216 serialized
bytes. One byte over and a 407,368-byte maximum-grant head both failed
before any graph preparation. Simultaneous different freezes for one
version yielded exactly one winner. Reopening preserved its bytes.

The [live exercise](../tools/etl/collection_smoke.py) used local Neo4j,
pinned E5 and three small synthetic PDFs. Each mode passed 18 requests
with eight supported, one clarification, three abstentions and six
withheld before any ranking. Each made 33 full-text and 33 vector
queries. A single-member subject used only the two permitted lanes.
All eleven full-digest and range pairs matched, and four stale locator
reads returned no bytes. Reopening the SQLite store and reconstructing
the reader against the running graph succeeded without preparation.
Grant rotation removed access. Rolling back the approved link at
generation three retained the new grants and denied the former reader.

| Shared-host observation in ms | Normal | Optimized |
| --- | ---: | ---: |
| Median question including refusals | 173.54 | 197.32 |
| Maximum question | 625.06 | 581.81 |
| Reader reattachment | 267.36 | 162.11 |

## Pilot gates

Require independent review, owner-approved scope and the isolated
Card 15 baseline first. The host supplies identity. Verify actual
authentication, crash recovery, operating-system parity and the cost
of full verification on representative sources before relying on this
path. Reattachment recomputes E5 vectors. Every shortlisted original
is rechecked in full. No server restart, dense-corpus latency guarantee,
free-form inference, shared-entity join or private evaluation is claimed.
The [full migration, separate known and fresh tests and cloud gates](build-plan.md#card-16b--cross-document-evaluation-and-measured-improvements)
remain open.

## Independent review and PR 15 integration

Independent Cloud review of `63be65d86684f2506c054b5452c1c4816db319e0`
confirmed the [synthetic results](#synthetic-linux-results) in both
Python modes. The 38 focused and 76 indexed checks passed. All 18 live
outcomes matched, including eleven full/range pairs and four stale
denials. Only eligible tickets reached the 33 full-text and 33 vector
queries. Conflicting editions prompted clarification without citations.
Review confirmed pre-index state rejection above 393,216 bytes and one
durable digest per provider key and version. A supplemental 4 MiB guide
exercise covered a printed cross-member reference, continuation and
eight readback pairs.

Local merge `361be1d93b9d085541dba5c75b87ffd48803425f`, tree
`17cd65578c014a99647f3d8ae2a04c623ff6ae64`, took PR 15
`d3371573ad019956a813f0d50ecf47a0a9a6e5e0` first and the reviewed
revision second. No conflict resolution was needed. Only the
[Card 15 closure](card15.md#integrated-synthetic-closure) differs from
the reviewed tree. All 247 entries outside documentation retained
their exact modes and object IDs. The live results above belong to
the reviewed revision.

On Linux with Python 3.12.14, run these commands again with `-O` after
`-B`. Each mode passed 76 indexed and 32 engineering checks. The
standard-library ETL run passed 45 with three opt-in model skips.
Both modes validated the links, 37 cards and 69 results. Review queues
matched and board regeneration was byte-identical.

~~~sh
python -B -S -m unittest discover -s tools/indexed -t .
python -B -I -S tools/etl/check.py
python -B -S -m unittest tests.engineering_checks
python -B -S tools/engineering.py --check
python -B -S tools/engineering.py --ready
~~~

Review supports only an isolated shadow pilot after native parity, the
[baseline and scope gates](build-plan.md#card-16a--legacy-pilot-and-staged-integration)
and verification of rights to each original. Use a fresh store with the
new version bindings, an isolated graph and an authenticated host.
Keep incumbent traffic separate. Card 16B selection requires its own
review before integration. Full migration, both evaluation passes and
[adoption](build-plan.md#card-16b--cross-document-evaluation-and-measured-improvements)
remain open.
