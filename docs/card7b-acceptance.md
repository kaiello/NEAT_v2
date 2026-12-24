# Card 7B · Opt-in reader review

**Development gate passed. Keep the default unchanged and the branch in draft.**
The results are for 16 visible, self-authored museum questions. They do
not replace the historical blind result or establish generalization.

## Source checkpoints

* `research/card7b-opt-in` starts at the 7A head
  `59c5fcb8a662a60e7516b08b7898e01df2b0124e`, tree
  `b523ad9b2d023003d6fb8b72d0608760bd807490`.
* [Contract](card7b.md) and [fixture](../tests/card7b_cases.py)
  `c816e47918f3ede327c62eacf7665fea3fff74a3` preceded behavior.
  Handler tests and evaluator through
  `58b62e720e9bcdcd468fb3799a3d4b84b3357fd7` preceded the first run
  at `ddc9f5cea53c1d6d99fa8282fe9d1920b9f4d961`.
* Additional framed navigation controls
  `8003587fd51191da620b173c3ce129e8e83dc786` preceded final tested code
  `785fc143ca82aac067e1294d1f25078628def8a7`, tree
  `fe8022244b8182dd9546e92e910386cb81293340`. This receipt is a documentation
  successor. The patch includes only the delta since 7A.

## R55–R57 · What changed

Set `selector="evidence_first"` on a trusted Python `handlers.Runtime`.
The default remains v3. The HTTP contract, environment and deployment
are unchanged. The opt-in path rejects hosted or test selectors, preserves
whole keys and uses the same bounded BM25/optional E5 ranking as the 7A
comparison. Only printed edges transfer votes. Verified support requires
every requested root in the shortlist and a consistent assignment over
the full authorized inventory. The reader reconstructs each route and
its part witnesses after reopening the projection. It independently checks
the graph and current access before returning the original-page links.
A table returns the complete indexed asset, including context. The witness
is the specific header and row supporting the requested detail.

## Observations

The corpus has three new native manuals, 14 physical pages and 22 assets.
The online reader and the separately authorized candidate replay both
used the local graph. The replay counts all requested roots together
and excludes the one exact lookup. All figures below are **per scorer**.
BM25 and BM25 plus pinned E5 yielded the same counts.

| Run | Recall @8 | Ranked selected | Bypass | Complete | Clarified | Abstained | Extra or unsafe | Full and range reopened | Distinct revoked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Initial | 7/7 | 6/7 | 1 | 7/8 | 1/1 | 7/7 | 0 | 19 | 16 |
| Final | 7/7 | 7/7 | 1 | 8/8 | 1/1 | 7/7 | 0 | 22 | 19 |

Initial checks passed 14/14 in normal and optimized Python. The first
evaluation returned 1 for a safe miss. A leading document frame left the
following navigation verb in the qualifier set. All three requested roots
were recalled but the reader withheld the entire list. After adding controls
on a different corpus, the parser bound the document before recognizing
the verb. The original museum and 7A expectations stayed fixed. The final
evaluation returned 0 with zero partial, wrong or unsupported releases,
zero missing parts and successful stale, outsider, limited and revoked
source checks. The explicit integration suites passed 26/26 in both modes
(11 earlier and 15 new). They also exercised an altered proof, a missing
hop, a mid-ranking revocation, truncated ties, invalid model scores,
inferred visual content and unsupported numeric or spatial constraints.

Replaying 7A produced the [same prior outcomes](card7a-acceptance.md)
and expected exit 1. Each incumbent completed 5/9 with one incomplete
route and parity on all 18 questions. Both experimental selectors completed
6/9 with zero unsafe releases per scorer. Do not compare that corpus
directly with the museum score or infer a model advantage.

## Commands and limits

Use the exact Python 3.12 dependency versions, authenticated loopback
Neo4j Community 5.26.12 adapter and local model pins recorded in
[7A](card7a-acceptance.md). Original fixture generation, extraction,
ingestion, search, graph and source handlers ran locally. No remote
services or hosted inference were used for evaluation.

```sh
python -B -m unittest tests.card7b_checks -v
python -B -O -m unittest tests.card7b_checks
python -B tools/evaluate7b.py --model-dir "$NEAT_MODEL_DIR"
python -B -m unittest tests.card7a_checks tests.card7b_checks
python -B -O -m unittest tests.card7a_checks tests.card7b_checks
python -B tools/evaluate7b.py --model-dir "$NEAT_MODEL_DIR"
python -B tools/evaluate7a.py --model-dir "$NEAT_MODEL_DIR"
```

For native public replay, start a fresh detached worktree on the verified
7A tree. Use the existing Windows Python 3.12, offline Podman graph and E5
cache. Set `$patch` to the absolute path of the verified 7B mailbox.
These checks exclude packaging and private evaluation.

```powershell
if ((git rev-parse 'HEAD^{tree}') -cne 'b523ad9b2d023003d6fb8b72d0608760bd807490') { throw 'Wrong base' }
git apply --check --index $patch
if ($LASTEXITCODE) { throw 'Patch check failed' }
git am $patch
if ($LASTEXITCODE) { throw 'Patch failed' }
if ((git rev-parse 'HEAD~1^{tree}') -cne 'fe8022244b8182dd9546e92e910386cb81293340') { throw 'Code drift' }
python -B -m unittest tests.card7a_checks tests.card7b_checks
if ($LASTEXITCODE) { throw 'Reader checks failed' }
python -B -O -m unittest tests.card7a_checks tests.card7b_checks
if ($LASTEXITCODE) { throw 'Optimized checks failed' }
python -B tools/evaluate7b.py --model-dir $env:NEAT_MODEL_DIR
if ($LASTEXITCODE) { throw 'Review reader outcome' }
```

Bounded recall, conservative clause parsing and literal caption and
single-scalar row matching limit coverage. No independent evaluation or
Windows run. The two earlier Linux raster-pin errors and Windows-only
skip remain open. No deployment, push or merge.
