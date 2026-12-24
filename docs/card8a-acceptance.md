# Card 8A · Development receipt

See the [PR #10 repair and independent re-review steps](card8a-review.md)
for profile v4. The measurements below retain their original revisions.

**Decision** · The bounded inventory, reviewed original previews, disposable
graph and local export passed the focused development checks. Keep release
review open. Two existing Linux checks stop on frozen PDF digests and one
is Windows-only. Prior blind results and the default page-only reader stand.
No new sealed evaluation, deployment, API inference, client data or merge.

| Checkpoint | Git object |
| --- | --- |
| PR #9 verified base | `4adbe8917d16185a0ee25872b7976c9a5b8e64a7` |
| Base tree | `6f673a4979ce470427c4830aea3f43680189dc97` |
| [Contract and diagram](card8a.md) first | `ebd0e814b2f2a22cc465a7b6b918d73edcc7de9b` |
| [Synthetic controls](../tests/card8a_fixture.py) including final lettering | `6a52824704b88013dc2dd675ab6120f2ba6c2eb7` |
| [Public page and geometry pins](../tests/card8a_public.py) before scoring | `58ab64b7b741917641eb95809e106300ebd26fe1` |
| First guarded checkpoint | `c426e18c1179590144ee8099c78a3a00c6adc67e` |
| Final tested source | `10a7cc70766249a69bb436909ab925f9d5fbfa24` |
| Tested tree | `c2ee70f785fb9df06147d55d70876be4150b7284` |

The handoff adds documentation only after the tested source. All counts
below are visible development checks, including repeated measurements
after inspecting misses. The synthetic truth predates implementation and
uses independently specified coordinates. An additional reviewer checked
the public boxes on separately rendered Poppler pages. Neither set
measures performance on unseen material.

## R61, R62 and R66 · Inventory and rendering

Each named asset must match kind, physical page, name and continuation.
Precision is matched / discovered. Recall is matched / expected. Count
literal captions and labels separately. Compare proposed boxes to the frozen
annotations with intersection over union (IoU). Verify the approved PNG
against the source render through an independent right-angle transform.
This tests pixel equality at the **proposed** coordinates. The separate
0.90 IoU gate measures agreement with the annotated extent.

| Final normal run | Precision | Recall | Caption / label | Eligible crops verified | Full pages checked | Whole-page fallback | Min / mean IoU | Inventory / verification ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Synthetic r1 | 11/11 | 11/11 | 11/11 each | 9/9 | 9/9 | 2 | .9836 / .9982 | 2428 / 1767 |
| Synthetic r2 | 11/11 | 11/11 | 11/11 each | 9/9 | 10/10 | 2 | .9836 / .9982 | 1830 / 1439 |
| NASA Rev 1 | 1/1 | 1/1 | 1/1 each | 1/1 | 1/1 | 0 | .9976 / .9976 | 848 / 745 |
| NASA Rev 2 | 1/1 | 1/1 | 1/1 each | 1/1 | 1/1 | 0 | .9977 / .9977 | 507 / 749 |

Each synthetic edition had ten figure captions, one table caption, one
continuation, eight localized pictures and one localized table. The two
other captions have competing studies or no plate. Both fell back to a
whole page in both editions. Zero extra named assets, false placements,
wrong approved crops or mismatched page renders in the final samples.
Decorations are retained as placements. These are named-asset metrics.
Section hints, unsigned art and full table contents were not graded.
Optimized runs reproduced counts. Timings are single Linux wall-clock
observations excluding process startup, graph and model loading. Shared CPU
load varied. These numbers establish no latency target.

### Keep the misses visible

* Initial profile at `217a787` (r1) and `2b1ab95` (both CLI editions)
  found all 11 names, captions and labels per edition. Seven of nine
  eligible regions passed in each edition. Each had four safe fallbacks,
  including two scan carriers. Minimum and mean IoU were .9836 and .9977
  over the seven placements. All 19 original page PNGs passed.
* At `c426e18` the first public run found both figure names and pages.
  Rev 1 missed the literal caption and region. Rev 2 matched its caption
  but proposed IoU .8588. Neither footer was resolved. Both returned
  verified whole pages. The incomplete comparisons exited 1.
* At `31cc182` four additional layout controls reproduced the issues.
  The R62 test at `c58a218` observed two renders for an approved crop.
  The fix crops the verified first frame. At `ff7a1fc` word boxes,
  typography reconciliation and supported visible bounds recovered
  both synthetic scans and the second public region. The first public
  drawing still had two competing fragments. A new split drawing test
  at `cad4612` failed before the bounded grouping change at `64b6865`.
  No gold boxes, original reader limits or approval thresholds changed.
* Early uncapped runs under concurrent load included a Tesseract 20 s
  timeout in preview setup, a blocked CLI and a generic extraction
  failure in graph setup. The sanitized failures do not all establish
  cause. A mixed-process manifest comparison during edits failed once.
  The frozen runs below use a one-thread cap and unchanged timeouts.
  [R64](card8a-ocr.md) preserves its own first failures.

### Public originals and page coverage

NTRS records for [Rev 1](https://ntrs.nasa.gov/citations/20080008301)
and [Rev 2](https://ntrs.nasa.gov/citations/20170001761) identify public
distribution and public use. File pins were checked separately. Both
full originals were opened directly. Docling Parse requested physical
pages individually. The research envelope is 64 MiB, 1024 original
pages and at most 16 selected pages. Reader admission stays at 3 MiB
and 16 total pages. No excerpt or rebased original was used.

| Selected copy of Figure 2.1-1 | Bytes | Physical / printed | Original SHA-256 |
| --- | --- | --- | --- |
| [NTRS Rev 1](https://ntrs.nasa.gov/api/citations/20080008301/downloads/20080008301.pdf#page=23) | 8,936,698 | 23 of 360 / 5 | `2ebf1107089417d1b31d79e2cfbd7e742194a0647edb18503ad45e87319bf02b` |
| [Langley Rev 2](https://essp.larc.nasa.gov/EVI-5/pdf_files/NASA-SP-2016-6105-Rev2.pdf#page=19) | 4,210,670 | 19 of 356 / 6 | `f464a17e43d0078668be7550dff1045d02b2dbfd962a85b31323137e0a489fb1` |

No equivalence to another Rev 2 copy is assumed. Repeating the private
CLI inventory and approved preview with physical windows 22–24 and
18–20 gave the same anchor IDs and byte-identical region PNGs as the
one-page runs. Only the two anchor pages were scored. Unexamined pages
remain unknown. No interpretation or entitlement claim follows.

## R63–R67 · Reader, graph, mixed OCR and exports

* The [reader smoke](../tools/assets8a/guard.py) used synthetic local
  claims, actual handlers, local storage, a real loopback Neo4j and
  r1 → r2 → r1. Each of lexical and pinned E5 completed 3/3 two-part
  searches and reopened 6/6 evidence links with 6/6 approved regions,
  zero extras. E5 ran three times. Five denial probes passed. Eight
  [reader tests](../tests/card8a_guard.py) include scope, revocation
  during ranking, fetch or render, changed parts, stale generation,
  rollback, missing source access and surplus evidence. This fixed A1
  query checks plumbing and authority. It cannot compare ranking quality.
* The [public graph rehearsal](../tools/assets8a/projection.py) passed
  three synthetic controls first. Both reviewed public locator IDs
  projected, replayed and reopened on the disposable graph. All eight
  wrong subject, edition, ticket and scope requests returned no path.
  This is a metadata projection. No public handbook entered the
  production ingest or reader, and no durable head was promoted.
* [Mixed extraction](card8a-ocr.md) on synthetic r1 scored 2/3 literal
  phrases with existing native/Tesseract and 3/3 on OCRmyPDF. Both found
  all nine labels. All nine pages matched in geometry and rendered RGB
  at 72 dpi. Repeat derivative hashes differed. Each derivative has its
  own verified digest and page map. It cannot serve as original evidence.
* [Catalog](card8a-catalog.md) passed 6/6 typed fake-transport tests.
  Local canonical JSON only. No live OpenMetadata instance, service
  validation, server-side ACLs or lineage registration was exercised.
* [Portable registry](card8a-portable.md) passed 12/12 tests. Two shards,
  two assets, three relations and a 376-byte invocation round-tripped.
  Single-page read fetched the root, pinned original and one shard.
  Checkpointed retry made no writes. Two immutable root versions under
  the same key loaded. A mixed version/digest failed before replacing
  the simulated active pointer. Real S3 VersionIds, conditional writes,
  concurrent promotion and Lambda invocation remain untested.

## Test environment and replay

Linux, CPython 3.12.14, Docling Parse 4.7.1, Core 2.51.1, pypdfium2
4.30.0, Pillow 11.3.0, ReportLab 4.4.9, NumPy 2.2.6, Tesseract 5.5.0,
Ghostscript 10.05.1, OCRmyPDF 16.7.0+dfsg1, Neo4j 5.26.12 with Java 21
and driver 6.0.3, ONNX Runtime 1.23.2 and tokenizers 0.21.4. Local
`intfloat/e5-small-v2` revision `ffb93f3bd4047442299a41ebb6fa998a38507c52`
was verified by the existing scorer. A temporary test adapter supplied
an authenticated standalone loopback graph in place of Podman startup.
The repository's handlers, graph queries, reader checks and tests ran
unchanged. No remote graph endpoint or live catalog was used.

| Explicit test command group | Normal | Optimized |
| --- | --- | --- |
| R61–R67 at tested source | 50/50 in 43.345 s | 50/50 in 27.950 s |
| Existing Card 7A, 7B, 8 and lifecycle at tested source | 40/40 in 13.956 s | 40/40 in 11.682 s |
| Unmodified discovery at `217a7871f1548b35088f536737efc1ddffc1afee` | 291 passed, 2 errors, 1 skip, 194.724 s | Unrun |

Discovery stopped in `test_graph_sample` and `test_selectors` at original
digest comparisons before scoring. The precise cause is unverified.
`test_windows_scoring_after_docling_import` skipped on Linux. No frozen
test, original hash or baseline was regenerated. Repeat discovery on
native Windows and require 294/294. Docling emitted deprecation warnings
about its annotations field. No Windows, Podman, native DLL, offline
image, Lambda, CI, production authorization or independent gate is claimed.

### Offline commands

Use a clean checkout with repository dependencies, local model cache and
a disposable graph. Run serially. Set `PUBLIC` to a private folder with
the exact selected originals named `r1.pdf` and `r2.pdf`. The public
command never downloads them. Set `NEAT_MODEL_DIR` to the pinned pair.
Run the [fixture and unapproved page example](card8a.md#how-to-use-the-local-experiment)
first. Both its inventory and its page preview succeeded. The one-page
and three-page checks used the same inventory and preview commands with
`--scope public --document handbook`, the edition, source SHA-256 as the
immutable version, physical `--pages` selections above, and independently
checked `--review` and `--review-pin` values. No private files are in Git.

```sh
export OMP_THREAD_LIMIT=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export NEAT_GRAPH_TEST=1 NEAT_RANK_TEST=1 PIP_NO_INDEX=1 AWS_EC2_METADATA_DISABLED=true
python -B -m unittest tests.card8a_projection
for OPT in '' '-O'; do
  python -B $OPT -m unittest tests.card8a_checks tests.card8a_guard tests.card8a_catalog tests.card8a_ocr tests.card8a_portable tests.card8a_frame tests.card8a_layout tests.card8a_projection
  python -B $OPT -m tools.assets8a synthetic
  python -B $OPT -m tools.assets8a reader --model-dir "$NEAT_MODEL_DIR"
  python -B $OPT -m tools.assets8a portable
  python -B $OPT -m tools.assets8a public --originals "$PUBLIC" --graph
  python -B $OPT -m unittest tests.card7a_checks tests.card7b_checks tests.card8_checks tests.card8_lifecycle
done
python -B -m unittest discover -s tests -v
```

Check each exit. A comparison exit of 1 records a miss and 2 indicates
a blocked run. Preserve both. Do not project incomplete editions.
The first public measurement used `public --originals "$PUBLIC"` without
the later graph switch. Separate [OCRmyPDF commands](card8a-ocr.md#reproduction)
use new owner-only empty folders outside the checkout on Linux. A repeat
using unchanged OCR code matched the counts and generated distinct
derivative digests again. Windows lacks the POSIX owner checks used here.
Keep that lane on Linux until a Windows ACL check has been reviewed.

### Replay the eleven historical native checks

In a fresh Windows PowerShell session use a clean detached worktree under
the repository's `out` directory. Verify its source tree against the tested
commit above or the documentation-only handoff. Use the existing local
Podman machine and cached image only. If the verified machine is stopped,
start it first. Avoid remote engine overrides and use the original pinned
model folder. The scorer preflight precedes the eleven measured steps.
The public-document commands are separate and optional.

```powershell
$ErrorActionPreference = 'Stop'
if ($env:PYTHONPATH -or $env:CONTAINER_HOST -or $env:CONTAINER_CONNECTION) { throw 'Use a clean session' }
$rows = podman system connection list --format json | ConvertFrom-Json
$chosen = @($rows | Where-Object Default)
$uri = [uri]$chosen[0].URI
if ($chosen.Count -ne 1 -or !$chosen[0].IsMachine -or $uri.Scheme -ne 'ssh' -or !$uri.IsLoopback) { throw 'Local machine required' }
$env:CONTAINER_CONNECTION = $chosen[0].Name
$image = python -B -c 'from neat.local import IMAGE; print(IMAGE)'
if ($LASTEXITCODE) { throw 'Missing image pin' }
podman image exists $image
if ($LASTEXITCODE) { throw 'Missing cached image' }
$env:NEAT_MODEL_DIR = (Resolve-Path -LiteralPath '../models').Path
$env:NEAT_GRAPH_TEST = $env:NEAT_RANK_TEST = '1'
$env:OMP_THREAD_LIMIT = $env:OMP_NUM_THREADS = $env:OPENBLAS_NUM_THREADS = '1'
$env:PIP_NO_INDEX = '1'
$env:AWS_EC2_METADATA_DISABLED = 'true'
function Invoke-NeatAssetCheck {
    python -B @args
    if ($LASTEXITCODE) { throw "Check exited $LASTEXITCODE" }
}
# Scorer preflight, outside the eleven steps
Invoke-NeatAssetCheck -c 'from neat import rank; rank.scorer(rank.model_dir())'
foreach ($mode in 'normal','optimized') {
    $flags = @()
    if ($mode -eq 'optimized') { $flags = @('-O') }
    Invoke-NeatAssetCheck @flags -m unittest tests.card8a_checks tests.card8a_guard tests.card8a_catalog tests.card8a_portable tests.card8a_frame tests.card8a_layout tests.card8a_projection
    Invoke-NeatAssetCheck @flags -m tools.assets8a synthetic
    Invoke-NeatAssetCheck @flags -m tools.assets8a reader --model-dir $env:NEAT_MODEL_DIR
    Invoke-NeatAssetCheck @flags -m tools.assets8a portable
    Invoke-NeatAssetCheck @flags -m unittest tests.card7a_checks tests.card7b_checks tests.card8_checks tests.card8_lifecycle
}
Invoke-NeatAssetCheck -m unittest discover -s tests -v
```

Expect 42 explicit Card 8A tests per mode in this native subset. Combine
with the eight separately reported Linux OCR checks only when both have
run against identical source. Verify discovery count and skipped tests
manually. No package build or download is part of this command sequence.

### Optional public originals

Only for a separately authorized rehearsal, set `$public` to the existing
private folder above. These two calls are outside the eleven native
steps. They process the pinned public anchor pages only.

```powershell
Invoke-NeatAssetCheck -m tools.assets8a public --originals $public --graph
Invoke-NeatAssetCheck -O -m tools.assets8a public --originals $public --graph
```

## Native Windows completion

2026-12-24 UTC. The exact handoff commit
a26443b031885e9f8c16ca8513045c2c5901e3bb passed all eleven native
Windows CPython 3.12 / local Podman steps with the pinned Neo4j image
and offline local E5. Source and fixture pins were unchanged.

| Step | Normal | Optimized |
| --- | --- | --- |
| Card 8A targeted native subset | 42/42 | 42/42 |
| Synthetic inventory CLI | 22/22 names; 19/19 pages; 18/18 crops; four expected fallbacks | Same |
| Reader CLI, each lane | Three searches, 6/6 regions and reopens; five denied probes overall; revocation and rollback passed | Same |
| Portable CLI | Two assets, two pages, three relations; 376-byte pointer; single-page read and validated retry passed | Same |
| Prior Card 7A, 7B, 8 and lifecycle | 40/40 | 40/40 |
| Full unchanged public discovery | 294/294, zero skips (703.06 s wall time) | Not run |

All eleven executed steps exited zero. The targeted native subset excluded
the eight POSIX OCR tests and the public NASA-original CLI lane; their
separate Linux receipts at the tested source above stand. No claims of
Windows OCRmyPDF ACL validation or native NASA reprocessing follow.
All returned synthetic regions were verified from the original bytes.
The original two Linux digest failures are preserved in the earlier receipt;
the native replay passes without changing the frozen tests.

This closes the native public engineering regression only. The independent
acceptance gate is still open, the two public anchor pages were a bounded
development rehearsal, the OpenMetadata transport and publication were
simulated locally, and no new AWS deployment or packaging was performed.
The default reader remains unchanged. Card 9 was not started.

Future registry design review: maintain distinct source, logical document,
immutable snapshot, processing run, extraction, atomic evidence and physical
asset identities, plus a separate active release record. Native transport
is not storage-specific. The promotion guard must compare the activation
generation as well as the pinned package; an old attempt must remain
stale after A-to-B-to-A rollback even if the active package ID matches.
This is a future acceptance case, not a newly tested claim.
