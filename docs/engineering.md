# Engineering traceability

[Board](board.md) · [Roadmap](build-plan.md) · [Research](research-index.md) · [Tests](test-index.md) · [Handoff](../WORKFLOW.md)

## R68 · PR #11 contract

From the Card 8 feature parent after PR #10, let a new engineer trace a
requirement to its code, checks, recorded outcome and remaining gates.
Keep this index independent of the reader's document and evidence graph.
Do not change the reader, test discovery, runtime packages or historical
measurements. Preserve the failed independent retrieval gate even when a
later engineering check passes.

* Use one versioned [TOML manifest](engineering.toml) and a Python 3.12
  standard-library [validator](../tools/engineering.py) with local Git.
  Reject duplicate IDs, wrong types, unknown fields, missing links,
  unreachable records, dependency cycles, invalid file and revision
  references, inconsistent gates and stale generated output.
* A goal owns requirement ranges. Cards reference requirements,
  components reference cards, tests reference components and results
  reference tests and releases. Experiments and decisions cite results.
  Require a full chain for built work. Proposals and deferrals describe
  intent only. List representative checks by requirement group and use
  the linked contracts and test index for individual cases.
* Generate the Markdown board and a deterministic dry-run view from the
  same records. Describe the next human review and list dependencies and
  blockers. Never launch work, infer authorization or mark a release ready.
* Before review, run the [positive and negative controls](../tests/engineering_checks.py)
  in normal and optimized Python, check local documentation links and
  prove byte-stable regeneration. Run a cheap offline subset of unchanged
  tests on every pull request and push. Leave broader acceptance separate.

## Local checks

Use a full checkout, including the measured revisions. Stage new paths
explicitly so Git can verify them. For current [CI](../.github/workflows/engineering.yml)
use `python3.12 -I -B -S tools/verify.py --offline` on a clean commit.
It includes the verifier controls and both validator modes. These original
PR #11 commands still isolate individual checks while editing.

```sh
python3.12 -B -S tools/engineering.py --check
python3.12 -B -S -m unittest tests.engineering_checks
python3.12 -B -S -O -m unittest tests.engineering_checks
python3.12 -B -S -m unittest tests.test_discovery tests.test_facets tests.test_store
```

```mermaid
flowchart LR
  S[Contract and tests] --> M[Engineering TOML]
  M --> V[Check paths, types, history and gates]
  V --> B[Generated board]
  V --> D[Dry-run review list]
  B --> C[Compare bytes in CI]
  C --> H[Human review]
  D --> H
```

1. Edit the manifest. Use globally unique IDs and cite the measured source
   commit on the current history. The receipt may be newer. Test paths
   identify representative tests or evaluation runners. A result with
   status `pending` has no tested commit. Follow an experiment or decision
   through its result for the evidence revision.
2. Run `python -B -S tools/engineering.py --write` and inspect the board
   diff. Commit it with the manifest. Run the checks above and
   `python -B -S tools/engineering.py --ready`. No command contacts a
   service. CI checks local inline Markdown links and heading fragments,
   excluding fenced examples. Remote documentation remains a review task.
3. Review the receipts themselves. Validation proves structure, revision
   reachability and file existence. It cannot certify reported numbers.
   A miss or error blocks its gate. Pending evidence keeps it pending.
   Otherwise the gate is checked for its listed scope. Retain failed
   results and give a new evaluation its own ID.

`implemented` and `experimental` both record existing code. The latter
requires an explicit research path. `needs` records source dependencies,
and `gates` lists separate evidence prerequisites. Only cards in `review`
with built dependencies and checked prerequisites enter the review queue.
Proposed and deferred work stays on hold. Every approval is manual.

