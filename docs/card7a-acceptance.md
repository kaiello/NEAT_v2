# Card 7A · Local integration receipt

**Disposition — measured misses, keep draft.** The Python-only selector
injection works. Public development evidence favors printed references for
candidate recall. The expanded selector still missed three supports after
retrieval. No merge, release or change of production selection is warranted.

## Source and provenance

The base is the published Card 6d commit `c6c59cd9625159cec491b80b9c715cda3aaa6935`
on `review/card6d-evidence`. The working branch is `research/card7a-integrated`.
The owner's source-only diff was validated separately at 163,708 bytes and
SHA-256 `7076f13041705838c3fcd6fb450b8cc310a9b29effce628aacc1559eadb12827`.
Both the original and local reconstruction
`1eefa4e084a8f20194d07dca53b2b47eadcb1b82` have tree
`c2943d8d385767a4bddeddcff88a3c28410036ca`.
The tests below ran on the reconstruction line before the changes were
replayed onto the published base. Git tree IDs matched at all five steps.
The patch excludes the reconstruction. This log is the documentation successor.

| Checkpoint | Tested history | Published-parent replay |
| --- | --- | --- |
| Contract and new fixture before implementation | `2b3d722819e2b5097b53d899ec3364808796c443` | `b1b885beaf0596332fa3f1063bc38dc1e6e5aa4a` |
| Runtime boundary and old regression run | `872b0ea1fdbd4cd82fd9a12525db8435c996b4c5` | `472fbc6345f08de26454edcbc5497c1639f515a3` |
| First greenhouse run | `1f3e66ba3a271b05d9f3a9d4a787df47590e0200` | `4944a53a22854d0632c47315f502f6e26b6046b9` |
| Article controls | `78e0655374c39fca3145a26b1fca916fb922eccd` | `c1c46ad3c1f6496015a21a6cba2809828fbc5b41` |
| Final measured code | `77f8bf75d6ffe70554bf99685448ae07b78e146d` | `62505dd02cfbedc790a7a7aa0a8f13d6351f0fcd` |

Final measured code tree `f12085d2a2ac8a4cf369c656957a7f9dc198656e`.
The runtime and legacy tests are byte-identical to those at the boundary
checkpoint. No previous evaluation pack, case or private receipt was used.
The separate PR4 research branch and its 47 visible cases remain unchanged.

## R50–R54 · Observed behavior

The [contract](card7a.md) and [fixture](../tests/card7a_cases.py) precede
the runtime edit. The new optional Python runtime dependency is absent by
default. It is restricted to a local store after authorization at non-exact
v3 selection. No request field, deployed configuration, hosted routing,
package list, graph schema or source-link contract changed. The harness
observed the existing retrieve/decide functions and checked equality with a
separate uninjected call for all 18 questions under both scorers (36/36).

[Experimental retrieval](../tools/select7a.py) uses Card 6d typed targets
and source windows with existing BM25 and optional pinned E5 reciprocal
rank fusion. More than 96 windows blocks experimental selection. The
shortlist is at most eight distinct roots. Expansion lets an explicitly
linked entry receive its destination's vote. Its nominated evidence
remains the entry's own printed source. A caption match needs a full
single-caption witness. Existing Card 6d controls handle other routes.
The injection is trusted test code. Structural checks constrain its output,
while graph, readback and entitlement remain with the reader.

The [comparison](../tools/evaluate7a.py) used three new fictional greenhouse
PDFs, 14 pages, 21 assets, 10 printed redirects and 18 visible questions.
There are nine supports with 21 expected part occurrences. One positive
bypassed ranking through the unchanged whole-key path in every lane.
Recall is all required seeds together on the other eight questions. Selection
is ordered. Completion additionally requires the exact ordered parts,
verified route and original bytes. The two remaining denominators are two
clarifications and seven negatives.

