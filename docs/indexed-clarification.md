# R71 · Explicit clarification in indexed Search

The default reader keeps its current JSON. A trusted integration can opt in
with `Reader(adapter, clarification="v1")`. The Search event cannot enable
this setting. Scope, ticket, ranking and Source access do not change.

On genuine ambiguity Search returns HTTP 200. The complete object has
four fields.

| Field | Value |
| --- | --- |
| `status` | `"ambiguous"` |
| `clarification` | JSON boolean `true` |
| `prompt` | `"Please specify the full identifier or qualified name."` |
| `options` | Ordered array of two or three distinct authorized objects containing only `id` and `kind` |

The identifiers are opaque asset IDs bound to the current build. They
are not evidence IDs or Source credentials. A client can ask for a precise
name and submit a new ordinary search. The prompt is constant and does
not repeat the question or any source metadata. The response contains no
raw keys, locations, evidence, links, paths or ranking information.

Both a complete ambiguous selection and multiple printed destinations
may require clarification. Check every option against the current
projection and authorized path. Never select an arbitrary subset. An
empty, partial or oversized choice set cannot trigger clarification.
A stale grant or inconsistent path withholds the response. The existing
exact, supported, abstained and denied responses retain their shapes.
A transport must forward the explicit field unchanged and keep ranked
candidates separate. It must never infer clarification from a list.

## Eligibility of descriptive choices

A v1 clarification is useful only if the reader can satisfy the request
after the user resolves the ambiguity. Retain each matching description
and its evidence through the same eligibility checks used for a single
named request. Offer the full set only when every choice qualifies.
If even one lacks support, abstain. Never drop it and offer a smaller
set, infer cells from text, interpret figures or disclose evidence in
the question. A failed identity or grant check still withholds access.

An imported table can support whole-table navigation. Its printed rows
alone cannot authorize detail requests, even when several tables match.
For ordinary reviewed tables each alternative must have the exact
header and cell evidence required for named delivery. Keep the default
candidate contract, prefix families and printed branches unchanged.

## Synthetic CLI

Pass `--clarification-v1` to the local indexed command to opt in for
the lifetime of that session. For example, run
`python -B -m tools.indexed --qualified --clarification-v1 --question switch --reopen`.
The outer report contains an empty `reopened` list on clarification.

## Local controls

Exercise the indexed handler, normalized projection and Source with
synthetic inputs. These are public development checks only.

```sh
python -B -m unittest tools.indexed.test_clarification tools.indexed.test_reader tools.indexed.test_normalized tools.indexed.test_grading tools.indexed.test_cli
python -B -O -m unittest tools.indexed.test_clarification tools.indexed.test_reader tools.indexed.test_normalized tools.indexed.test_grading tools.indexed.test_cli
```

## Windows synthetic results

Baseline `70b0062a1950058fd19e5d3edfbc88258dce5989` returned only
`status` and `candidates` on a branching request. The initial six controls
failed on the missing constructor option. A separate CLI control then
failed on the unrecognized switch. The 31 focused checks above passed in
both modes after implementation. The full indexed unit suite passed 66 of
66 in each mode.

```sh
python -B -m unittest discover -s tools/indexed -t .
python -B -O -m unittest discover -s tools/indexed -t .
python -B -m tools.indexed --qualified --clarification-v1 --question switch --question A2 --question '...' --reopen
```

The live CLI used the pinned local E5 cache and a fresh Podman Neo4j
sandbox. It returned two choices without links, one verified lookup
with an original reopening and an abstention. The run used Python
3.12.7, neo4j driver 6.0.3, ONNX Runtime 1.23.2, NumPy 2.2.6,
tokenizers 0.21.4, PDFium bindings 4.30.0, ReportLab 4.4.9,
docling-parse 4.7.1 and PyArrow 17.0.0. The CLI smoke ran in normal
mode only. No hosted CI, private adapter validation or independent
evaluation was run for this change.

## Clarification review and correction

Independent Cloud review rejected `f0f57361fc75bc30192b040568cd271aaab72390`
despite the earlier passing controls. Two qualified tables had the same
printed row and no reviewed cells. Naming either table for a count
correctly abstained. Asking generally returned explicit options because
selection reduced the matches to keys before checking eligibility.

The new [table](../tools/indexed/test_integration.py),
[mixed support](../tools/indexed/test_reader.py) and
[description](../tools/indexed/test_clarification.py) regressions first
reported four failing assertions in both modes at `d12f9ba`.
Revision `09f6bbf1de19a2fc0f062331d56298ae14465c3d` (tree
`ce129fa561bd38d82721b63cb82df4c0d5770d86`) retains the witnesses in
v1. Each detailed alternative passes through the named delivery checks
before it can become an option. The proof stays internal. Legacy readers
continue to return candidates.

Independent synthetic review of this correction passed 69/69 indexed
tests and 39/39 supplemental checks per mode using store and nomination
doubles. It reproduced three prior false clarifications and verified
named abstention, whole-table navigation, four full and range pairs,
limited-reader denials and a supported three-way tie. This review and the
[skills rehearsal](card15.md#public-skills-review-and-clarification)
do not certify the integrated runtime or any private source.

~~~sh
python -B -S -m unittest tools.indexed.test_clarification tools.indexed.test_integration tools.indexed.test_reader
python -B -S -O -m unittest discover -s tools/indexed -t .
~~~
