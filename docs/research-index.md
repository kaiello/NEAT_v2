# Research and acceptance through Card 8

**Handoff failed.** The public development checks passed. The independent
run missed evidence, clarification and abstention targets. The
one-shot reservation is spent. Keep it closed.

This 2026-12-24 UTC snapshot covers [draft PR #5](https://github.com/kaiello/NEAT_v2/pull/5)
at [c6c59cd9625159cec491b80b9c715cda3aaa6935](https://github.com/kaiello/NEAT_v2/commit/c6c59cd9625159cec491b80b9c715cda3aaa6935),
tree `c2943d8d385767a4bddeddcff88a3c28410036ca`.
[Card history](#card-and-pull-request-history) · [Seven optional experiments](#optional-research-pending-rebase-and-review) ·
[Test suites and commands](test-index.md) · [Release gates](../GOAL.md#gates) · [Build plan](build-plan.md)

## Card 6d results

The [published procedure](card6d.md) and [R50–R54](spec.md#card-6d-planned-evidence-retrieval)
define the gates. The table summarizes later aggregate records for that candidate.
The underlying independent inputs and raw receipts stay outside Git.

| Run | Measured outcome | Decision |
| --- | --- | --- |
| Public local suite | 294/294 tests passed. | Public checks passed. |
| Public loom development set | 36/36 cases on visible, synthetic material. | Friendly regression evidence. |
| Independent synthetic evaluation | Lexical and local E5 each completed 12/21 supports, clarified 3/6 ties and correctly withheld 8/9 unsupported requests. Each recorded one extra link and 23 reopens. Revocation passed. | Failed in both modes. No retry. |

A correct reopen verifies a returned source. It cannot account for a missing
support. The [public review threshold](card6d.md#public-commands) allows some
misses. [Handoff](card6d.md#independent-checkpoint) requires every expectation
in both modes. No hosted comparison score, production performance or
deployment approval follows from these counts. See the separate
[documentation checks](acceptance.md#documentation-checks-at-card-6d).

**Card 8 checkpoint reached.** Cards 7A, 7B and 8 have measured development results in separate draft PRs. Native full regression is pending. Card 9 has no authorization. The [console review](aws-console-checklist.md) and independent operator sign-off remain separate decisions.

## Card and pull request history

Follow the card links to the published measurements and limitations.
Revisions identify the tested code where recorded. Public project splits
and later replays of inspected cases are development evidence. Keep first
results separate from subsequent regressions.

| Card and requirements | Revision | Selected local evidence and remaining gaps |
| --- | --- | --- |
| [0–5 · R01–R12](acceptance.md#commands-and-outcomes) | [6306e62](https://github.com/kaiello/NEAT_v2/commit/6306e62725f270de279fe263e0d70028f4eacd86) | 47/47 with Neo4j and ranking. The expected result ranked in the top three on 2/4 lexical and 4/4 E5 probes. [One historical hosted routing request](acceptance.md#candidate-ranking-and-routing) had separate approval. |
| [5a · R13–R16](acceptance.md#first-result) | [ef35866](https://github.com/kaiello/NEAT_v2/commit/ef35866c31b7315a9e8b57a78e88d404b0b613f6) | 62/62 tests. Stagecraft holdout support was 0/9 baseline, 2/9 expanded lexical and 8/9 with E5. |
| [5b · R17–R20](acceptance.md#frozen-inputs-and-method) | [f13fbfb](https://github.com/kaiello/NEAT_v2/commit/f13fbfb827a1c870b7fca7ee4571478b4f1e2a26) → [6801984](https://github.com/kaiello/NEAT_v2/commit/6801984f4863edefbe86c4f8c0aa5edfdd9d9c9c) | 80/80 then 81/81 across split runs. Lumen E5 development support rose from 8/12 to 11/12. Holdout support stayed 4/10 with only 2/3 correct abstentions. |
| [5c · R21–R24](acceptance.md#card-5c) | [16b2c97](https://github.com/kaiello/NEAT_v2/commit/16b2c977ff46887baedd0cfcf3921c37af2cf9fc) | 108/108 tests. E5 recovered 59/62 supports across three corpora. Relay holdout support missed the 8/9 minimum at 7/9. |
| [5d · R25–R28](acceptance.md#card-5d) | [b784031](https://github.com/kaiello/NEAT_v2/commit/b7840313a30b52cf6a338fc0aafce2c7aff9fab8) | 129/129 tests. E5 completed 83/83 supports, withheld 38/38, clarified 14/14 and reopened 162/162 links. Only Valve was new, with 9/9 holdout supports. |
| [5e · R29–R32](acceptance.md#card-5e-results) | [dc681c7](https://github.com/kaiello/NEAT_v2/commit/dc681c75a135020b6049f07e05854ef24e6b3fb4) | 148/148 tests. Both modes passed 54 probes and 475 generated cases. Neo4j sampled 48 per mode. [Cold ingest](acceptance.md#r32-private-packaging-and-cold-replay) lacked offline inputs. |
| [6 · R33–R41](acceptance.md#card-6-results) | [531fd21](https://github.com/kaiello/NEAT_v2/commit/531fd21bb655652ff225d85b6bf5aa1f27e26d57) | 172/172 on the byte-matched local implementation. On the newest project set both modes scored 23/27, including 9/13 supports. All 224 link occurrences across eight final runs reopened. |
| [6b · R42–R45](acceptance.md#card-6b-review-results) | [1d3e9d6](https://github.com/kaiello/NEAT_v2/commit/1d3e9d60c161bbef3d7d086021e74131d0f66286) → [6a5a04d](https://github.com/kaiello/NEAT_v2/commit/6a5a04d729b772b2169190e532bc1f68df39db7f) | Both modes withheld 60/60 new negatives. [Row wording](acceptance.md#card-6b-review-follow-up) improved from 33/51 at [f3bef39](https://github.com/kaiello/NEAT_v2/commit/f3bef397a15a73527b5b194d51a0cfae09ebecf5) to 51/51 in memory. |
| [6b verification](card6c.md) | [3fce0f6](https://github.com/kaiello/NEAT_v2/commit/3fce0f61b45cfa31fa447ad7701623474a0d5d53) | Windows public gate 205/205 with graph and packages. Each mode scored 30/36 on the separate project set with six extras and 41 reopens. The one-shot run is spent. |
| [6c · R46–R49](acceptance.md#card-6c-development-results) | [96b8203](https://github.com/kaiello/NEAT_v2/commit/96b82036756d913cefd2a533af74b79e55e66e77) → [44074f1](https://github.com/kaiello/NEAT_v2/commit/44074f1a597ebc5495d88499ea46bf5d78399f93) | Both modes reached 34/34 wind tunnel cases and [61/61 review cases](acceptance.md#card-6c-review-regression). CLI checks used a graph double. |
| [6c Windows discovery](acceptance.md#card-6c-windows-discovery) | [2fd4d34](https://github.com/kaiello/NEAT_v2/commit/2fd4d34715c353f89173023eac6945bdf6c3bec5) → [07866c9](https://github.com/kaiello/NEAT_v2/commit/07866c976a3d66a8108e88b6ae4e94fe9ed19b70) | Graph suite failed. Isolating E5 after Docling yielded 119 targeted passes. That intermediate record left the full gate open; the later Windows public run passed 234/234 at PR #4 head. |
| [6d · R50–R54](#card-6d-results) | [5ad0056](https://github.com/kaiello/NEAT_v2/commit/5ad005696e907311d136a02bd58cc79377da2a9e) → [c6c59cd](https://github.com/kaiello/NEAT_v2/commit/c6c59cd9625159cec491b80b9c715cda3aaa6935) | The team froze public expectations before implementation. The independent run failed after public checks passed. |

The later Card 6c Windows gate passed 234/234; the subsequent independent synthetic evaluation (33 questions) missed review in both lanes: 11/24 complete supports and 0/3 clarifications each; lexical withheld 5/6 negatives with eight extra links and 34 reopens; E5 withheld 4/6 with ten extras and 36 reopens. Revocation passed in both lanes. That one-shot reservation is spent. Card 6d's first transferred 35-case pack failed structural preflight and was never scored; the replacement 36-case pack produced the measured Card 6d counts above. Do not mix the rejected pack with the measured denominators.

A separate model supplied the [post-freeze 5e set](acceptance.md#original-page-results).
The first scores were 12/30 lexical and 11/30 E5. The later Card 6 replay
reached 27/30 in each mode.
Keep the [6b diagnostic](acceptance.md#regression-evidence) separate from
the original labels and scores.

**Public review heads at this snapshot** ·
[PR #1](https://github.com/kaiello/NEAT_v2/pull/1) through 5e (`a771ab8`, merged at `fbb3a0f`) ·
[PR #2](https://github.com/kaiello/NEAT_v2/pull/2) Card 6 through revised 6b reader (`6a5a04d`) ·
[PR #3](https://github.com/kaiello/NEAT_v2/pull/3) 6b verifier (`3fce0f6`) ·
[PR #4](https://github.com/kaiello/NEAT_v2/pull/4) 6c (`168275d`) ·
[PR #5](https://github.com/kaiello/NEAT_v2/pull/5) 6d (`c6c59cd`).

## Optional research pending rebase and review

All seven experiments used the same PR #4 base at
[168275d](https://github.com/kaiello/NEAT_v2/commit/168275d8489e04bb3a1ae1f03e2abe89edcea460). They remain unmerged. The IDs below identify isolated
revisions in the aggregate records. Their patches and raw receipts are
outside this checkout. None of these visible development runs tested
Card 6d or established independent acceptance.

| Experiment | Measured on synthetic inputs | Limit or next check |
| --- | --- | --- |
| Lambda contracts · `cc5357b` | 80/80 selected tests with real Neo4j. | Wheel mismatch blocked the full E5 image. No cloud run. |
| Rattle verifier · `3ea5163` | Six Python tests, 192/192 property checks in normal and optimized modes, three AnTT theorems checked. | Rattle bootstrap blocked. No runtime verification. |
| A2UI · `7b334e5` | 17/17 tests and a Lit/jsdom smoke check with an in-memory graph. | No production frontend. |
| Ontology draft · `7be288d` | Real graph and CLI. Complete support 4/13 → 13/13, clarification 0/2 → 2/2, abstention 11/12 → 12/12. Quarantined 29 invalid proposal batches. | Narrow grammar and visible cases. No blind test. |
| Visual page routing · `f1f8943` | TinyCLIP top-three recall 21/24. Guarded links scored 11/24 against 12/24 for caption control. Thirteen tests in normal and optimized modes. | The guarded result trailed the control. No integration. |
| Versioned regression · `9a0dd73` | Six change scenarios on a real graph. Full and range reads 27/27. Denied 52/52 stale and 3/3 revoked requests. | Limited to those six scenarios. |
| Card 7 research · `070b2f3` | Real Neo4j and E5. Complete support 15/25 → 22/25, 4/4 clarifications, 18/18 abstentions, zero extras and 29 targeted tests. | Three supports still missing. Separate from the active cards. |

<details>
<summary>Full experiment commit IDs</summary>

```text
cc5357b222432bd675c83c43e135daba0b4f6648  Lambda contracts
3ea51639e7ea7f5ca0b2ca86b968dd059805a75e  Rattle verifier
7b334e5914fe6c7a58b3497e8d1be79839142c49  A2UI
7be288d1feecc4d88d2227132893346d9debebdb  Ontology draft
f1f8943e9d3ffbbbef295d72f7ff17eb3ecf34dd  Visual page routing
9a0dd73c49e6600f5c90772357d2505602a5edff  Versioned regression
070b2f3be52baa431072e3156ed1165960de16ca  Card 7 research
```

</details>

Use the [receipt template](test-index.md#record-a-result) for new results.
Keep the earlier revision, first score and any blocked steps visible.

## Card 7A–8 development checkpoints

Published as source-only stacked drafts; keep the default unchanged. All are developer-visible benign synthetic cases, with real loopback Neo4j Community 5.26.12 and pinned local E5 through a Linux graph-launcher adapter. No sealed evaluation or deployment.

| Checkpoint | Evidence and disposition |
| --- | --- |
| [7A draft PR #7](https://github.com/kaiello/NEAT_v2/pull/7) ([acceptance](https://github.com/kaiello/NEAT_v2/blob/59c5fcb8a662a60e7516b08b7898e01df2b0124e/docs/card7a-acceptance.md)) | Greenhouse 18 cases: incumbent 5/9 complete, direct/expanded experimental 6/9, 2/2 clarifications, 7/7 abstentions, no unsafe experimental releases. Expanded ranked recall at three 6/8 to 8/8; three supports remain missing. |
| [7B draft PR #8](https://github.com/kaiello/NEAT_v2/pull/8) ([acceptance](https://github.com/kaiello/NEAT_v2/blob/12e6a5536c91e38f9e64835c2c4bef011f76bef6/docs/card7b-acceptance.md)) | Museum 16 cases per lane: 8/8 complete (7 ranked, one exact bypass), 1/1 clarification, 7/7 withheld, 22 verified link occurrences, zero extras. Preserved first 7/8 result before fix. |
| [8 draft PR #9](https://github.com/kaiello/NEAT_v2/pull/9) ([acceptance](https://github.com/kaiello/NEAT_v2/blob/f0207a00e59b4ad8c2846033f1d5d2d502e745f8/docs/card8-acceptance.md)) | Pottery 16 cases per lane: reviewed aliases 0/6 to 6/6 with target recall already 6/6, 2/2 exact and 8/8 negatives, zero extras; nine approved link occurrences reopened each. 40/40 targeted normal and optimized; public 6d loom 36/36 both. Original discovery 291 passed, two frozen PDF byte errors, one Windows-only skip. No native full-suite result claimed here. |

Separate semantic expansion research (exact Card 6d base, head `4c1050819cc762a40c9d1e9e4fdf25f95e7675b0`) used 56 development questions across two domains. Graph was a double; actual extraction, handlers and local E5 ran. Incumbent complete 10/32 both lanes, 0/8 clarifications, 12/16 lexical and 11/16 E5 abstentions, 8/11 extras respectively. Prior draft expansion 24/32 complete, 2/8 clarifications, 14/16 abstentions, six extras each. All 289 returned link occurrences reopened including 31 surplus; no unauthorized PDF bytes observed. 21/24 original controls passed; three early native source-path/alias review failures in the prior adapter remain measured. Five separate additional mapping/withdrawal controls passed, not pooled with 56. These results do not establish that the new integrated Card 8 reader has the same defects; the exact three probes are untested there. Preserve scoped aliases, no transitive equivalence, and independent source-grant vs alias-approval withdrawal. Research patch and synthetic evidence archive remain private, not committed here.

**Decision:** engineering checkpoints complete for review; the native public regression subsequently passed 294/294 with zero skips. Independent acceptance remains open. Remaining gaps: wider vocabulary and qualified-reference requests; shared-name clarification, selective withdrawal and same-edition build replacement. Do not rerun a spent blind set or proceed to Card 9 until separately authorized.

## Native Windows completion

2026-12-24 UTC, tested commit 95b3d2cee2608d71d43b9bac779a4ef2b1d68f6a: 40/40 targeted tests in normal and optimized modes, museum 16/16, governed aliases 16/16 and public loom 36/36 in both lexical and E5 lanes, zero extra links. All three evaluators checked authorization and revocation. Full public discovery: 294/294 with zero skips. The earlier Linux and first Windows failures remain historical findings. See the [Card 8 native completion receipt](https://github.com/kaiello/NEAT_v2/blob/research/card8-governed-aliases/docs/card8-acceptance.md#native-windows-completion). Synthetic development only; no independent evaluation, packaging, AWS deployment or Card 9.

## Card 8A asset inventory and portable registry

[Draft PR #10](https://github.com/kaiello/NEAT_v2/pull/10) stacks on #9.
[Specification and architecture](https://github.com/kaiello/NEAT_v2/blob/research/card8a-asset-inventory/docs/card8a.md),
[acceptance](https://github.com/kaiello/NEAT_v2/blob/research/card8a-asset-inventory/docs/card8a-acceptance.md),
[portable package contract](https://github.com/kaiello/NEAT_v2/blob/research/card8a-asset-inventory/docs/card8a-portable.md),
[catalog](https://github.com/kaiello/NEAT_v2/blob/research/card8a-asset-inventory/docs/card8a-catalog.md)
and [OCR comparison](https://github.com/kaiello/NEAT_v2/blob/research/card8a-asset-inventory/docs/card8a-ocr.md).

Tested source 10a7cc70766249a69bb436909ab925f9d5fbfa24; tested
documentation handoff a26443b031885e9f8c16ca8513045c2c5901e3bb.
Synthetic: 22/22 named assets, 19/19 original pages, 18/18 eligible crops
and four expected page fallbacks. Public NASA two-edition anchor: 2/2
graph projection readbacks, 8/8 wrong lookups denied, verified IoU
.9976/.9977; not exhaustive handbook ingestion. Mixed OCR 2/3 native vs
3/3 OCRmyPDF phrases, 9/9 page maps. Portable registry simulated two
immutable versions and rejected promotion preserved the active release;
OpenMetadata fake transport only. Linux 50/50 focused and 40/40 prior
checks passed in both modes. Native Windows 42/42 new and 40/40 prior
targeted tests plus all synthetic/reader/portable CLIs passed in both modes.
Unchanged full native discovery 294/294, zero skips. Earlier Linux
digest failures and first public misses remain documented. No independent
acceptance, public corpus-wide coverage, client data, actual cloud
deployment or Card 9 work.