| Final lane | Recall @3 | Recall @8 | Ranked selected | Selected incl. bypass | Complete | Clarified | Withheld | Unsafe responses | Extra links | Reopened |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Incumbent lexical | 6/8 | 7/8 | 4/8 | 5/9 | 5/9 | 1/2 | 7/7 | 1 | 0 | 14 |
| Incumbent E5 | 6/8 | 7/8 | 4/8 | 5/9 | 5/9 | 1/2 | 7/7 | 1 | 0 | 14 |
| Direct BM25 | 6/8 | 7/8 | 5/8 | 6/9 | 6/9 | 2/2 | 7/7 | 0 | 0 | 16 |
| Direct BM25 + E5 | 6/8 | 7/8 | 5/8 | 6/9 | 6/9 | 2/2 | 7/7 | 0 | 0 | 16 |
| Expanded BM25 | 8/8 | 8/8 | 5/8 | 6/9 | 6/9 | 2/2 | 7/7 | 0 | 0 | 16 |
| Expanded BM25 + E5 | 8/8 | 8/8 | 5/8 | 6/9 | 6/9 | 2/2 | 7/7 | 0 | 0 | 16 |

* The incumbent returned incomplete evidence on a requested route. Its
  parts were a subset of the expected evidence, hence one unsafe response
  with zero surplus parts per mode. No method released evidence on a
  negative. Unsupported or incomplete experimental responses with links
  would block the card.
* On both expanded lanes, five of eight recalled positives were selected
  correctly. All six correct selections including the bypass completed.
  The three remaining difficulties involve an introductory sentence with
  an indirect reference, ordered coordination and a definition paraphrase.
  Focus next on typed clause boundaries and qualification checks. Preserve
  whole requests and refuse incomplete evidence.
* Direct and expanded modes share the same decision logic. Expansion
  improved recall by two at three and one at eight, with **no additional
  completed support**. The difference from incumbent includes a different
  checker. E5 showed no incremental completion gain in this small fixture.
  Equal aggregate scores do not identify a shared cause.
* The first nine integration controls passed in both interpreter modes.
  Initially each experimental lane completed 5/9, clarified 1/2, abstained
  7/7 and reopened 12 links with no extras. Initial recall and incumbent
  results matched the final table. Two additional independent controls
  reproduced rejection of indefinite articles and tested missing material
  and wrong destinations. After normalizing the articles, all **11/11**
  integration tests passed normally and under optimization. No expectations
  changed. Both comparison runs returned exit 1, stage done, for misses.
* All 92 final measured link occurrences passed full, range and invalid
  range checks. The uninjected parity calls were also checked separately.
  Each lane had 10 distinct links subject to post-revocation denial with
  stale and generation-updated requests. Limited and outsider source reads,
  anonymous and stale searches, request-side selector injection, malformed
  nominations and mid-score withdrawal were exercised. No unauthorized
  bytes were observed.
* Aggregate observed handler times in milliseconds, lexical then E5, were
  143 and 702 for incumbent, 295 and 562 for direct, and 228 and 583 for
  expanded. Each sum covers 18 observed requests and excludes original
  reopen time. A shared local graph and model caches preclude a deployment
  performance claim. Zero hosted calls or provider tokens.

## Regression evidence and limits

An isolated clean checkout at the boundary checkpoint ran the earlier
unmodified suite. **294 discovered, 291 passed, two errors, one skipped.**
The Windows-only Docling DLL test was skipped on Linux. Both
`test_graph_sample` and `test_selectors` stopped on frozen PDF byte checks
in `tests/relay_gate.py` and `tests/invariants.py`, respectively.
Public CLI smoke passed. The four-matrix wrapper then stopped at Stage
dev before scoring, also at the original-byte check. Do not claim a
135-question result. All 12 text-only generated PDFs matched the pins.
All eight containing raster pages differed. The precise platform cause
is unresolved. Do not change or bypass the pins.

The separate **public** Card 6d loom CLI completed 36/36 in each mode,
including 18/18 supports, 5/5 clarifications, 13/13 abstentions, 57/57
reopens, zero extras and verified revocation. This is local regression
evidence on a shared source tree. The original Windows gate and historical
blind disposition stand independently. Neither these results nor the new
18 friendly cases establish unseen readiness. Do not reopen a spent pack.

