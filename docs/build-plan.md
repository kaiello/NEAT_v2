# Delivery cards

The [goal](../GOAL.md) and [requirements](spec.md) govern these cards.
Require a separate commit for the intent and acceptance boundary before the
first implementation. Keep fixture truth independent of returned answers.

## Roadmap

Use the [generated board](board.md) for current dependencies, gates and
results. [Engineering traceability](engineering.md) explains its source.
The [original sequence](#original-sequence) and Card 6d task notes are
historical. The original “6” planning row described a future pilot. The
later Card 6 implemented local contextual retrieval. Neither implies
approval for a pilot.

* The [default reader](spec.md) reaches Card 6d. Keep the
  [independent miss](research-index.md#card-6d-results) visible.
* [7A](card7a.md), [7B](card7b.md) and [8](card8.md) separate route recall,
  proof of a requested fact and reviewed names. [8A](card8a.md) adds an
  isolated inventory and original-pixel experiment. See the [v7 receipt](card8a-paper.md#independent-engineering-review-and-final-native-replay).
* [PR #11 merged](engineering.md#pr-11-merge) on the feature branch.
  [PR #12](cloud.md#corrected-engineering-acceptance) passed the R69
  synthetic engineering checks on `bc9bfed`.
  [R70](#r70-ingest-roadmap) separates synthetic experiments from adoption and release.
* [Legacy inventory and mapping](#legacy-inventory-and-crosswalk) run
  in parallel with Card 15, alongside synthetic capacity checks. Before
  any Lambda implementation, require every approved original, known
  regression parity and fresh independent cross-document acceptance.

## R70 ingest roadmap

**PR #13 experiment.** The [corrected PR #12 gate](cloud.md#corrected-engineering-acceptance)
passed and the feature merge is `ea93d72`. The [independent reviews](pr13.md#candidate-review)
cleared bounded synthetic engineering through `f05c0ec` on Linux and
native Windows. PR13Lab remains experimental. Adoption requires a separate
owner decision. Keep the default reader unchanged.

### Synthetic ingest and index acceptance

1. Process bounded [page shards](card8a-portable.md) in parallel.
   Reconcile each physical page exactly once against the pinned document,
   edition and release. Compare with serial assembly. Test retry and
   out-of-order completion. Reject missing or duplicate pages, changed
   bytes and mixed editions before publication.
2. Build native full-text and vector indexes. Check full-text lookup
   and E5 text search independently against expected synthetic matches.
   Keep visual candidates in a separate optional lane. Record index and
   model versions and which lanes ran. Exact identifiers must still lead
   to the same evidence with visual search disabled.
3. Enforce scope, grants and active edition and release **before the first
   top-k in each lane**, including native full-text, vector, visual and
   graph expansion. Use isolated eligible indexes or search the eligible
   subset exactly. Filtering global results before reciprocal rank fusion
   can already have lost the target. Compare both raw text lanes after an
   edition switch with many older matches. Test rollback, revocation and
   denial for search and original access.
4. Traverse typed graph relationships for definitions, figures and
   tables. Verify each hop against the original wording, caption, OCR
   text or table content. Reopen every evidence link at its exact
   document, edition, physical page, printed label and asset.
   A visual match can only suggest a candidate.
   Never interpret a figure. Clarify ambiguity or abstain without support.

Use [ingest](../.agents/skills/ingest/SKILL.md) to reproduce the synthetic
build and [review-ingest](../.agents/skills/review-ingest/SKILL.md) for
independent read-only inspection. Practice 13 binds the [source checks
and separate gates](pr13.md#integration-checks) to measured revisions.
The local graph double alone cannot establish native index behavior.

The [deferred work](#card-15--corpus-and-independent-evaluation) retains
the original board IDs for corpus access, unseen questions and owner
approval. See the [Lambda prerequisites](#card-17--lambda-packages-and-console-review).

## Card 14A · opt-in indexed Search

[R71](card14a.md#r71-contract) connects scoped native nominations to
witness selection and independently authorized Source delivery. Keep
the default reader, R70 measurements and deferred gates unchanged.
Retain the [public development gate](card14a.md#public-engineering-gate)
for regression checks.

## Card 14B and integrated review

[Card 14B](card14b.md) owns release completion, index readiness and the
registry. [Grant changes](card14b-grants.md) follow the same activation
gate. Independent Cloud and Windows checks passed for the
[combined synthetic reader](card14.md#synthetic-engineering-decision).
The calibrated replay resolved the earlier Windows identity mismatch
on the synthetic fixtures. Keep this path opt-in and the default unchanged.

## Card 15 · Corpus and independent evaluation

Freeze the baseline on **one approved original and one edition only**.
Keep all legacy material outside it. Both stages remain deferred pending
the PR13 and Adopt14 owner decisions and separate permission for each
stage. The Card 14 synthetic checks grant no access to originals.

1. **Corpus** requires separate permission for the source and environment.
   Verify rights to the public or certified licensed original. Pin the
   document, edition, immutable version and digest. Review extraction,
   physical pages, printed labels, occurrences, table rows and printed
   links before any separately authorized activation. On the prepared
   isolated ticket, use [validate-corpus](../.agents/skills/validate-corpus/SKILL.md)
   to compare the private graph and Source responses with the original
   before evaluation.
2. **NLQ** requires separate approval. Freeze the release, scorer and
   acceptance criteria. An independent evaluator uses new questions and
   original-backed evidence with the
   [blind-eval skill](../.agents/skills/blind-eval/SKILL.md). Run the
   retrieval and evaluation phases through Search and Source. Measure ordered
   support, clarification, abstention and missing or extra citations.
   Verify exact pages, full and range reads, stale links and revocation.
   Preserve the [Card 6d miss](research-index.md#card-6d-results).

The [operator contract and public rehearsals](card15.md) confer no
private authorization. Keep private inputs, provenance, questions and
receipts out of Git.
Preserve the baseline before adding sources. Never tune on evaluation
questions, reuse held sets or hard-code answers.

## Legacy inventory and crosswalk

**Read-only inventory and schema mapping are authorized and active.**
Keep the legacy graph read-only. The board holds acceptance of the
private crosswalk (`LegacyMap`) pending review. Only read-only planning
and synthetic capacity experiments can proceed alongside Card 15.
No legacy pilot or actual migration ingest may start before its baseline.
Publication and promotion require separate approval.

Map legacy record and relationship IDs to the
[NEAT evidence contract](card14b-bridge.md). Trace each original's
document, edition, version and SHA-256 to its physical page, printed
label, logical asset, occurrence, ordered part, role and evidence ID.
For links, retain type, direction, endpoints and the supporting passage.
Preserve legacy IDs, mapping decisions and provenance privately.

## Card 16A · Legacy pilot and staged integration

The [bounded capacity experiment](card16-capacity.md) may run on
synthetic inputs in parallel. Its [Linux author run](card16-capacity.md#synthetic-evidence-log)
and [earlier failures](card16-capacity.md#prior-gaps-retained) belong to
a separate experimental card. The [edition and streaming successor](card16-editions.md)
and [authorized collection search](card16-search.md) have separate
synthetic checks. None grants migration or reader access.

**Format16** rehearses [format review after preflight](card16-format-review.md)
for R01–R04, R07–R08, R10, R17 and R70 using synthetic metadata only.
**FormatUse16** is deferred. Independent
review of this checker must precede publication. Operational review and
ingestion require separate authorization. An unresolved hold blocks
LegacyMigration. Keep the inventory frozen and request a qualified human
review or an authoritative replacement under its own identity.

1. **C16** follows the completed Card 15 blind baseline. Freeze the
   migration criteria and compare against that baseline. **LegacyScope**
   requires owner approval of the specific sources, versions, rights,
   readers and environment.
2. **LegacyPilot** requires C16, crosswalk acceptance and approved scope.
   Start with one document in isolation. Reingest missing or stale
   records from verified originals. Deduplicate only identical evidence
   within a scope and revision. Preserve separate rows, occurrences and
   continuations. Quarantine unresolved mappings and conflicting links.
   Verify Search and Source against the original before a wider pilot.
3. **LegacyMigration** requires ingestion and verification of **every
   distinct approved original in the full corpus**. Reconcile the frozen
   owner inventory with the staged manifest by document, edition,
   version and digest. Account for duplicate mappings and require exact
   coverage. A pilot, matching totals or a partial release cannot pass.
   Any missing, truncated, substituted or unverified original blocks
   acceptance. Apply [validate-corpus](../.agents/skills/validate-corpus/SKILL.md)
   to each original. Independently verify every promoted record,
   printed relationship and both endpoints.
   Promote only source-backed evidence and verified edges into
   a staged candidate. Keep the legacy graph intact. Pin exact versions,
   release and generation. Verify [release-scoped index](card14b.md)
   membership and readiness, cross-document routes, rollback and access
   denial before freezing the integrated candidate for Card 16B. Wider
   migration and publication still require separate owner approval.

## Card 16B · Cross-document evaluation and measured improvements

Freeze the verified full-corpus release, runtime, scorer and criteria.
Require two separate passes on that same candidate.

**LegacyParity** covers known legacy NLQ regressions. An independent
reviewer checks every expected result against the pinned originals and
printed references. Quarantine unresolved or conflicting cases. Report
the entire frozen denominator, passes, misses, skips and quarantines.
Require every case to pass. Missing coverage or any unresolved case
blocks parity. Never count known cases as unseen evidence.

**C16B** requires fresh, independently authored questions and citation
truth across multiple documents and editions. Separate development and
blind sets from each other and from known regressions. Keep questions
and expected evidence for the blind set with the independent evaluator.
Never reuse the Card 15 questions or substitute one edition for another.

* Test direct lookups, multi-source requests and connections requiring
  an explicit printed link. Require the bridge passage and destination
  evidence in order. A shared name or high ranking cannot prove a link.
* Include ambiguous targets, missing or reversed links, wrong editions,
  unsupported claims and revoked access. Require clarification or
  abstention when evidence is insufficient. Never interpret figures.
* Reopen every cited page through Source. Verify document, edition,
  version, physical page, printed label, asset, role, quote and bytes. Score
  omissions, extra links and unsupported answers separately.

Use the planned `retrieval-improvement` skill to compare one change at a
time against the frozen candidate on the same fresh development split.
Measure quality, regressions and latency. Preserve misses. Keep the
baseline if no change is justified.
Use `blind-eval` once for fresh acceptance. Any revision after evaluation
requires renewed verification, parity and new independent questions.

**Review16** requires independent review of all three receipts for the
same commit, tree and frozen release. Record only approved public evidence
of the decision. Keep detailed receipts private.

Before recording any completed milestone, set `[adoption]` in the
[engineering manifest](engineering.toml) to the exact candidate `commit`
and a dedicated `release` gate ID. Add that gate to `C17.gates`. Use
one public ID per frozen release and verify its private binding during
review. Leave the table empty while no candidate is designated.

LegacyMigration, LegacyParity, C16B, Review16 and C9 must each own a
passing result for that exact pair before Lambda work. The selected gate
must be checked and contain only those milestones' results on that commit.
Preserve historical receipts under separate gates. A shared earlier pass,
a different release of the same code or an experiment cannot substitute.

## Card 17 · Lambda packages and console review

**C17** blocks all Lambda implementation, including local handler,
template and packaging work, until full-corpus verification, known
regression parity, fresh cross-document acceptance and independent
review pass. **C9** requires C8A, NLQ, C16 and Review16 plus explicit
owner and cloud approval for that exact revision. The board checks
dependencies and recorded evidence. It grants no permission.

[Reviewed matrix lookup](table-xy.md) also needs synthetic checks and
independent collection acceptance before packaging.

Only then build and test Ingest, Index, Search and Source Lambda packages
locally. Verify digests, size limits, permissions, rollback and revocation.
Stop at the
[read-only console checklist](aws-console-checklist.md). Require explicit
approval of the exact artifact and target before any upload, resource
change, paid call or deployment.

## Original sequence

| Card | Work | Exit gate |
| --- | --- | --- |
| 0 | Pin the contract, commands, scope and approval boundaries. | Internal links resolve, private origin verified, source inventory reviewed. |
| 1 | Generate two original short editions, a raster-only page, figure family and continued illustration. Write expected rows before extraction. | Native and OCR quotes resolve to one line each. Tampered bytes or labels fail. |
| 2 | Write immutable stage output and verify its completion before publication. | One winning completion, stale writes lose, prior active data survives faults, rollback advances generation. |
| 3 | Add term, exact ID, caption and OCR search with bounded explicit traversal. | Ordered supports, partial views and ambiguous families remain distinct. Compare graph-on and graph-off on identical questions. |
| 4 | Exercise both read handlers against local storage and role changes. | No evidence or bytes after denial, stale pin or unauthorized direct or range request. |
| 5 | Assemble the Lambda packages and inspect the template locally. | Record executed checks and limitations. Stop for [console review](aws-console-checklist.md). |
| 5a | Local semantic expansion under [R13–R16](spec.md#semantic-retrieval). | Freeze questions before calibration. Report coverage, source checks, abstentions and misses separately. |
| 5b | [R17–R20](spec.md#second-corpus) cover document-bound citations and qualified multi-part requests. | Freeze a second project matrix. Compare both selectors and disabled redirects. Check every link, access change and both Lambda packages. Record misses separately from source correctness. |
| 6 | Future owner-approved pilot and independent handoff. | Separate decision, tested identity boundary, monitored rollback and independently supplied truth. |

### Review after card 5b

The [Lumen results](acceptance.md) leave the negative-abstention gate open.
Before changing retrieval again, freeze new development examples for
missing attributes and coordinated questions that share one source.
Reserve an independently authored evaluation set for judging improvement.

## Decisions

Use reviewed manifests to avoid guessing from typography. Keep a small
per-edition index, bounded OCR and source delivery. Prefer a clearly
identified original page over an unverified crop. Use single-scope permissions
and a conditional pointer to make rollback and revocation observable.

Card 3 requires a real private Neo4j Community integration and tests with
the same links disabled. Compare local E5 candidate retrieval with lexical
at a matched budget. Allow a separately measured, fixed synthetic Flash
routing trial under [the model policy](decisions.md). Keep production
inference disabled. Consider visual ranking only after documenting a
baseline miss and obtaining a new benchmark and approval.

## Card 5c sequence

1. Freeze [R21–R24](spec.md#local-language-routing), two editions of the
   [Relay PDFs](../neat/relay.py) and [20 development and 16 held questions](../tests/relay_cases.py).
2. Pin the matrix bytes. Add routing, mixed-page ingestion, operator
   drafting, tests and separate local search packaging. Freeze the code
   before scoring held questions.
3. Run paired checks and record denominators, first failure stages,
   original-link integrity and packaging constraints. Stop for review.

The [pinned Lumen run](acceptance.md) at the v2 base recorded lexical
development 6 to 10 of 12 and hybrid development 8 to 11 of 12. Both
hybrids recovered 4/10 held supports. The first missing stage on dev 10
and held 3 and 7 was score separation. Held 4 and 6 failed exclusion or
alternative parsing. Held 8 and 9 split a single target. Held 11 failed
component clarification. Held 13 passed similarity without checking for
a duration. All 120 links reopened. These observations predate v3.
Only consider a second encoder on a separate approved card if a residual
miss justifies it.

## Card 5d sequence

1. [R25–R28](spec.md#local-handoff) freeze the [Valve generator](../neat/valve.py),
   source truth and [evaluation groups](../tests/valve_cases.py) on the
   local v4 branch. Check for duplicate questions and hash the matrix.
2. Write regressions before changing behavior. Address measurement and
   routing errors, drafting, error responses and packaging. Exercise the
   operator pack verifier including a missed positive. Use only development
   questions for calibration. Commit before running the held group.
3. Run the four paired CLI evaluations, graph and host suites, offline ZIP
   and both image checks and an operator-format rehearsal. Add results to
   [acceptance](acceptance.md) without changing earlier scores.

Use `python -B -m neat.demo valve-eval` and
`python -B tools/verify_handoff.py --pack out/valve-pack --semantic` with
the same local engine and pinned encoder. Stop at local review. Neither
hosted inference nor publication is part of this card.

Valve matrix SHA-256
`5fafb4c8205da75fbc7db64df2582ee62b15f75823b13d0991caa41f67e4eb69`.
The held set has nine supported requests, so eight complete recoveries
are required. Its five negatives and two clarifications are separate gates.
The project authors used supplied scenarios. This is a first-run project
holdout only.

## Card 5e

1. Freeze [review probes](../tests/paraphrase_cases.py), the
   [invariant generator](../tests/invariants.py) and [baseline](acceptance.md#card-5e-baseline)
   before any selector or verifier changes.
2. Implement R29–R32 and test the reviewed defects. Calibrate only on
   review and development cases. Keep generated families and earlier
   holdouts fixed. Rehearse the CLI and both package paths locally.
3. Record gates, residual misses and offline prerequisites. Tag the local
   documentation commit `card5e-freeze` even if a gate remains open.

A separate, later docs-only step may record the unchanged verifier reports
once per lane on an externally authored sealed pack. Any misses inform
a subsequent card. No sealed input is needed for these three commits.

## Card 6

1. Preserve the post-freeze scores and contested labels. Freeze visible
   examples and a separate project set before changing contextual
   retrieval. Compare lexical search and local E5 on the same inventory.
2. Check original-page navigation and abstention independently. Test
   both explicit identifiers and linked figures, qualifiers, ordered
   continuations and unsupported requests. Preserve the initial comparison
   before further development. Use a separate synthetic set for R41.
3. Review the [results](acceptance.md#card-6-results) against
   [R33-R41](spec.md#card-6-contextual-evidence). Keep sealed materials
   and detailed receipts local. The draft contains the reader, synthetic
   development tests and aggregate scores.

Outstanding work includes human adjudication, fresh examples for missed
navigation requests, a new evaluation after the next freeze, a complete
cold build and an uncoached operator trial. Do not tune against measured
holdout cases. Console approval is separate.

## Card 6b

1. Keep the original 475 cases and their graph sample unchanged. Freeze
   40 additional table-property negatives and 20 navigation scope negatives.
   On the unchanged e9a4a6d selector, both lexical and local E5 modes
   correctly withheld 10/40 and 14/20 respectively. The other 36 responses
   per mode were unsupported. The extension digest is
   `f0824982dcc5cef45ebd12a40750de565d76bfe26335ae3a9a712382f08672fb`.
2. Enforce the row and document checks on contextual and direct paths.
   Verify both modes, Neo4j, reader ZIP and offline images before release.
3. Freeze code before collecting a separately authored 30-36 case pack
   with three or four synthetic originals, a stamped scan and a continuation.
   Record one run per mode. Keep prior scores and disputed labels intact.
   Require all negatives and clarifications, zero extra links and at least
   90% E5 support for review consideration. Any missed requirement fails
   handoff. A human decision on contested labels is still required.

## Card 6d (R50–R54)

1. Pin the PR #4 base. Freeze the requirement, three-manual public
   development inventory, ordered part truth and negative cases.
2. Test independent target planning and bounded recall before integrating
   row and caption witnesses. Retain the existing security boundaries.
3. Test the constrained selector offline. Use the same public shortlist
   for the deterministic, constrained and hybrid comparison.
4. Freeze the candidate. Run the [public procedure](card6d.md), record
   misses and stop. A future independent evaluator must validate the exact
   frozen structural contract and pins before spending a reservation.