The [adoption designation](build-plan.md#card-16b--cross-document-evaluation-and-measured-improvements)
ties all five Lambda prerequisites to the same named release gate and
commit. Keep `[adoption]` empty before a freeze. The synthetic capacity
and edition experiments have their own evidence and cannot clear it.

## Tooling decision

Use repository files, a small Python check and read-only CI. Borrow
the proposal and acceptance boundaries from [OpenSpec](https://github.com/Fission-AI/OpenSpec)
and [Spec Kit](https://github.com/github/spec-kit), dependency readiness
from [Beads](https://github.com/gastownhall/beads), scoped worktrees
from [Kith](https://github.com/connorhriley/kith), and a written handoff
from [Symphony](https://github.com/openai/symphony). These are design
references only. No runtime, format compatibility or copied code is involved.
Defer [Paperclip](https://github.com/paperclipai/paperclip) and
[Agent Orchestrator](https://github.com/OrchestratorInc/agent-orchestrator).
The present queue needs neither a control service nor parallel job management.

## Future delivery gate

Before any continuous delivery work, require independent acceptance,
a reproducible build and rollback rehearsal, the [console review](aws-console-checklist.md)
and explicit owner approval of the exact artifact and target environment.
A future design could promote immutable versions with separate human
approval, health checks and rollback. This workflow has no deployment job.

## R68 local replay

Contract and first controls at `e91453acac7b303138e2974cfde965862c4d84a5`
preceded the tool. The initial import failed as expected. Extra controls
then exposed gaps in receipt identity, path roles, dependencies and
pending work. The following figures use a fresh worktree at
`afcb62413686bca24874e4335b359c3a3d4b2906`, tree
`a3179d1cb686e29b89966462edadda6df9db38d4`, before adding this receipt
to the manifest.

On Linux, CPython 3.12.14 and Git 2.56.1, all four [local commands](#local-checks)
exited zero. The index had 17 cards and 19 results. The engineering suite
passed 23/23 normally and 23/23 with optimization. The unchanged offline
subset passed 22/22. No skips. Both modes reproduced the board byte for
byte with `--write`. In a disposable checkout a stale board blocked both
`--check` and `--ready`. A missing heading and duplicate TOML declaration
each failed validation. All eight negative invocations exited 1.

The YAML command list matched the guide. Hosted CI, independent review
and owner disposition remain pending. No product, graph, model, packaging,
blind evaluation or deployment gate was rerun.

## PR 11 merge

The [PR #11](https://github.com/kaiello/NEAT_v2/pull/11) head
`aaa32d2cd7ea7a3ec223e43ce1aa190a5823e575` passed
[Engineering checks](https://github.com/kaiello/NEAT_v2/actions/runs/51628640379).
It merged into `research/card8-governed-aliases` at
`a753baa77ce398439220dfde581f9cf37294eeae`, 2026-12-24 16:57:50 UTC.
Both trees are `0ee0e57e16239dff487d7000b617475c292e0acf`.
The automated code review summary on that head completed at 16:58:52 UTC
with no findings, after merge. No formal GitHub review submission was
listed. Review11 records this bounded check and disposition. No merge to
main or security review is implied.

[R69](cloud.md) follows up on independent review feedback. The validator
reads the reviewed merge's manifest from Git and compares all 19 completed
results and their test and component rows. It ignores fenced examples
when resolving both headings and links. Add new IDs for new measurements.
The [historical Linux run](card8a-paper.md#linux-replay) was on
`0181c989f533a9a87e4ce28d5af4697af6030b70`. Existing rows referencing
`df796f481806f66feda3a38fbc1d7b9393b92fed` preserve the later
[independent targeted repeat and native replay](card8a-paper.md#independent-engineering-review-and-final-native-replay).
The later report retained the Linux errors. It does not establish another
full Linux discovery run.

## R69 synthetic scan decision

[FrozenRaster](cloud.md#synthetic-scan-decision) records the owner's one
public binary exception. Only the reviewed 36,329-byte synthetic stream
can supply the four raster sheets. The [loader](../neat/scans.py) checks
each input and decoded image. Keep native generation diagnostic and all
20 original SHA-256 checks independent. See the [test index](test-index.md#local-checks).

The manifest preserves the first blocked Cloud gate. CorrectedCloud
requires five passes on one revision containing the corrected runtime.
A later result cannot replace an earlier failure. Before accepting work,
compare the SHA and tree of **each receipt** with the exact candidate,
even if the board shows a checked historical gate. Review the
[thirteen practices](cloud-practices.md) for the separate production
approval boundary.

## R70 planned dependencies

[PR13Lab](pr13.md) remains experimental after the verified feature merge
`ea93d72`. The board preserves the initial Windows failure and records
the corrected CLI separately. [IntegrationReview](pr13.md#candidate-review)
is checked for bounded synthetic engineering through `f05c0ec`. Its two
checks cover the E5 transition on Linux and native Windows. Earlier runs
retain their own revisions. The [adoption proposal](build-plan.md#r70-ingest-roadmap)
still requires an owner decision. The board cannot verify a merge or
grant permission to use a corpus.

Corpus, NLQ and C9 are deferred. Each edge records a prerequisite.
A future independent citation check needs its own truth and evidence.
No synthetic pass establishes it. Preserve the historical blocked Handoff
gate and require a separate owner decision for AWS packaging and deployment.
