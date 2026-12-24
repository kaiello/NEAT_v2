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

## Measurement protocol

The loom fixture froze at `5ad005696e907311d136a02bd58cc79377da2a9e`.
It covers 18 supports, five ties and 13 negatives with 23 gold seeds
and 57 ordered part references. On the original selector, the direct
projection missed five lexical cases and four E5 cases. A preliminary
test omitted physical page numbers and understated both continuation
scores. Only the projection with physical pages is comparable.

For each target the reader scores 256-character windows with 48 characters
of overlap. Table rows carry their own header. A lexical pass prioritizes
named targets and limits encoding to 96 passages per target. Merge
lexical and local E5 leaders across targets to nominate up to eight roots.
Resolve exact names first. Withhold a tie that would be truncated.
Measure whether the nominated roots include every gold seed and whether
their authorized routes reach every gold part. This measures recall before
the decision. Returned evidence is separately checked against ordered part
truth and reopened against the exact original, including byte ranges.
Cold time measures the first handler request after publication. Warm
latencies use the remaining requests. Neither includes graph or model
startup. Keep hosted timings separate.

## Capped development comparison

After the public result, with the same clean candidate, first verify the
mocked controls. The final command consumes the approved comparison slot.
Never repeat it or delete its ledger. No other corpus or input is accepted.

```powershell
python -B -m unittest -v tests.test_selector6d tests.test_compare6d
python -B tools/compare6d.py --commit $candidate --live
```

The operator runner checks the public receipt and pins before making
one request per synthetic question. The same shortlist of authorized
roots and complete evidence routes feeds all methods. Each opaque ID
binds the nominated part and its route. The model may return only a mode
and candidate IDs. The hybrid requires agreement, comparing alternatives
as a set and supports in order. Invalid output earns no credit. The hosted
comparison scores selections only and never issues source links. Report
prompt, cached and completion tokens with the estimated low and high
rates from [DeepSeek pricing](https://api-docs.deepseek.com/quick_start/pricing/).
The exclusive directory in the common ignored output folder retains the
aggregate result and progress receipts. A public result does not authorize
release or independent evaluation.

## Later evaluator procedure

A future evaluator supplies the same four author fields as Card 6c in
`out/card6d-author.json` and a distinct pack in `out/operator6d`.
Use the evaluator's separately transferred file digest. The evaluator
must run `python -B tools/check_card6d.py --commit $candidate --preflight $seal`
at the public commit. It validates the inventory, document bytes, cases,
native or OCR extraction and canonical projection without scoring.
Require the saved preflight receipt. A separately authorized operator
uses `--seal-sha256 $seal` in place of `--preflight $seal`. The same
structural validation runs again before creating the shared
`card6d-sealed` directory. A race, changed pin or missing preflight must
fail closed. Neither step belongs to this public review.
