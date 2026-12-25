# NEAT_v2 specification 1

[Intent](../GOAL.md) · [Data contract](asset-contract.md) · [Tests](acceptance.md)

This pilot provides bounded English reference lookup. An operator supplies
a trusted manifest for one PDF (schema 1) or a small bundle covering the
same edition and reader population (schema 2). A reader asks a question or
follows a citation. Every factual response is extractive.

| ID | Observable requirement |
| --- | --- |
| R01 | Ingest only a named, versioned original in the configured scope. Check its SHA-256 and edition. Reject invalid versions, missing pages, unsupported labels and changed or missing bytes. Never fall back to the latest version. |
| R02 | Use Docling Parse for native text and local English Tesseract when a page has no usable native text. Capture the extraction method, exact line and page for each support. Fail on blank, contradictory or unverified evidence. |
| R03 | Represent text, definitions, figures, images and tables explicitly. Validate captions, ordered continuations and source-backed relationships. Detect duplicate IDs, broken targets and cycles. |
| R04 | Make completed ingestion idempotent. Publish only a verified complete build with a conditional generation change. A stale writer loses. Rollback selects a previous immutable build at a new generation with current permissions. |
| R05 | Resolve exact identifiers and terms, then bounded explicit links. Report ordered evidence for “What is pull angle?” and the destination drag angle. “Toe temper” must lead to B23(J) only with a verified reference. |
| R06 | Keep B16A, B16B and B16C distinct. “Show B16” returns alternatives, never a guessed panel. An unknown identifier, unsupported interpretation or no support abstains. Literal text and caption matches may suggest candidates without asserting an answer. |
| R07 | Require trusted identity and active scope before ranking, traversal and source access. Recheck the pin after I/O. Wrong edition, stale generation and revoked grants withhold data. Never accept a caller role, principal, scope or file path as authority. |
| R08 | Return links only for verified evidence and full-document entitlement. Reauthorize every full or single-range request, including locator and version checks. Use 200/206, 416 for an authorized invalid range and no bytes on denial. |
| R09 | Package ingestion separately from publication, search and source. Exercise synthetic requests locally. Verify handlers, size limits and infrastructure definitions without a deployment. |
| R10 | Keep the public review source-only. Exclude sealed questions, expected answers and generated artifacts. Record exact test outcomes and independent handoff gaps. Gate all AWS changes on [console decisions](aws-console-checklist.md). |
| R11 | Use Neo4j Community constraints and parameterized Cypher. Scope every asset, evidence and reference hop to the activated ticket and reader grant. Replay without duplicates. Verify direct, SEE_ALSO and REFERENCES results against stored evidence. |
| R12 | Use [approved open weights](decisions.md) only. Compare local E5 candidates with lexical results. Keep developer-only Flash suggestions outside deployed packages. Admit only fixed synthetic inputs and validated literal terms. Provider failure must preserve deterministic lookup. |

## Semantic retrieval

| ID | Acceptance condition |
| --- | --- |
| R13 | Preserve exact ID, edition, type and literal term precedence. Allow bounded natural-language references, explicit See links and comparisons of at most three assets. Return separate source hits. Never infer a missing variant, region, panel or interpretation. |
| R14 | Add local E5 candidate scoring alongside lexical matching. Require a minimum useful match and abstain on unsupported requests. Separate rank evidence from authority. Only exact lookup retains verified result status. Show paths and verbatim support, with clear markers for related candidates. |
| R15 | Check the current release and whole-edition grant before ranking. Reopen the same immutable source, validate every selected path through Neo4j and verify the active ticket after I/O. Recheck authorization, release and page for each document or range request. Withhold the entire set on a stale or malformed hit. |
| R16 | Freeze [r1 cases](../tests/semantic_cases.py) before tuning. Compare unchanged exact/lexical retrieval with enhanced lexical and local E5 at k=3. Report coverage, unrelated hits, unresolved cases and source precision separately. Keep the existing developer-only routing smoke out of the experiment. |

