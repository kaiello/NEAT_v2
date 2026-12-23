# Card 6d public evidence review

## Contract and boundaries

R50–R54 aim to locate all and only the evidence a manual reader requests.
Use Windows Python 3.12, the repository dependency locks, retained public
build caches and the existing local Podman machine. No cloud operation,
push, deployment, new service, paid private evaluation or reuse of a
prior operator pack. Keep generated files in ignored local storage.

Use typed inputs, small functions and explicit runtime checks, for example
`require(len(targets) <= 3)`. Test invalid inputs before implementing a
new path. Never teach a selector a fixture sentence or an expected answer.
A new dependency or production integration is outside this card.

## Development sequence

1. Freeze `tests/card6d_cases.py` and its explicit part truth. Check it
   against independent extraction with `python -B -m unittest -v tests.test_card6d_corpus`.
2. Build `neat/plan.py` and `neat/evidence.py` behind the pinned search
   boundary. Retrieve before routing. Keep at most eight seed choices and up
   to three requested targets. Authorize every graph path and recheck
   original bytes. Never infer a diagram's meaning.
3. Exercise `python -B -m unittest -v tests.test_selector6d` offline.
   Only the fixed synthetic public matrix may enter the hosted comparison.
   Each suggestion is reused by the constrained and hybrid methods.
   The maximum is 36 initial requests with no retries.
4. Commit a clean candidate. Build the Lambda reader ZIP and both images,
   verify their contents, run the full unskipped suite with real Neo4j and
   exercise the public CLI. Keep the development gate separate from any
   later unseen-question run.

## Public commands

From the isolated successor worktree under the main checkout's ignored
output folder, with the offline prerequisites listed in [Card 6c](card6c.md)
and no Podman connection override, run the following.

```powershell
$candidate = git rev-parse --verify HEAD
python -B tools/check_card6d.py --commit $candidate
```

The offline public runner uses `python -B tools/evaluate6d.py` for the new
matrix. Results must retain the 234 existing tests with zero skips, at
least 108/135 lexical and 135/135 E5 on the four prior public matrices,
all prior safety controls, at least 90% complete E5 support on the new
matrix, all clarifications and negative abstentions in both modes, no
extra links, verified original reads, denied access and revocation.
A complete support requires the exact ordered seed and evidence set.
Record unsupported or wrong evidence separately. Any miss prevents
full handoff even when the review threshold passes.

## Independent checkpoint

Stop for review after the public measurements. Before independent
authoring, freeze the candidate, structural preflight code and public
receipts. A separate evaluator must provide a new synthetic operator pack
with 3–4 PDFs and 30–36 cases covering all modes, bound to the commit and
public receipt. Run the frozen structural preflight on those exact bytes
before the separate one-shot reservation. A changed pin invalidates the
preflight. An interrupted reservation remains spent. Require every
expectation in both modes for handoff.
