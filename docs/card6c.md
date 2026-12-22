# Card 6c evidence review

Start from [the pinned Card 6b verifier](https://github.com/kaiello/NEAT_v2/commit/3fce0f61b45cfa31fa447ad7701623474a0d5d53).
Its public gate passed 205 tests, including real graph and package checks.
On the separately authored project pack each mode completed 15/18 supports,
clarified 3/5 and abstained 12/13 for 30/36 overall. Each reopened 41 links
with six extras and checked revocation. Equal totals do not identify shared
failures or their cause. Preserve that first result and leave the reservation
and inputs closed.

## Development contract

Freeze [wind tunnel examples](../tests/card6c_cases.py) first. They are
synthetic development data. Run both modes on the same inventory and check
the exact seed set or clarification choices. Never infer hop correctness
from a selector test. Exercise a separate real Valve redirect through
both editions, source reopening and withdrawal of access. Keep the existing
model, OCR, graph schema and retrieval-only contract.

## Review gate

Require [R46–R49](spec.md#card-6c-evidence-selection), including the frozen
public tests, before interpreting a new result. After freezing the candidate
and passing the public checks, ask a separate evaluator to author and seal
a different 3–4 PDF synthetic bundle with 30–36 questions covering all three
modes of response. No sharing private questions, originals or expected keys.
Use a single guarded invocation, once per retrieval mode. Require at least
90% complete E5 support and in both modes all clarifications, all negative
abstentions, zero extra links, real reopens and verified revocation.
Handoff still requires every expectation in both modes. Do not tune on the
new pack or retry a started run. Stop for review even if it passes.

## Before changes

Ran the public example inventory directly through the pinned selector.
Lexical completed 9/12 supports and E5 11/12. Each clarified 1/5 and
withheld 10/17. Both selected multiple records for four single-target
requests, accepted missing qualifiers and returned sources for unsupported
attributes. An explicit two-ID request with "both" failed before retrieval.
These observations precede any graph call. They justify testing shared
English routing and eligibility before considering another encoder.

## Review corrections

The review of [the earlier draft](https://github.com/kaiello/NEAT_v2/commit/4a81cd299d61a5ca3c955c65519cc0b750f6aba5)
consulted the spent Card 6b evaluation. Its suggested patches and
post-inspection scores supply no new independent evidence. Leave that
pack closed. [Public regression cases](../tests/card6c_review.py) cover
caption ties, qualified requests, same-row table evidence and navigation.
Keep the selector changes separate from any local experimental selector.

## Run the public gate

The [candidate code](https://github.com/kaiello/NEAT_v2/commit/07866c976a3d66a8108e88b6ae4e94fe9ed19b70)
is frozen. Use its single documentation successor for this review.
Read [the evidence](acceptance.md#card-6c-windows-discovery) first. This is an
offline application build after one Git fetch. Use regular Windows
PowerShell at the original NEAT_v2 checkout root. Use Python 3.12 with
the [local dependencies](../README.md#local-quickstart), writable Git
metadata and temporary hard-link support. Check that `podman info`
works with the existing default local machine. Leave container connection
overrides unset.

Retain the approved caches in the main checkout's ignored `out/` folder.
The runner validates `models/`, the 33 search wheels in `wheels5c/` and
`review-6801984/out/reader.zip`. It also needs the existing ingest build
layers, pinned Python base and Neo4j Community 5.26.12 image. A missing
layer blocks the offline build. No download fallback is provided.

```powershell
$ErrorActionPreference = 'Stop'
$code = '07866c976a3d66a8108e88b6ae4e94fe9ed19b70'
$origin = git remote get-url origin
if ($LASTEXITCODE -or $origin -cnotin @('https://github.com/kaiello/NEAT_v2.git','https://github.com/kaiello/NEAT_v2')) { throw 'Unexpected repository' }
if ((git rev-parse --show-prefix) -or $LASTEXITCODE) { throw 'Start in the main checkout root' }
git fetch --no-tags --no-recurse-submodules origin refs/heads/review/card6c-evidence
if ($LASTEXITCODE) { throw 'Fetch failed' }
$candidate = git rev-parse --verify FETCH_HEAD
if ($LASTEXITCODE -or $candidate -cnotmatch '^[a-f0-9]{40}$') { throw 'Missing commit' }
$parents = git show -s '--format=%P' $candidate
if ($LASTEXITCODE -or $parents -cne $code) { throw 'Unexpected freeze parent' }
git diff --exit-code --quiet $code $candidate -- . ':(exclude)docs/card6c.md' ':(exclude)docs/acceptance.md'
if ($LASTEXITCODE) { throw 'Candidate changed. Stop for review.' }
$work = 'out/card6c-' + [guid]::NewGuid().ToString('N').Substring(0,12)
git worktree add --detach $work $candidate
if ($LASTEXITCODE) { throw 'Checkout failed' }
Set-Location -LiteralPath $work
python -B tools/check_card6c.py --commit $candidate
if ($LASTEXITCODE) { throw 'Public checks blocked. Keep the checkout and inspect the reported stage.' }
```

[The runner](../tools/check_card6c.py) uses new local tags, verifies the
builds by image ID, exercises packaged handlers with networking disabled,
requires at least 234 tests with no skips, then runs CLI smoke and public
evaluations. It preserves the pilot tags, prior worktrees and historical
reports. A blocked check reports a stage and a bounded exception category.
Return those fields without source files, questions or child logs.
It never needs the earlier evaluation pack. No images are pushed.

If the graph suite exits nonzero, the runner also tries to save
`out/card6c-graph-failure.json` once. Inspect it locally in that new
worktree with `Get-Content -LiteralPath .\out\card6c-graph-failure.json`.
It contains only commit and run IDs, the exit code and recognized public
test method names. A missing file or an empty list cannot rule out a
failure. Never copy raw test output into the PR.

Keep this worktree and its private `out/card6c-public.json`. Require exit
0, `result=public_only` and `stage=done`. If a public attempt stops, keep
that checkout and use a new one after resolving the blocker. To inspect a
public example from the successful worktree, use the following commands.

```powershell
$env:NEAT_MODEL_DIR = (Resolve-Path '../models').Path
$env:NEAT_RANK_TEST = '1'
python -B -m neat.demo query 'Show both V32A and V32B' --corpus valve --semantic
python -B -m unittest -v tests.test_card6c.Selection tests.test_card6c.Review
```

Expect two figure identifiers and three original page links. The local
Python diagnostic option `query.lookup(..., trace={})` records the stage,
inventory size, decision, verified path lengths and response counts.
On the ordinary multi-clause path it also records eligible and selected
counts per clause. The handler accepts no trace flag. A count cannot show
that an individual claim is correct.

## Separate evaluator only

Stop until the public receipt is verified. **Do not reuse the Card 6b
materials.** After that checkpoint, a different evaluator outside reader
development creates a new [handoff pack](asset-contract.md#handoff-pack)
in this worktree's ignored `out/operator6c/`. Keep all originals and
expected answers private. Include independently grounded positives,
negatives and clarifications. The evaluator writes `out/card6c-author.json`
with exactly four string fields.

| Field | Required value |
| --- | --- |
| `commit` | Full tested checkout SHA from the public receipt |
| `public_sha256` | SHA-256 of that receipt |
| `manifest` | SHA-256 of the new pack's manifest.json |
| `cases` | SHA-256 of its cases.json |

Use lowercase hex digests of the exact file bytes. The evaluator supplies
the SHA-256 of the author file separately to the operator. This assumes a
trusted operator and independent transfer of that digest. Keep the same
checkout, reader and locally retained images. After checking both pins
against the evaluator's handoff, run exactly once.

```powershell
$candidate = git rev-parse --verify HEAD
$seal = Read-Host 'Evaluator-provided author file SHA-256'
python -B tools/check_card6c.py --commit $candidate --seal-sha256 $seal
```

The runner checks the prior public result and artifacts, then exclusively
reserves `out/card6c-sealed/` in the main checkout before reading the
cases. This protects linked worktrees of that checkout only. It stores a
start record, each mode's private report and a final summary on completion.
An interrupted reservation is spent. Never delete, reset or retry it.
Exit 2 means blocked, 1 means a completed run with misses and 0 means
both modes passed. The separate `review` flag uses the thresholds above.
Preserve every result. A passing score does not approve release.