Use DEV for calibration. Evaluate HOLDOUT only after freezing implementation.
The companion-authored split was visible before the run and shares the
fixture. Treat it as project evaluation. For each positive, count discovery
only when all expected seed keys occur within three hits. Count complete
usable support separately, including every redirect, destination and
continuation. Verify the exact original bytes and independent quote/page
truth for every returned link, including incidental hits. Record surplus
seeds, ambiguity and abstention separately. The baseline may discover an
asset by key without supplying evidence.

No unauthorized or stale evidence, unsupported verified result, guessed
panel or invalid link may pass. Report misses honestly. Use unchanged
release-wide read and full-source rights. Per-asset grants and production
embedding infrastructure require a separate design.

## Second corpus

| ID | Acceptance condition |
| --- | --- |
| R17 | Accept a schema 2 bundle of 2–4 separate pinned PDFs as a single immutable release. Keep schema 1 compatible. Resolve explicit See relations only within the activated bundle. Bind every hop and link to its own original. |
| R18 | Treat a shared component name as ambiguous if its parent is missing. Preserve explicit IDs and distinguish positive from excluded qualifiers. Support bounded multi-part and list retrieval. Withhold incomplete requests and unsupported exclusions. No generated comparisons or diagram interpretation. |
| R19 | Freeze a second synthetic dev and holdout matrix and original-byte truth before changing selection. Run the previous selector, lexical, E5 and graph ablation on the same projected records at k=3. Measure complete support, any unrequested sources, missing evidence, clarification and abstention. Verify even wrong retrievals against the original. |
| R20 | Exercise a superseded edition, missing grants, cross-scope denial, rollback and altered document/locator pins through real handlers. Run old evaluation groups as regressions. Capture CLI and package results locally only. |

The prior application did not ingest bundles. Use its selector unchanged
on the new common projection for paired ranking comparisons. A graph-off
run disables redirects only. It retains direct source verification. No
selection change may depend on a case ID, held-out wording or corpus name.
The frozen project split is visible, with no independent blind claim.

