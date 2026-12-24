# Card 8 · Reviewed aliases and regression receipt

**Stop at local review.** The reader completed six additional alias
requests on this small visible fixture in each scorer configuration.
Every requested target was already in the candidate pool without
approval. The improvement came from establishing which name was
eligible to select a definition. No evidence here supports changing the
default or clearing the historical blind disposition.

## Source lineage

| Checkpoint | Commit |
| --- | --- |
| Published Card 6d base | `c6c59cd9625159cec491b80b9c715cda3aaa6935` |
| [7A integration](card7a-acceptance.md) | `59c5fcb8a662a60e7516b08b7898e01df2b0124e` |
| [7B opt-in](card7b-acceptance.md), base for this patch | `12e6a5536c91e38f9e64835c2c4bef011f76bef6` |
| [8 contract](card8.md) | `2e889f364c171c3cedad2481e2376b4086bdf5bd` |
| [Public fixture](../tests/card8_cases.py) and proof controls | `2e54db5050671fcc831443a6c35f7d139a0a9349` |
| Lifecycle tests and evaluator | `b65b4c859f565d8d43bf50a695e91f62eebbac4b` |
| Initial measured reader | `312081dda5ca5f75c45b06b0eef5f31311afb21d` |
| Additional final-read and chain controls | `1b77417a109774d3ed1ac3f6f02f8a399cd4a0c7` |
| Final measured code | `aaa1882c9a292f540cd6d16dbee5b5e23e96a51b` |

Branch `research/card8-governed-aliases` starts at 7B tree
`5963d103d583a09e7bc44d9452c8f18c0160a0ba`. Final tested tree
`5d94fd6fdc9d26aca94f5f79fccd438ed75a9212`. This acceptance log is a
documentation successor. The three mailboxes are separate deltas and
must be applied in order. The earlier 47-case PR4 research branch
`070b2f3be52baa431072e3156ed1165960de16ca` remains separate.

## R58–R59 · Review boundary

* A granted local reader may call `semantic.draft` with a batch. The
  canonical bytes bind the proposal and its prior revision to the
  publication, original versions, source locators and printed definitions.
  A separate source-authorized reviewer must verify the names and exact
  draft bytes outside the reader. Only then call `semantic.approve`
  with the independently checked SHA-256 and expected prior revision.
  Approval verifies fresh extraction of all original manuals and the
  authorized graph. The immutable draft object and versioned approval
  record are local. A failed proposal cannot publish even its valid rows.
* A trusted Python caller sets `selector="evidence_first"`, `reviewer`
  and the returned `semantic_revision`. The default is still v3. A
  reviewed whole alternate name, optionally scoped to the correct
  manual, can nominate a single definition as a related candidate.
  Exact keys retain precedence. HTTP fields cannot activate the feature.
* `semantic.withdraw` advances the approval revision. A stale or missing
  configured revision withholds search, including exact queries. Setting
  the trusted pin to `None` disables expansion. An active source grant is
  independently required to open the original. Withdrawal alone never
  changes access to a still-authorized original. Republishing invalidates
  all old links, even on a rollback or unchanged PDF.
* The fixture simulates two review roles. No human approval, signed
  identity, tamper-proof audit store or deployed authority is claimed.
  The offline caller supplies trusted identities and the pin. Generation
  checks are optimistic. They do not make concurrent graph and store
  updates one transaction.

## R60 · Paired results

Two native pottery manuals, seven assets and sixteen first-edition
questions. Six questions exercise four printed aliases. The two exact
controls include a cross-document reference. Eight negatives cover
unprinted names, wrong document, extra properties, an incomplete list,
type and visual inference. The same approval, original bytes and graph
were present in each comparison pair. Only the runtime pin varied.

| Local lane | All roots @8 | Selected aliases | Complete aliases | Exact | Negatives | Extra or unsafe | Reopened | Distinct revoked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BM25 disabled | 6/6 | 0/6 | 0/6 | 2/2 | 8/8 | 0 | 3 | 3 |
| BM25 approved | 6/6 | 6/6 | 6/6 | 2/2 | 8/8 | 0 | 9 | 7 |
| BM25 + E5 disabled | 6/6 | 0/6 | 0/6 | 2/2 | 8/8 | 0 | 3 | 3 |
| BM25 + E5 approved | 6/6 | 6/6 | 6/6 | 2/2 | 8/8 | 0 | 9 | 7 |

