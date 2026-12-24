# Test index through Card 6d

Use this guide with the [research and acceptance history](research-index.md)
at [PR #5 · c6c59cd](https://github.com/kaiello/NEAT_v2/commit/c6c59cd9625159cec491b80b9c715cda3aaa6935).
The [specification](spec.md) defines R01–R54. The [acceptance log](acceptance.md)
records what ran. The commands here use public synthetic material only.

[Suite map](#suite-map) · [Graph and E5](#graph-and-ranking-checks) ·
[Local results and skips](acceptance.md#documentation-checks-at-card-6d) · [Receipt template](#record-a-result)

## Local checks

Start at the repository root with CPython 3.12 and the
[local setup](../README.md#local-quickstart). Use the [host pins](../requirements.txt)
and approved English OCR data. The first command discovers all 32 test
modules. The next three select smaller groups within that same suite.

```sh
python -B -m unittest discover -s tests -v
python -B -m unittest -v tests.test_draft_manifest
python -B -m unittest -v tests.test_card6d_corpus tests.test_evidence6d tests.test_evaluate6d tests.test_gate6d
python -B -m unittest -v tests.test_selector6d tests.test_compare6d
```

The draft tests run the [manifest CLI](../tools/draft_manifest.py) and
re-ingest the results. The last two commands cover all 60 new Card 6d
tests, including simulated runner failures and mocked model transport.
Default discovery can skip integration tests. Check the skip count.

## Suite map

| Area | Source | Test modules |
| --- | --- | --- |
| Ingest, OCR and versioned publication | [core.py](../neat/core.py) · [extract.py](../neat/extract.py) · [store.py](../neat/store.py) | [extract](../tests/test_extract.py) · [store](../tests/test_store.py) · [bundle](../tests/test_bundle.py) · [draft_manifest](../tests/test_draft_manifest.py) |
| Identity, graph, source reads and rollback | [handlers.py](../neat/handlers.py) · [graph.py](../neat/graph.py) · [query.py](../neat/query.py) | [pilot](../tests/test_pilot.py) · [graph](../tests/test_graph.py) · [bundle_access](../tests/test_bundle_access.py) · [semantic_access](../tests/test_semantic_access.py) |
| Lexical retrieval, routing and E5 | [discovery.py](../neat/discovery.py) · [facets.py](../neat/facets.py) · [nlp.py](../neat/nlp.py) · [rank.py](../neat/rank.py) · [router.py](../neat/router.py) | [discovery](../tests/test_discovery.py) · [facets](../tests/test_facets.py) · [nlp](../tests/test_nlp.py) · [rank](../tests/test_rank.py) · [router](../tests/test_router.py) |
| Packages, handoff and generated cases | [template.yaml](../template.yaml) · [template-semantic.yaml](../template-semantic.yaml) · [verify_handoff.py](../tools/verify_handoff.py) · [invariants.py](../tests/invariants.py) | [template](../tests/test_template.py) · [semantic_template](../tests/test_semantic_template.py) · [handoff](../tests/test_handoff.py) · [invariants](../tests/test_invariants.py) |
| Context, fusion and original pages | [intent.py](../neat/intent.py) · [query.py](../neat/query.py) · [navigation rules](spec.md#original-page-navigation) | [context](../tests/test_context.py) · [fusion](../tests/test_fusion.py) · [navigation](../tests/test_navigation.py) · [visual_completeness](../tests/test_visual_completeness.py) · [visual_language](../tests/test_visual_language.py) · [visual_scope](../tests/test_visual_scope.py) |
| 6b and 6c controls | [check_card6b.py](../tools/check_card6b.py) · [check_card6c.py](../tools/check_card6c.py) · [card6c_cases.py](../tests/card6c_cases.py) · [card6c_review.py](../tests/card6c_review.py) | [card6b](../tests/test_card6b.py) · [card6c](../tests/test_card6c.py) · [gate6c](../tests/test_gate6c.py) |
| 6d plan, passage evidence and loom corpus | [plan.py](../neat/plan.py) · [evidence.py](../neat/evidence.py) · [card6d_cases.py](../tests/card6d_cases.py) | [card6d_corpus](../tests/test_card6d_corpus.py) · [evidence6d](../tests/test_evidence6d.py) |
| 6d evaluation and public gate | [evaluate6d.py](../tools/evaluate6d.py) · [project6d.py](../tools/project6d.py) · [check_card6d.py](../tools/check_card6d.py) | [evaluate6d](../tests/test_evaluate6d.py) · [gate6d](../tests/test_gate6d.py) |
| 6d offline comparison controls | [selector6d.py](../tools/selector6d.py) · [compare6d.py](../tools/compare6d.py) | [selector6d](../tests/test_selector6d.py) · [compare6d](../tests/test_compare6d.py) |

## Graph and ranking checks

The [demo CLI](../neat/demo.py) starts a [disposable Neo4j instance](../neat/local.py)
using local Podman and a preloaded image. Smoke exercises ingest, publication,
search, source access, stale links and rollback across two editions.

```sh
python -B -m neat.demo smoke
```

For paired runs, add the [ranking pins](../requirements-rank.txt) and
[verified E5 files](../neat/rank.py). Follow the [PowerShell setup](../README.md#optional-comparison-and-complete-suite)
with both `NEAT_GRAPH_TEST=1` and `NEAT_RANK_TEST=1` for integration discovery.
One native loading check requires Windows. The public evaluation commands
share the [paired harness](../tests/relay_gate.py). The old project holdouts
now serve as regressions.

| Public inventory | Command from the repository root |
| --- | --- |
| [Stagecraft](../neat/fixtures.py) · [cases](../tests/semantic_cases.py) | `python -B -m neat.demo evaluate dev` and `python -B -m neat.demo evaluate holdout` |
| [Lumen](../neat/bench.py) · [cases](../tests/bench_cases.py) | `python -B -m neat.demo bench-eval` |
| [Relay](../neat/relay.py) · [cases](../tests/relay_cases.py) | `python -B -m neat.demo relay-eval` |
| [Valve](../neat/valve.py) · [cases](../tests/valve_cases.py) | `python -B -m neat.demo valve-eval` |

The [Stagecraft](../tests/semantic_gate.py) and [Lumen](../tests/bench_gate.py)
harnesses preserve earlier comparisons. `python -B -m neat.demo compare`
checks four candidate probes only. `python -B -m tests.invariants` uses local E5
and reports 475 generated cases and 60 safety checks. See also the
[54 probes](../tests/paraphrase_cases.py).
Inspect misses and extra links even on exit 0.

## Public gate and release limits

Use the [Card 6d public procedure](card6d.md#public-commands) only on the
clean pinned candidate in a fresh Windows worktree under the main checkout's
ignored output folder. It requires the [offline caches and local engine](card6c.md#run-the-public-gate).
Use the 6d runner for this revision. Earlier [6b](card6b-replay.md#public-checks)
and [6c](card6c.md#run-the-public-gate) instructions apply to their own pins.

* The runner checks the [reader ZIP](../tools/package.py), [two images](../Containerfile)
  and [packaged handlers](../tools/check_packages.py) locally. [Cold replay](../tools/cold_replay.py)
  from an [exported kit](../tools/export_kit.py) is a separate check.
* R54 requires 234 preserved test IDs plus 60 new tests with zero skips.
  Across four matrices the per-split floors total 108/135 lexical and
  135/135 E5, with all clarifications and abstentions and zero extras.
* The [loom matrix](card6d.md#measurement-protocol) has 18 supports, five
  ties and 13 negatives. Measure shortlist recall separately from complete
  ordered evidence and verified reopens. Review requires at least 90% E5
  support. Both modes must clarify every tie, withhold every negative,
  return no extra links and pass readback, access and revocation checks.
* A public result can be `public_only` (exit 0), `misses` (1) or `blocked` (2).
  [Independent handoff failed](research-index.md#card-6d-results). Keep the
  spent evaluation closed. No live inference, cloud action or deployment
  is part of these instructions.

## Record a result

Append a dated entry to the [acceptance log](acceptance.md) and link it from
the [research index](research-index.md). Keep private inputs, raw receipts,
machine paths and access material outside Git. Copy this template.

```text
Date (UTC) and card or experiment / requirement IDs
Base, tested commit and tree / clean state / public PR or isolated revision
Source, tests and public fixture revision / visible, regression or independent
Host, dependency and model versions / real graph, double or skipped
Exact safe commands / local package, CLI or deployment scope / exit and stage
Target and observed counts by mode / failures, skips and checks omitted
Support, clarification, abstention, extras, reopens, denial and revocation
Status per gate (planned, blocked, passed or failed) / reservation state
Public evidence link / unresolved limits and next review decision
```

## Additional Card 7–8 public development suites

These commands apply to the separate [Card 8 development checkpoint](https://github.com/kaiello/NEAT_v2/pull/9), not the Card 6d snapshot. The 40 targeted checks are deliberately selected by module name rather than altering the original frozen 294-test discovery set. No sealed questions or cloud deployment. See the [Card 8 receipt](https://github.com/kaiello/NEAT_v2/blob/f0207a00e59b4ad8c2846033f1d5d2d502e745f8/docs/card8-acceptance.md) for prerequisites and native procedure.

```sh
python -B -m unittest tests.card7a_checks tests.card7b_checks tests.card8_checks tests.card8_lifecycle
python -B -O -m unittest tests.card7a_checks tests.card7b_checks tests.card8_checks tests.card8_lifecycle
python -B tools/evaluate7b.py --model-dir "$NEAT_MODEL_DIR"
python -B tools/evaluate8.py --model-dir "$NEAT_MODEL_DIR"
python -B tools/evaluate6d.py
```

All 40 targeted checks passed on the cloud Linux graph adapter. Native Windows/Podman replay at 95b3d2c subsequently passed 40/40 in each mode, all three public evaluators and 294/294 full public discovery with zero skips. See the [native completion receipt](https://github.com/kaiello/NEAT_v2/blob/research/card8-governed-aliases/docs/card8-acceptance.md#native-windows-completion). The independent final gate remains unpassed and is not part of this development checkpoint.

## Card 8A asset inventory and portable registry

Follow the [Card 8A acceptance and native replay procedure](https://github.com/kaiello/NEAT_v2/blob/research/card8a-asset-inventory/docs/card8a-acceptance.md)
for dependencies, scope, exact source and commands. The 2026-12-24 UTC
native Windows run at a26443b031885e9f8c16ca8513045c2c5901e3bb passed
42/42 native targeted checks and 40/40 prior Card 7-8 checks in each of
normal and optimized Python, plus synthetic, reader and portable CLI
checks in each mode. Full public discovery 294/294, zero skips. The eight
POSIX OCR tests and bounded official NASA-original rehearsal were
measured separately on Linux; no Windows OCR or NASA reprocessing claim.
Use only the stated fixtures and official public originals in an approved
local environment; preserve exact page locators and never regenerate pins.
The independent acceptance requirement remains open.