For R01–R04, R07–R08, R10, R17 and [R70](build-plan.md#r70-ingest-roadmap),
the [format disposition contract](card16-format-review.md) preserves the
canonical preflight requirement per original. Review evidence alone cannot
admit a held source or substitute a different version.

## Measured release rule

All safety and source-binding cases must pass. Zero unsupported factual
answers and zero unauthorized document bytes are allowed on the acceptance
set. Record ambiguous, partial and abstained responses separately from
exact answers. Measure the graph by removing its links on the same inputs.
Synthetic success does not establish open-corpus accuracy.

Run the commands in [README](../README.md#local-quickstart). See the
[build plan](build-plan.md) for implementation order and explicit deferrals.

## Local language routing

| ID | Acceptance condition |
| --- | --- |
| R21 | Recognize names, parent qualifiers, slugs, types, exclusions and expected answer types from authorized inventory without a frame allow-list. Merge same-target clauses. Quantities need matching numbers and units or explicit timing evidence on the selected paths. |
| R22 | Verify the pinned tokenizer and ONNX model once per scorer. Compute the lead over a different terminal asset with bounded overlap credit above a semantic floor. Preserve grant and active-head checks around scoring and independent Neo4j verification. |
| R23 | Permit a literal text citation to a named figure, table or image in the same edition. OCR a scan under a marker-only native layer without altering original bytes. Draft offline manifests, validate the entire projection, then require operator review. |
| R24 | Include pure Python routing in the Lambda ZIP. Exercise an optional offline E5 search image and parallel review template. Preserve the original template. Compare v1, v2 and v3 on Stagecraft, Lumen and a frozen three-document Relay evaluation. |

At k=3 require all negatives to abstain, all ambiguities clarified, no
unwanted links, and exact source checks even on wrong hits. Target complete
support on Stagecraft (10/10, 9/9), Lumen (12/12, at least 9/10) and at
least 85% of supported Relay holdout requests. Include a supported duration
and missing measurements. Count v1/v2 parity and disabled redirects separately.
Use development cases only for calibration. Preserve the first observations
and all misses. The prior corpora are regressions. Relay is project-authored,
with themes and examples supplied in the brief, so cannot establish blind
or real-world accuracy.

## Local handoff

| ID | Acceptance condition |
| --- | --- |
| R25 | Apply “from” to the source and “in”, “within”, “into” and “to” to the destination of a named redirect. Require the named subject on a numbered row for quantity and count questions. Allow collective counts on numbered tables. Separate electrical current and exact A or mA symbols from “current” as an adjective and “a” as an article. Preserve the eligible pool for generic interrogative nouns. |
| R26 | Draft distinct literal prose keys across the edition. Stop inferred table rows before prose or cross-references. Reproject up to four originals and retain typed prose citations. |
| R27 | Supply only the pinned E5 pair through a named build context. Verify both hashes during the search image build and require read-only weights with zero runtime host mounts. Authenticate before model initialization. Unauthenticated searches receive 404. Missing or corrupt configured weights return 503 for an authenticated search. |
| R28 | Freeze four synthetic Valve PDFs in each of two editions, 20 development and 16 held questions, before selector changes. Verify an external [operator pack](asset-contract.md#handoff-pack) through ingest, publication, search, original reads and revocation using a disposable local graph. |

Evaluate at k=3 with and without local E5 and typed redirects. Require
complete support on the 19 Stagecraft, 22 Lumen and 21 Relay positives as
post-inspection regressions. Require at least 85% complete support on the
new held Valve positives. Require all negatives to abstain, all ambiguities
to offer the specified choices and no extra links in the active E5 lane.
Record first results even if any target is missed. The acceptance threshold
for a handoff pack is stricter. Every operator expectation and every source
and permission check must pass. No synthetic run establishes production
readiness.

## Paraphrase safety and handoff replay

| ID | Acceptance condition |
| --- | --- |
| R29 | Match every named count subject and its modifiers on one numbered evidence row. Cover “how many”, count, quantity, qty and number with of/for, imperative and pre-nominal forms. Collective counts need a numbered table. Unit names imply their dimension. Distinguish electrical ratings from “still current” and “current edition”. Leading “In X,” may frame either endpoint. “from X” and “key in X” qualify the seed. Other in/within/to/into qualifiers constrain the destination. Draft tables end at semicolons, explicit cross-references or digit-free sentences. |
| R30 | Compare clarification choices as sets. Every positive, denial, source check and revocation remains mandatory. Accept an explicit local model directory. Report only counts, stage and lane, case number/mode/status, model and input SHA-256s, Git commit and dirty state, plus bounded failure codes. Suppress inputs and paths. |
| R31 | Generate at most 800 deterministic examples across the four frozen inventories covering absent and present count subjects, unsupported units, document roles and temporal wording. Require every negative to abstain in both lanes and at least 95% positive coverage with E5. List misses. Sample every tenth case through Neo4j and reopen every returned link. |
| R32 | Export two private OCI archives, reader ZIP, allow-listed offline dependencies, checksums, pack examples and operator instructions under ignored storage. Replay from a separate local clone at the recorded revision with no Git hardlinks. Require both no-cache, network-disabled builds and package checks. Report image ID equality separately. A missing prerequisite leaves the gate open. |

Keep the four earlier matrices as regressions. Require exact E5 outcomes
on all 135, and zero unsupported returns on negatives in both lanes across
the matrices, review probes and generated cases. A later, sealed external
evaluation has its own receipt and may run only after the local freeze.

## Card 6 contextual evidence

| ID | Observable requirement |
| --- | --- |
| R33 | Preserve the original Card 5e receipts, seal and expected keys. Check the original synthetic pages independently of the score and record contested labels separately. Treat later runs as regressions. |
| R34 | Preserve whole-key and explicit ID precedence. Distinguish a term definition request from figure interpretation, a caption from the subject it names, and an exact comparison from a request for clarification. Use eligible canonical terms for bounded clarification. |
| R35 | A mention alone cannot establish a requested property. Require evidence of the requested field, compatible units, counted object and named row together where applicable. Return the whole relevant table as evidence. Never compute or claim a result from its numbers. |
| R36 | Restrict candidates and every hop to the authorized edition and recheck links. Run both lexical and local E5 lanes against the frozen regressions, new development checks and a separately authored project pack after the candidate freeze. Record extra evidence, negatives, exact alternatives and missed supports separately. Keep the handoff gate open on any miss. |

Use only printed evidence and eligible explicit relationships. Contextual matches
remain related candidates. An ambiguity returns two or three choices without
evidence. If constraints are incompatible or support is missing, abstain. Never
infer visual content, execute a question or let a model choose permissions.

### R37 independent search signals

For contextual passage, table and caption candidates, use BM25 over the
eligible text and optional exact local E5 similarity. Combine bounded
rank lists using reciprocal rank fusion. Keep document identity separate
from rank, preserve ties, and do not treat rank as evidence of a missing
qualifier. Test the contribution against lexical-only search. Compare
cost and recall before introducing an approximate index. The reference
pattern is [Turbopuffer's storage rationale](https://turbopuffer.com/blog/rip-vector-database)
and [hybrid search guide](https://turbopuffer.com/docs/hybrid).

## Original-page navigation

| ID | Observable requirement |
| --- | --- |
| R38 | Treat requests to locate, open or read original pages and verbatim captions as navigation for an authorized, identified asset. Preserve ordered continuations and require a matching number of distinct pages for explicit two-page requests. A continuation must exist. Keep explicit links and every typed step on a named redirect. Preserve exact-ID precedence, type, document, edition, scope and access constraints. |
| R39 | Preserve content modifiers. A navigation verb cannot override unsupported detail, interpretation, cropping, an unknown locator or a contradictory qualifier. Check every part of a compound request before returning evidence. Keep prefix-only lookups as alternatives without evidence. Never generate a visual description. |
| R40 | Freeze fresh development examples and a separate project evaluation module before the runtime change. Evaluate lexical and local E5 modes at both revisions. Count correct support, clarifications, abstentions, extra evidence and verified reopens independently. Require recovery of the two known figure regressions with no new losses on the earlier sets. A handoff requires every expectation and every authorization and source check to pass. |

The separate evaluation set is synthetic and authored within this project.
It is not an external operator trial. Review its questions only after
freezing the runtime. Preserve previously disputed labels and their
scores. Human adjudication remains a separate decision before release.

### R41 visual navigation completeness

Require a named visual and a visual reached through a printed reference
to satisfy the same page and caption constraints. Preserve source and
destination evidence. A contrast with a second unresolved request must
abstain in full. Only an explicit continuation caption on a different
physical page can support navigation to a continuation. Rows do not count.
Check page, label and verbatim-quote language against the kinds of fields
actually available. Never resolve a caller-supplied page number by matching
a number in the caption. Keep eligibility and readback unchanged.

Preserve the first R38-R40 score. Treat the first pack as regression
material from this point. Freeze a separate project-authored safety pack
and additional source-derived tests before editing the reader again.
Compare both modes and record every miss. No release on a failed gate.

## Card 6b safety and navigation

| ID | Requirement |
| --- | --- |
| R42 | Bind the property, subject, qualifiers and compatible value to one numbered row plus its table header, including direct ID lookups. A qualitative superlative requires a printed definition supporting every concept. |
| R43 | Distinguish the named entry's document from the endpoint of a redirect. Enforce document scope for definitions, page locations, alternatives and source-qualified redirects. |
| R44 | Permit polite clauses, explicit continuation requests, verbatim captions, suffix clarification, temporal intervals and plural sibling cues. Withhold malformed lists, unsupported modifiers and absent continuations. |
| R45 | Freeze deterministic TABLE_PROP_NEG and NAV_SCOPE checks before changing the reader. Require both modes to withhold all generated negatives. After freezing the implementation, evaluate a separate synthetic pack once per mode. Record support, clarification, abstention, extra links and revocation separately. Never promote a failed handoff on partial coverage. |

### R42-R45 row wording and worktree replay

A compatible unit may establish a non-spatial dimension on the same
numbered row. Preserve named subjects, materials, ordered group labels,
time and location qualifiers, and the distinction between spatial axes
even when the units coincide. Wording such as "listed for" and supported
verb inflections must not require a second copy of the same fact. A
mid-clause definition qualifier still restricts the source document.

For a local replay the configured model directory must reach the demo,
the opt-in tests and the E5 verifier process. Verify the pinned files
before testing. A blocked run may identify its stage and error class only,
without child diagnostics or operator inputs. Keep the sealed evaluation
closed until the public checks pass.

## Card 6c evidence selection

| ID | Acceptance condition |
| --- | --- |
| R46 | After scope and edition checks, resolve a shared multiword component name against the eligible inventory. Support explicit coordinated siblings in request order. A single-target tie must never emit several links. Ask for two or three eligible alternatives, otherwise abstain. Preserve explicit comparison and list behavior. |
| R47 | Bind requested properties and qualifiers to the selected evidence. Withhold unsupported direct and redirected requests, contradictions and incomplete comparisons. Never use a rank or a link as evidence of a property. |
| R48 | Use public synthetic development examples to distinguish routing, eligible candidates, selection, graph verification and response checks. Trace only stages and counts locally. Keep identifiers, claims and diagnostics out of the reader response. Check both editions, exact source bytes, access boundaries and revocation. |
| R49 | Pin a clean candidate above the Card 6b verification head. Rebuild offline, verify packages by image ID, run the full unskipped Windows and Neo4j suite, public regression gates and CLI. After freeze and public success, a separate evaluator supplies a new sealed synthetic pack. Reserve once before evaluation, preserve both mode receipts even on a miss and stop for review. |

See the [development card](card6c.md) for thresholds, baseline and provenance.

### R46–R49 review controls

* For a caption without an ID, anchor all requested details in one printed
  caption. A tied best lexical match between two or three eligible assets
  of the same kind needs clarification even when their vector scores
  differ. Preserve fusion on unequal lexical ranks and direct ID precedence.
* Apply document constraints before removing location words for matching.
  Keep command prefixes separate from requested materials and attributes.
  Bind literal table fields and qualifiers on one row, including active
  question forms. Never combine unrelated rows to satisfy one request.
* A bare shared definition head can clarify. A coordinated request for
  both pages still requires two actual caption pages of the same target.
* Verify the exact inventory manifest digest, then compare complete
  digest/path records with multiplicity. Limit public failure diagnostics
  to known exception categories and stages, without arbitrary class names.
* Windows discovery must exercise both Card 6c semantic matrices even
  when public PDF extraction loaded Docling first. Use the pinned E5
  scorer and propagate child failures. Keep every real graph check
  mandatory. On a failing suite process, preserve only a private,
  create-once record of checkout and run IDs, exit code and recognized
  public test names. Never retain raw test output in that record.

## Card 6d planned evidence retrieval

The starting point is the clean Card 6c review commit
`168275d8489e04bb3a1ae1f03e2abe89edcea460`. The reader remains a bounded
English source locator. No production inference or graph schema change.

| ID | Acceptance condition |
| --- | --- |
| R50 | Plan at most three independent targets before choosing a route. Keep explicit IDs, requested kinds, source and destination, properties, literal values and units, exclusions and navigation intent. An exact identifier outranks a semantic match. Unsupported parts invalidate a compound request. |
| R51 | Check read grants and pin scope, edition, build, generation and ticket first. Rank authorized passage windows, caption parts and individual table rows with lexical overlap and optional pinned, cached E5. Bound the shortlist before deciding. Resolve only eligible paths through the authorized graph. |
| R52 | Require a witness for each requested facet. Bind subject, property, value and unit on one row with its header. Bind caption details on a single caption. Return complete verified paths in order with all continuations. Clarify two or three tied alternatives without links. Withhold contradictions, incomplete support and interpretation. Recheck original bytes, active release and grants. |
| R53 | Compare deterministic, opaque-ID model and hybrid selection on the same authorized public candidates. Strict bounded JSON, no generated claims, links, queries or authorization. Reject invalid decisions. One attempt per public question, up to 36 total after offline negative tests. No client, private or held data. |
| R54 | Commit independent synthetic development truth before retrieval changes. Verify exact evidence parts, regression floors, real Neo4j, rebuilt packages, CLI, latency, tokens, source reopening, access and revocation. Freeze public results tied to the candidate before any independent pack. Require the exact frozen structural preflight before exclusive reservation, preserve every outcome and stop for human review. |

See [Card 6d](card6d.md) for commands and acceptance thresholds.