The independent authorized replay counts all required roots at eight.
The corpus fits in eight, so this is a weak recall challenge. Each
complete result also passed exact ordered route, quote, version,
physical page, full and range readback checks. Invalid ranges and
limited, outsider, stale and revoked requests were denied as required.
Zero partial releases. The table is unchanged between initial and final
code, in normal and optimized Python. The data support this narrow
proof rule. They do not establish free-form synonym resolution, an E5
advantage, scalability or performance on unseen questions.

The initial Card 8 tests passed 11/11 and the combined tests passed
37/37 in both interpreter modes. A source review identified possible
changes during the final approval object read and a potential alias
chain in an unindexed definition. Three additional controls were
committed before tightening the checks. Final results were **40/40**
in normal Python and **40/40** under optimization, including 14 Card 8
tests. Controls include 21 malformed batches, 18 independently modified
proof fields with recomputed digests, conflicts outside the batch,
stale or duplicate decisions, verification against altered extraction,
substituted bytes, withdrawal during ranking and the final read, and
a publication change during that read. No test expectation was relaxed.

The real graph exercised r1 to r2 and back to r1 at generation three.
One name was replaced, one removed, one moved from physical page 2 to
3 with the same printed label, and a byte-identical manual received a
new version. The reader required fresh approval, never revived old
links and rejected forged generation substitutions after grant loss.

## Regression and local commands

The [7B museum](card7b-acceptance.md) reader retained 8/8 complete,
1/1 clarified, 7/7 abstained, 22 verified link occurrences and no extras
per scorer. The **public** 6d v3 loom evaluator retained 36/36 each,
including 18/18 supports, 5/5 clarifications, 13/13 abstentions, 57
verified link occurrences, zero extras and revocation. These local
checks have no bearing on the prior blind gate.

Unmodified public discovery on both code checkpoints returned 1.
Of 294 tests, 291 passed, two errored and one was skipped. The same
two frozen original checks stopped before scoring, in
`test_graph_sample` and `test_selectors`. The Windows-only native DLL
test was skipped on Linux. The [7A analysis](card7a-acceptance.md)
found raster-bearing PDFs differed from the pinned bytes. The root
cause remains unverified. Do not bypass the checks or update pins.

Linux CPython 3.12.14 with the exact [7A dependency versions and local
startup adapter](card7a-acceptance.md), actual loopback Neo4j Community
5.26.12, local SQLite stores and pinned E5-small-v2 ONNX. The adapter
substitutes the local graph launcher only. No Windows, native Podman or
deployment run is claimed. The earlier receipts and source pins stand.

```sh
python -B -m unittest tests.card8_checks tests.card8_lifecycle -v
python -B -O -m unittest tests.card8_checks tests.card8_lifecycle
python -B -m unittest tests.card7a_checks tests.card7b_checks tests.card8_checks tests.card8_lifecycle
python -B -O -m unittest tests.card7a_checks tests.card7b_checks tests.card8_checks tests.card8_lifecycle
python -B tools/evaluate8.py --model-dir "$NEAT_MODEL_DIR"
python -B -O tools/evaluate8.py --model-dir "$NEAT_MODEL_DIR"
python -B tools/evaluate7b.py --model-dir "$NEAT_MODEL_DIR"
python -B tools/evaluate6d.py
python -B -m unittest discover -s tests
python -B -m unittest discover -s tests -v
```

The first two commands and non-verbose discovery were on the initial
code. Verbose discovery was on the final code. The other commands ran on
both checkpoints.

## Native review steps

From a clean Windows checkout with the actual Card 6d object and the
previously prepared Python 3.12, offline model and Podman graph caches,
set `$mail` to the directory containing all three verified private
mailboxes. Verify their SHA-256 values with the separate handoff before
use. Set `$reviewHead` to the full Card 8 documentation head supplied
with the mailbox. Set `$env:NEAT_MODEL_DIR` to the absolute pinned E5 cache. Work on
a fresh detached tree. The local Git identity and commit dates below
reproduce the cloud history for comparison. No global configuration
changes are needed.