## Local commands and native replay

Linux CPython 3.12.14, Docling Parse 4.7.1, Docling Core 2.51.1,
pypdfium2 4.30.0, ReportLab 4.4.9, Pillow 11.3.0, NumPy 2.2.6,
ONNX Runtime 1.23.2, tokenizers 0.21.4, Neo4j driver 6.0.3, Java 21
and standalone Neo4j Community 5.26.12. The existing E5 tokenizer and
ONNX bytes passed the [frozen pins](../neat/rank.py). The Linux shell
enabled `NEAT_GRAPH_TEST=1`, `NEAT_RANK_TEST=1`, `PIP_NO_INDEX=1`,
`AWS_EC2_METADATA_DISABLED=true` and set `NEAT_MODEL_DIR` to the approved
cache. A temporary external Python startup adapter bound only
`neat.local.sandbox` and `neat.connection.local_graph` to the authenticated
loopback server, including for subprocesses. Real Cypher and grant checks
ran with fresh store versions and tickets. The server was shared across
runs. The adapter is excluded from the patch.

```sh
python -B -m unittest discover -s tests -v
python -B -c 'import sys; sys.path.insert(0,"tools"); import check_card6d as c; s={}; c.gate.regression(s); c.regression_floor(s["regression"])'
python -B tools/evaluate6d.py
python -B -m unittest tests.card7a_checks
python -B -O -m unittest tests.card7a_checks
python -B tools/evaluate7a.py --model-dir "$NEAT_MODEL_DIR"
```

**Next native action.** Use the existing Windows Python 3.12 environment
with the original dependency locks, E5, Tesseract and offline Podman
caches described in [Card 6d](card6d.md). From the main checkout with
the published base available, use a fresh linked worktree under its
ignored output directory. Set `$patch` to the verified private patch's
absolute path. Confirm the SHA-256 against the separate handoff first.
These commands run only the public gate followed by local Card 7A checks.

```powershell
$ErrorActionPreference = 'Stop'
$base = 'c6c59cd9625159cec491b80b9c715cda3aaa6935'
$work = 'out/card7a-' + [guid]::NewGuid().ToString('N').Substring(0,12)
git worktree add --detach $work $base
if ($LASTEXITCODE) { throw 'Worktree failed' }
Set-Location -LiteralPath $work
if ((git rev-parse 'HEAD^{tree}') -cne 'c2943d8d385767a4bddeddcff88a3c28410036ca') { throw 'Wrong base' }
git apply --check --index $patch
if ($LASTEXITCODE) { throw 'Patch check failed' }
git am $patch
if ($LASTEXITCODE) { throw 'Patch failed' }
if ((git rev-parse 'HEAD~1^{tree}') -cne 'f12085d2a2ac8a4cf369c656957a7f9dc198656e') { throw 'Code drift' }
$candidate = git rev-parse --verify HEAD
if ($LASTEXITCODE) { throw 'Missing commit' }
python -B tools/check_card6d.py --commit $candidate
if ($LASTEXITCODE) { throw 'Preserve public failure and stop' }
$env:NEAT_MODEL_DIR = (Resolve-Path '../models').Path
python -B -m unittest tests.card7a_checks
if ($LASTEXITCODE) { throw 'Integration checks failed' }
python -B -O -m unittest tests.card7a_checks
if ($LASTEXITCODE) { throw 'Optimized checks failed' }
python -B tools/evaluate7a.py --model-dir $env:NEAT_MODEL_DIR
if ($LASTEXITCODE -eq 1) { Write-Warning 'Measured misses. Keep draft.' }
elseif ($LASTEXITCODE) { throw 'Comparison blocked' }
```

Native Windows, Podman packaging, Lambda artifacts, deployment and an
independent evaluation were not run here. No prior receipts were changed.
Stop at review. No push or merge is part of this card.
