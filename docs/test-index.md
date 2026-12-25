# Test index

[Engineering guide](engineering.md) · [Board](board.md) · [Research results](research-index.md) · [Acceptance log](acceptance.md)

## Local checks

Use the [Cloud runbook](cloud.md) for R69. The [verification skill](../.agents/skills/verify/SKILL.md)
covers source identity, offline checks, full replay and exclusions.
For the [four approved synthetic scans](cloud.md#synthetic-scan-decision)
use the locked runtime and `python -B -m unittest tests.scan_checks tests.pdf_checks`.
Repeat with `-O` after `-B`. These seven methods include all 20 unchanged
original hashes and [negative controls](../tests/scan_checks.py).
`python -B -m tools.scan_fixture` separately diagnoses native font
selection. See [regeneration](cloud.md#reproduce-the-scan-checks).
The two affected discovery methods require real graph and E5 setup.

```sh
python -B -m unittest tests.test_invariants.Invariants.test_graph_sample tests.test_invariants.Invariants.test_selectors
```

From the repository root with CPython 3.12, run the engineering tests
without product dependencies. See the [engineering guide](engineering.md)
for the matching CI checks and generated board validation.

```sh
python -B -m unittest tests.engineering_checks
```

For the reader, use the [offline setup](../README.md#local-quickstart).
The smoke command starts a disposable local Neo4j instance. For a full
native run follow the [graph and E5 setup](../README.md#optional-comparison-and-complete-suite)
with `NEAT_GRAPH_TEST=1`, `NEAT_RANK_TEST=1` and verified local weights.
Count skips even on exit zero.

```sh
python -B -m neat.demo smoke
python -B -m unittest discover -s tests -v
```

Discovery selects the frozen `test_*.py` suite. Select the engineering,
Cards 7–8 and asset tests explicitly. These are separate measurements.

## Suite map

| Area | Start here | Representative checks |
| --- | --- | --- |
| Original identity, extraction and publication | [Asset contract](asset-contract.md) | [OCR](../tests/test_extract.py), [drafts](../tests/test_draft_manifest.py), [bundles](../tests/test_bundle.py), [store](../tests/test_store.py) |
| Authorization, links and rollback | [Handlers](../neat/handlers.py) | [Pilot](../tests/test_pilot.py), [graph](../tests/test_graph.py), [bundle access](../tests/test_bundle_access.py), [semantic access](../tests/test_semantic_access.py) |
| Candidate ranking and path selection | [Retrieval requirements](spec.md#semantic-retrieval) | [Ranking](../tests/test_rank.py), [language](../tests/test_nlp.py), [fusion](../tests/test_fusion.py), [four-corpus evaluation](../tests/relay_gate.py) |
| Original pages and row evidence | [Card 6](spec.md#original-page-navigation) | [Navigation](../tests/test_navigation.py), [continuations](../tests/test_visual_completeness.py), [6b](../tests/test_card6b.py), [6c](../tests/test_card6c.py) |
| Card 6d planning and source checks | [Measurement protocol](card6d.md#measurement-protocol) | [Evidence](../tests/test_evidence6d.py), [loom](../tests/test_card6d_corpus.py), [evaluation](../tests/test_evaluate6d.py), [mocked gate](../tests/test_gate6d.py) |
| Packaging and failure controls | [Local Lambda rehearsal](../README.md#local-lambda-rehearsal) | [Templates](../tests/test_template.py), [semantic package](../tests/test_semantic_template.py), [handoff](../tests/test_handoff.py), [invariants](../tests/test_invariants.py) |
| Experimental reader | [Cards 7–8 replay](card8-acceptance.md#regression-and-local-commands) | [Printed references](../tests/card7a_checks.py), [witnesses](../tests/card7b_checks.py), [aliases](../tests/card8_checks.py), [withdrawal](../tests/card8_lifecycle.py) |
| Asset discovery and readback | [Inventory and preview CLI](card8a.md#how-to-use-the-local-experiment) | [Geometry](../tests/card8a_frame.py), [paper](../tests/card8a_paper.py), [grants](../tests/card8a_guard.py), [registry](../tests/card8a_registry_review.py), [projection](../tests/card8a_projection.py) |
| R01–R04, R07–R08, R10, R17 and R70 format disposition | [Mock receipts and limits](card16-format-review.md#synthetic-evidence) | [Identity, authority, history and replacement controls](../tools/etl/test_disposition.py) |
| R70 synthetic ingest and retrieval | [Focused commands and scope](pr13.md#integration-checks) | [CLI](../tools/etl/test_cli.py), [skill examples](../tools/etl/test_skills.py), [windows](../tools/etl/test_capacity.py), [normalized import](../tools/etl/hybrid/test_atlas.py), [mixed editions](../tools/etl/hybrid/test_mixed.py), [votes and routes](../tools/etl/hybrid/test_r70.py) |
| R70 native compatibility | [Initial failure](pr13.md#r70-native-compatibility-correction) and [corrected 61-test inventory](pr13.md#native-replay) | [Offline runner](../tools/etl/check.py), [two-worker ingest](../tools/etl/test_cli.py), [qualified graph](../tools/etl/hybrid/__main__.py) |
| R70 final E5 transition | [Two-check replay](pr13.md#transition-replay) and [review receipts](pr13.md#candidate-review) | [RuntimeOrder.test_plan_runtime_order_and_disabled_mode](../tools/etl/test_runtime.py), [Slice.test_e5_shards](../tools/etl/test_pipeline.py) |
| R70/R71 operator skills | [Card 15 public controls](card15.md#public-acceptance-controls) | [Examples and negative checks](../tools/indexed/test_skills.py), [synthetic CLI](../tools/indexed/rehearsal.py) |

## Replaying the asset experiment

Start with these synthetic checks in the [prepared environment](card8a-acceptance.md#test-environment-and-replay).
Repeat with `-O` after `-B`. The reader command also requires the graph and local E5.

```sh
python -B -m unittest tests.card8a_paper tests.card8a_support tests.card8a_qualifiers tests.card8a_visibility
python -B -m tools.assets8a synthetic
python -B -m tools.assets8a portable
python -B -m tools.assets8a reader --model-dir "$NEAT_MODEL_DIR"
```

For the complete run, combine [v7 instructions](card8a-paper.md#independent-reproduction)
with the linked earlier modules. Run the [eight POSIX OCR checks](card8a-ocr.md#reproduction)
on Linux and exclude them from the native Windows count. Omit the optional public originals.

The [final receipt](card8a-paper.md#independent-engineering-review-and-final-native-replay)
at `df796f481806f66feda3a38fbc1d7b9393b92fed` records 16/16 native steps,
141 targeted Windows passes per mode and 294/294 normal discovery with
zero skips. The [original Linux replay](card8a-paper.md#linux-replay)
at `0181c98` passed 149 targeted checks per mode including OCR. Its normal
discovery recorded 291 passes, two original-PDF errors and a Windows-only
skip. The reviewer at `df796f4` repeated the 149 targeted checks per mode
and retained those errors. Preserve the original pins.

## Record a result

Record the card, requirement, tested commit and tree, environment, command,
exit, counts, skips, first misses and unexecuted gates. Separate candidate
recall, complete support, surplus links, reopens and denials. Keep raw
inputs and local paths outside Git. Use public synthetic fixtures only.
Never rerun a spent evaluation or launch a hosted comparison from this guide.