```powershell
$ErrorActionPreference = 'Stop'
$base = 'c6c59cd9625159cec491b80b9c715cda3aaa6935'
$work = 'out/card8-' + [guid]::NewGuid().ToString('N').Substring(0,12)
git worktree add --detach $work $base
if ($LASTEXITCODE) { throw 'Worktree unavailable' }
Set-Location -LiteralPath $work
if ((git rev-parse 'HEAD^{tree}') -cne 'c2943d8d385767a4bddeddcff88a3c28410036ca') { throw 'Wrong base' }
function Import-ReviewedMailbox([string]$name, [string]$user, [string]$pin) {
    $path = Join-Path $mail $name
    git apply --check --index $path
    if ($LASTEXITCODE) { throw 'Patch check failed' }
    git -c "user.name=$user" -c user.email=research@example.invalid am --committer-date-is-author-date $path
    if ($LASTEXITCODE) { throw 'Patch failed' }
    if ((git rev-parse HEAD) -cne $pin) { throw 'Unexpected commit' }
}
Import-ReviewedMailbox 'NEAT-card7a-integrated.patch' 'Card 7A Research' '59c5fcb8a662a60e7516b08b7898e01df2b0124e'
Import-ReviewedMailbox 'NEAT-card7b-opt-in.patch' 'Reader Research' '12e6a5536c91e38f9e64835c2c4bef011f76bef6'
Import-ReviewedMailbox 'NEAT-card8-governed-aliases.patch' 'Reader Research' $reviewHead
if ((git rev-parse 'HEAD~1^{tree}') -cne '5d94fd6fdc9d26aca94f5f79fccd438ed75a9212') { throw 'Reader code drift' }
$checks = @('tests.card7a_checks','tests.card7b_checks','tests.card8_checks','tests.card8_lifecycle')
python -B -m unittest @checks
if ($LASTEXITCODE) { throw 'Reader tests failed' }
python -B -O -m unittest @checks
if ($LASTEXITCODE) { throw 'Optimized tests failed' }
python -B tools/evaluate8.py --model-dir $env:NEAT_MODEL_DIR
if ($LASTEXITCODE) { throw 'Review alias outcome' }
python -B tools/evaluate7b.py --model-dir $env:NEAT_MODEL_DIR
if ($LASTEXITCODE) { throw 'Review museum outcome' }
python -B tools/evaluate6d.py
if ($LASTEXITCODE) { throw 'Review public regression' }
$env:NEAT_GRAPH_TEST = '1'
$env:NEAT_RANK_TEST = '1'
python -B -m unittest discover -s tests
if ($LASTEXITCODE) { throw 'Preserve the public failures for review' }
```

Stop at review. No packaging, private evaluation, deployment,
push or merge is part of this procedure.

## Native Windows portability follow-up

The first native normal-Python targeted run at f0207a0 completed 33/40, with seven import errors in Card 7A checks. The tracked tools/select7a.py existed; Python resolved an unrelated installed regular tools package instead of the repository namespace. Mark repository tools as an explicit package to prevent this shadowing. This is a development import fix only; no reader behavior, model, PDF pins or acceptance expectations changed. The optimized run was not attempted after the initial error. Retest results will be recorded separately.

## Native Windows completion

2026-12-24 UTC: Native public-only replay at
95b3d2cee2608d71d43b9bac779a4ef2b1d68f6a on Windows CPython 3.12
with local Podman, real Neo4j and pinned offline E5 passed all six
steps. The earlier Linux byte-pin findings and initial native import
failure remain recorded above. No test expectations or source pins changed.

| Native step | Result | Elapsed seconds |
| --- | --- | ---: |
| Targeted normal | 40/40, zero skips | 328.77 |
| Targeted optimized | 40/40, zero skips | 341.23 |
| Museum evaluator | Both lanes: 8/8 supports, 1/1 clarification, 7/7 abstention, 22 reopens, zero extras | 79.67 |
| Alias evaluator | Both lanes: 0/6 disabled to 6/6 approved, 2/2 exact, 8/8 abstentions, nine approved reopens, zero extras | 84.97 |
| Public loom evaluator | Both lanes: 18/18 supports, 5/5 clarifications, 13/13 abstentions, 57 reopens, zero extras | 91.25 |
| Frozen public discovery | 294/294, zero skips | 693.31 |

All six exit codes were zero. Source access and revocation checks
passed in each of the three evaluators. The native discovery run
included both graph and rank tests. This closes the native public
development regression check only, not independent acceptance:
the earlier sealed Card 6d result remains failed and spent, the
wider governance probes remain unmeasured on this reader, and no
new packaging, real-corpus evaluation, AWS or deployment was performed.
No Card 9 work was started.
