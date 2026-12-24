# Cloud verification

## R69 contract

Given only the public feature history, an exact reviewed SHA and the
repository command, a second Cloud task must be able to reconstruct the
synthetic engineering checks. Start PR #12 on
`research/card8-governed-aliases` at `a753baa77ce398439220dfde581f9cf37294eeae`,
tree `0ee0e57e16239dff487d7000b617475c292e0acf`. Work on
`engineering/cloud-first-pr12`. Keep retrieval, entry points, grants,
independent inputs, scoring, thresholds, byte pins and receipts intact.

1. Check the historical result and test bindings and reject fenced
   example headings. Keep the original Linux failure visible. Reproduce
   the PDF mismatch independently and require the unchanged original
   digests on the generated synthetic bytes.
2. Fail closed on missing or changed pins, stale caches, dirty source,
   graph or model absence and unexpected skips. Rebuild with pinned
   Python, hashed wheels, OCR, local Neo4j Community and exact E5.
   Separate cheap offline CI, preparation, real verification and native
   Windows checks. Do not rely on a shared snapshot or prestarted service.
3. Run focused negative and positive controls, then review the exact diff
   before one expensive run per candidate per lane. Exercise the documented
   CLI, real graph, local scorer, access denials, revocation and unchanged
   public discovery. Require exactly 294 discovery methods with only the Windows DLL
   case skipped on Linux. Record commit, tree, pins, environment, exits,
   counts, timings and limitations without local paths or access material.
4. Require separate clean Cloud A and fresh-task B receipts, exact-head
   review and hosted checks before reporting portability. Record synthetic
   performance and deferred measurements. No autonomous maintenance writes,
   publication, merge, paid calls, deployment or new integrations.
   [Independent retrieval](research-index.md#card-6d-results) remains
   blocked. Keep all spent evaluations closed.

## Operator runbook

The [practice matrix](cloud-practices.md) and [local skill](../.agents/skills/verify/SKILL.md)
describe scope and review. Use a **Codex Cloud task** with a fresh
workspace on a saved environment. This run used the Cloud Linux computer. No saved image was
published, shared or verified reusable. No repository connection is needed
if the public revision is available for cloning. See the
[synthetic scan decision](#synthetic-scan-decision) for the one approved
binary fixture and the separate native rendering check.

### Clean rebuild

Use Git with full history in an empty workspace. Shallow, partial,
promisor and alternate-object clones are rejected. The source preflight
checks reachable objects with lazy fetching and transports disabled
before importing local packages. Obtain the reviewed
40-character head and tree independently of the checkout. Set `SHA` to
that commit. Save stdout at a new path outside the checkout.

```sh
git clone https://github.com/kaiello/NEAT_v2.git neat
cd neat
git switch --detach "$SHA"
git rev-parse HEAD HEAD^{tree}
python3 -I -B -S tools/verify.py --expect "$SHA" > ../receipt.json
```

Check every exit before continuing. For an unpublished candidate, apply
only the reviewed mailbox on the exact parent. Inspect the one permitted
binary against the [scan decision](#synthetic-scan-decision). Compare the
resulting SHA **and** tree before execution. Use a disposable clone with
no personal configuration. Reproduce the neutral commits with
`git -c user.name="Reader Research" -c user.email=research@example.invalid am --committer-date-is-author-date ../changes.mbox`.
Never accept a cherry-pick with a different identity as the tested head.

* **Host profile.** Linux amd64, Debian 13, CPython 3.12.14 with venv
  and bundled pip 25.0.1, Tesseract 5.5.0 and the
  [pinned English data](../neat/extract.py) at the Debian default,
  local Docker with loopback port publishing. The observed server was
  29.9.2. Podman was absent. No privileged mode, mounted sources,
  persistent database or external graph. Other platforms have their own
  [native prerequisites](../README.md#local-quickstart).
* **Bootstrap.** Use the [Linux lock](../requirements-cloud.txt) including
  the [reader hashes](../requirements-reader.txt), 56 binary wheels in
  all. pip downloads from PyPI, checks hashes and installs with no index
  into a new venv. Verify both [E5 pins](../neat/rank.py) at revision
  `ffb93f3bd4047442299a41ebb6fa998a38507c52`. The historical prepare
  URL ending in `onnx/model.onnx` returned HTTP 404. At that revision
  `model.onnx` at the root matched the same 133093468 bytes and SHA-256.
  R69 fetches the two root files only, using the original verifier.
* **Network.** Tested the public clone on github.com, wheels from
  pypi.org and files.pythonhosted.org, models via huggingface.co and
  its us.aws.cdn.hf.co redirect, and the pinned image via Docker Hub.
  Reachability can vary by environment. Setup uses the
  existing HTTPS proxy where configured. No account access, tokens,
  signed links or personal settings are required. The runtime uses
  offline pip, local files and local Docker. It does not enforce
  system-wide network isolation.
* **Graph.** Use a fresh client home and the local Docker socket
  `unix:///var/run/docker.sock`. Verify the [pinned image](../neat/local.py)
  and its linux/amd64 configuration ID
  `sha256:6e47503356fe6b0e8f3ba48afc714ed95475d0c32ac97c62b30737af2e8846bd`.
  The Community 5.26.12 version probe runs with networking disabled.
  Each live graph uses `NEAT_LOCAL_ENGINE=docker`, `--pull=never`,
  a random one-use password, loopback Bolt, HTTP off and usage reporting
  disabled. A focused probe confirmed the setting. Docker's internal
  network failed to publish the loopback port here. **Graph egress is
  unverified.** Native checks force Podman with a local machine connection
  on Windows. Do not select a remote daemon.
* **Cleanup.** A disposable container has a random name and an owner
  label. Each context checks its own removal. On a child timeout the
  verifier stops its process group and checks for containers owned by
  that run. After a hard interruption, inspect `neat-test-` names and
  `neat.run` labels on the isolated task daemon. Confirm the exact ID
  and ownership before cleanup. Never prune shared storage.

### Prepared tasks

For optional preparation choose a **new absolute directory** outside Git
and set `CACHE` to that path. Run the first command in the preparing task.
The second requires the prepared files and image already present.

```sh
python3 -I -B -S tools/verify.py --expect "$SHA" --prepare --cache "$CACHE"
python3 -I -B -S tools/verify.py --expect "$SHA" --cache "$CACHE"
```

Preparation keeps only public wheels, verified weights and a cache key,
plus the local Docker image. Reuse checks the key over locks, runtime
pins, the fixture and verifier source. Setup validates inventories, hashes,
installed distributions and image ID before writing the marker. Reuse
rebuilds the venv and
starts fresh containers. A changed pin, incomplete inventory, missing
image or mismatched digest blocks reuse. Rebuild in new scratch.
A matching cache key never substitutes for a receipt on the new SHA.

Saving configuration, publishing prepared files and sharing access are
[separate operations](https://learn.chatgpt.com/docs/environments/cloud-environments#reuse-and-update-saved-state).
A source refresh can leave older cache files and may skip setup. Do not
assume Docker storage, processes or files transfer to a new task.
Where publishing is unavailable or unapproved, use the clean command in
each fresh task. A pinned pull may reuse verified daemon layers. Record
that separately from empty wheel and model caches.

```mermaid
flowchart TD
  H[Reviewed head and tree] --> O[Offline CI checks]
  O --> D[Download and verify pinned inputs]
  O --> W[Validate optional local cache]
  D --> V[Fresh venv and Docker image check]
  W --> V
  V --> R[Local synthetic runtime and fresh Neo4j]
  R --> J[Exit and receipt for this SHA]
  H -.-> B[Separate task B clean rebuild]
  B -.-> C[Human comparison and review]
  J -.-> C
  D -.-> P[Optional future publish with approval]
```

Solid arrows show implemented steps. Dotted arrows identify separately
coordinated evidence or proposed operations. There is no deployment path.

## Focused checks

[PR #11](engineering.md#pr-11-merge) supplied the baseline. The R69
contract at `166ebd6` preceded implementation. New controls against
the prior validator exposed 18 failing subcases across historical path
and result changes and fenced anchors. The cache and engine controls
first failed on absent implementations. The first isolated pip attempt
discarded the platform HTTPS proxy and could not reach PyPI. Retaining
the download route during setup resolved that failure.

On Cloud Linux at `5a4f5514d6a568962c35fb6e29820f15d05592e7`, tree
`8646a4d7b3db0db6e0c3a63b8b49cf1b4f6fd145`, with the locked packages
and host profile above, in a clean clone with one OpenBLAS thread and
`OMP_THREAD_LIMIT=1`:

* `NEAT_LOCAL_ENGINE=docker python -B -m tools.cloud_benchmark` exited 0.
  For Stage r1, “Show B23(J)” takes the default exact-key route without
  E5. The first Search after publication took 429980 µs. Twenty sequential
  warm searches measured p50 16787 µs, p95 30516 µs and 51.97 searches/s.
  The Python process peaked at 156228 KiB RSS including ingestion and
  checks, excluding the graph JVM and child processes. Timings exclude
  graph setup, publication and all 42 successful full Source reads.
  The median uses whole microseconds, p95 uses nearest rank. This
  single synthetic sample sets no target. See [Cloud A](#cloud-a) for subsequent hosted job times.
* `python -B -m unittest tests.pdf_checks` exited 1. Of 20 generated
  originals, the 12 text-only files matched and all eight containing
  raster text failed. Both editions of Stage, atlas, diagrams and
  schematics disagreed with [the original pins](../tests/relay_gate.py).
  Stage r1 expected `dba1b67b79a2e8e3` and obtained `bc6a78485928511e`
  (SHA-256 prefixes). No pin or generation code changed.

Earlier scratch probes on the same generators found identical bytes across
three time zones and 84 matching streams under zlib 1.3.1 and 1.3.2.
PDFium 6462 used a fallback for Helvetica. Mapping to Liberation Sans or
Nimbus Sans changed all eight raster PDFs and matched none. [Windows font
selection](https://pdfium.googlesource.com/pdfium/+/refs/heads/chromium/6462/core/fxge/win32/cwin32_platform.cpp#48)
resolved Helvetica to Arial in the separate native investigation.
Disabling system fonts on Windows selected Chrom Sans OTF and reproduced
the Linux result of 12/20 plus the Linux RGB digest prefixes on all
four sheets. See the [decision and reproduction steps](#synthetic-scan-decision).

## Preparation receipt

At `011bfad5a81125ea60f9dafd522c44598a64e06b`, tree
`648ae67a457c85785b3c34f77b8700fe7549124a`, both the offline command
and the first [prepared task command](#prepared-tasks) exited 0. The
board matched. Controls passed 34/34 per mode and the offline subset
passed 22/22 without skips. Setup took 74.391 seconds with new wheel
and model directories and the pinned image already present in Docker.
A wrong SHA and a stale cache both exited 2. This evidence covers
preparation only. See the separate [corrected runtime results](#corrected-engineering-acceptance).

## Acceptance

Run `python3 -I -B -S tools/verify.py --offline` for the board,
54 engineering, verifier, inventory and evidence controls in each
Python mode, then 22
unchanged offline reader checks. CI uses the checkout SHA, which can
represent a test merge. No dependency install or graph in this lane.

Full mode adds eight engine controls, `python -B -m neat.demo smoke`,
benchmark, six scan controls, original-byte test and 149 explicit synthetic tests including
POSIX OCR per mode, and the synthetic, portable and real reader
[asset commands](test-index.md#replaying-the-asset-experiment) per mode.
Finally run normal discovery with `NEAT_GRAPH_TEST=1` and
`NEAT_RANK_TEST=1`. The verifier uses unittest's CLI loader with a
[counting runner](../tools/cloud_suite.py). Reconcile outcomes for
distinct, fully qualified methods against the pinned, sorted inventories,
including the original 234. Compare expected pins with observed artifacts
and distributions in the schema 2 receipt. Check the synthetic and
portable inputs agree, Stage matches its r1 pin and cleanup succeeded.
Check the actual method counts, skips, first failures
and exit of each step. Subtests may fail multiple times in one method.
Expect 294 discovered methods, only the Windows compatibility skip on
Linux and no errors. The separate Windows/Podman gate remains 294/294.

Exit 0 covers only the requested mode. Exit 1 means a check failed,
including unexpected skips or coverage gaps. Exit 2 means a setup or
execution error. A missing stage is unverified. Require a final source
recheck and matching SHA, tree and inputs for every receipt. Do not
reuse prior results across runtime edits. Retain failed receipts.

The [board](board.md) keeps the first Cloud gate blocked. Record
CorrectedPDF, CorrectedA, CorrectedB, CorrectedReview and CorrectedCI
only against their actual tested revisions. Require all five on the same
reviewed candidate. Preserve receipts outside the source tree. Verify
SHA and tree independently against the intended handoff. The board
records history and cannot attest to a new runtime. Neither PR #12 nor
this procedure authorizes live data, packaging, held evaluation or release.

## Cloud A

At `61875dfa088b2f8185942e4779b1b1c7a7bf99e6`, tree
`c3a36acb83e83c3cde731eb019cb9af4ebb166e8`, one clean verification
attempt exited 1 after 1037.753 seconds. The 76.693-second bootstrap used
a new venv, wheel and E5 directories and an existing pinned Docker image.
The board, 34 controls per mode, 22 offline checks, smoke and both
149-test groups passed. Each mode passed synthetic, portable and reader
CLI commands, including five denials and six readbacks per lane.
All eight raster PDF comparisons failed. Discovery passed 291/294 with
errors in `test_graph_sample` and `test_selectors` and the Windows skip.
Independent acceptance review returned **no-go**. The Stage benchmark
on this head and the earlier timing sample are provisional because
neither verified the independent Stage byte pin. Preserve those results.

On 2026-12-24 the hosted offline `trace` job passed for this head on
[push](https://github.com/kaiello/NEAT_v2/actions/runs/51635291892)
in 12 seconds and on the [pull request](https://github.com/kaiello/NEAT_v2/actions/runs/51635298171)
in 10 seconds. Durations exclude queue time. The pull request workflow
can check out a test merge. Neither job ran a graph or model.

## Review corrections

R69 follow-up on the published draft. Test each correction independently
and review the exact candidate before an expensive replay. Keep all
historical outcomes, inputs, hashes and retrieval unchanged.

* Fail before checkout imports or network access for missing, shallow,
  partial, dirty or mismatched source. Require an independently supplied
  exact SHA for setup and runtime. Return bounded JSON on preflight errors.
* Bind graph commands to an isolated local engine, disable usage reporting,
  keep native checks on Podman and check owned cleanup on errors and timeout.
* Check complete method inventories, including the original 234, and
  reconcile outcomes with actual executions. Compare expected and observed
  artifacts, installed distributions and image identity. Retain bounded
  evidence from synthetic commands and compare Stage bytes to frozen truth.
* Retain the blocked attempt on its own gate. Require new evidence for
  corrected PDF parity, A, B, independent review and hosted checks.

### Focused correction evidence

With the locked Linux runtime, real local Docker Neo4j and E5 at
`b1f27dd112eb7d359c4ab46388461e9f1927adf6`, tree
`aac20e7622cde1fa5ae33a96f9fc81e0f7f00596`, both [affected discovery
methods](test-index.md#local-checks) passed in 33.739 seconds with no
skips. The graph sample reopened 23 links and withheld all 37 negatives
per lane. These synthetic checks have no bearing on the independent
Card 6d no-go.

At `73cb8a07d08669e60afe29ed533e3d469fff11b4`, tree
`c09e5ea5e1d4f5fbeb45345ecd205cacfc6f4fcf`, the clean
[preparation command](#prepared-tasks) exited 0 in 73.964 seconds,
including 66.463 seconds for bootstrap. Both 54-method groups and the
22 offline checks passed with zero skips. The receipt matched 56 wheels,
57 installed distributions including pip, both E5 hashes and the
previously present image. A separate `python -B -m neat.demo smoke`
passed three generations and withheld both stale links.
`python -B -m tools.cloud_benchmark` verified Stage r1 against its
independent 23,112-byte pin and completed all 42 Source reads.
Using the [same protocol](#focused-checks), the first Search took
384,508 µs. Twenty warm searches gave p50 16,125 µs, p95 26,220 µs
and 52.75 searches/s. Python peak RSS was 149,868 KiB.
These observations set no targets and cover only the stated revisions.

## Synthetic scan decision

On 2026-12-24 the owner approved one public Git exception for PR #12,
[scan-sheets.bin](../tests/fixtures/scan-sheets.bin), and requested this
decision record. The approval covers exactly four synthetic scans in
that file. It excludes all other binaries, PDFs, archives, fonts, personal
information, client data and private records. It changes no licensing or
redistribution terms.

PDFium substituted Arial on Windows and Chrom Sans OTF on Cloud Linux.
The different pixels changed both editions of four PDFs. The
[fixture loader](../neat/scans.py)
restores only those pixels. The original drawing commands still produce
each pre-render PDF. ReportLab assembles each final PDF, and the reader
still runs real OCR. The unchanged [frozen hashes](../tests/relay_gate.py)
continue to test the entire original, including the raster. Changing
expected hashes would hide source drift. Distributing a proprietary font
would exceed the approval and still leave generation renderer-dependent.

### Provenance and byte bindings

Each of the four approved native r1 originals from `61875df` matched its
existing SHA-256. In isolation, PDFium decoded the sole image on each
last page with `get_bitmap(render=False)`. The RGB channels were identical,
so retaining one byte per pixel was lossless. The table gives SHA-256
values and sizes in packing order. The pre-render PDF contains just the
sheet to rasterize, before adding any native header on the stamped pages.

| Sheet and label | Object | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| Stage 7 | r1 PDF | 23,112 | `dba1b67b79a2e8e3a16b44d108e7a283cf5e8adc08af082b0c2f2c7d182baaf5` |
| Stage 7 | Pre-render PDF | 1,402 | `608082bfc69becfc341750f4ddeea5570fc1229ffd6421b07cd811e2872a7a3b` |
| Stage 7 | RGB 1440 × 1080 | 4,665,600 | `08eee10cea79c77889de22c9d6c3548462d92c383d8488ec6ae049e2ec785c10` |
| Atlas 8 | r1 PDF | 24,679 | `5c964b6adeccddf241ed2fa5b9aaaaf177f57c76e610206179191e5e90d1c072` |
| Atlas 8 | Pre-render PDF | 1,407 | `bd34b881e386b8d3b9a2b1ae955e6c32c8bc374a2162c22685c5fa2480ff89e2` |
| Atlas 8 | RGB 1440 × 1080 | 4,665,600 | `5a0d44bce03ca87e23e76d09ee18e6c132de264807d3195185d96a76db743247` |
| Diagrams 9 | r1 PDF | 21,562 | `eb6e171deb6ffe69ef12e881f423afd078cb55b0ffc21fbaea738d7955713691` |
| Diagrams 9 | Pre-render PDF | 1,392 | `a0252bfd0ee4d3c14215c4a6b2d44d87272ebcdafca49a93a325aad0bdda3b3e` |
| Diagrams 9 | RGB 1800 × 1188 | 6,415,200 | `adbaeb89762233e3b9a530d4d438e65291be12a1fe30568d07a95094aac268f3` |
| Schematics 11 | r1 PDF | 19,782 | `9469b4a219364da747f4fc7bc6608cfc1d81de6073947e58dacf376b826b7c10` |
| Schematics 11 | Pre-render PDF | 1,388 | `6d5ee1bb65e0f3a22aed611a4fbe845c60a20868ca44cbd060aa5408897051c0` |
| Schematics 11 | RGB 1800 × 1188 | 6,415,200 | `2be1b4cc52a8cbcd3ac18a2e07c0a03694dfd1018087d077a0f7442df94a83f2` |

Concatenate the four grayscale planes in table order. The raw 7,387,200
bytes have SHA-256
`66c7fcf0afc34e297cd81bd30d9f3df9ad787334f7b1c685c45787e6ca31f5b8`.
One zlib stream at level 9 gives **36,329 bytes**, SHA-256
`de400b2365f2ef7f2a67735c68fe6d90261e4fdc8ba08d78aec2346fccb442cc`.
The loader rejects links and nonregular files and checks packed length
and hash before bounded decompression. It rejects truncated or extra streams, wrong
lengths, unknown labels, altered pre-render PDFs and mismatched RGB sizes
or digests. There is no fallback or runtime dependency on the originals.

### Reproduce the scan checks

From the checkout root use Python 3.12 with ReportLab 4.4.9, Pillow
11.3.0 and pypdfium2 4.30.0. These commands regenerate both editions
from the approved fixture and check all 20 hashes and the failure cases.

```sh
python -B -m unittest tests.scan_checks tests.pdf_checks
python -B -O -m unittest tests.scan_checks tests.pdf_checks
```

Focused Linux checks on an isolated export of `neat`, `tools` and `tests`
at `7b986214fde0e425d40f2bccfe8a7461708db788` passed 7/7 methods
in each mode with zero skips and 20/20 PDF matches.
The separate Windows report recorded 20/20, four original and projection
checks with real OCR, and rejection of all eight invalid fixture cases.

The [native diagnostic](../tools/scan_fixture.py) bypasses the fixture
and uses PDFium at scale 3. Run the first command for aggregate counts.
To test regeneration, choose a new output path outside the checkout.
The second command refuses to overwrite any file.

```sh
python -B -m tools.scan_fixture
python -B -m tools.scan_fixture --write ../scan-sheets.rebuilt.bin
```

On Cloud Linux both native commands exited 1 as expected. All eight
pre-render bindings passed, 0/8 RGB renders and 12/20 complete PDFs
matched, and no file was created. On the original Windows renderer
require exit 0, 8/8 RGB matches, 20/20 PDF matches and `packed_match`
true before accepting the regenerated file. Verify its bytes independently.

```sh
python -B -c "from pathlib import Path; import sys; sys.exit(Path('../scan-sheets.rebuilt.bin').read_bytes() != Path('tests/fixtures/scan-sheets.bin').read_bytes())"
```

The [native Windows check](#windows-parity) subsequently regenerated
the approved bytes. The earlier [failed Cloud run](#cloud-a) remains
part of the record.

## Corrected engineering acceptance

All five CorrectedCloud results passed for [PR #12](https://github.com/kaiello/NEAT_v2/pull/12)
at `bc9bfed2d8097339f08416353cbc598204761380`, tree
`5c192453de333d04b7f564b60540e2c53abf94b1`, against feature parent
`a753baa77ce398439220dfde581f9cf37294eeae`. This closes R69 for that
synthetic runtime. The original Cloud gate stays blocked and the
[Card 6d independent no-go](research-index.md#card-6d-results) stands.
The [R70 proposal](build-plan.md#r70-ingest-roadmap) remains on hold.

### Clean Cloud runs

Each Linux task ran `python3 -I -B -S tools/verify.py --expect "$SHA"`
once on the reviewed SHA. Both used CPython 3.12.14, fresh local files,
56 matching wheels, 57 installed distributions including pip, real
Neo4j Community 5.26.12 and the pinned local E5 model. Both verified
the same image ID. B started with an empty Docker daemon.

| Task | Image present at start | Setup (s) | Total (s) | Stages | Exit |
| --- | --- | ---: | ---: | ---: | ---: |
| A | Yes | 72.032 | 959.830 | 18/18 | 0 |
| B, independent fresh task | No | 60.567 | 772.262 | 18/18 | 0 |

Both passed the board, 54/54 controls and 149/149 targeted methods per
Python mode, 22/22 offline checks, 8/8 engine checks, 6/6 scan controls
and 20/20 original PDF hashes. Discovery passed 293/294 in each run.
Only the Windows DLL check was skipped. The smoke test and all six asset CLI
invocations passed in each run, including E5 scoring, denied reads,
rollback and revocation. The [Stage r1 benchmark](../tools/cloud_benchmark.py)
matched the independent byte pin and verified all 42 Source reads in
each task. Both confirmed owned container cleanup. B also confirmed
no remaining graph volumes.

### Windows parity

The separate native report for the same head recorded Python 3.12.7,
Podman 5.7.1, the cached pinned Neo4j 5.26.12 image and real E5.
Both the prior 234 and full discovery inventories matched their pins.
Discovery passed 294/294 in 746.017 seconds with exit 0, no skips and
no errors. The native targeted set passed 141/141 per mode. The
[scan and PDF checks](#reproduce-the-scan-checks) passed 7/7 per mode.
Native regeneration matched 8/8 RGB checks and 20/20 PDFs and reproduced
the approved 36,329-byte fixture byte for byte.

Engineering passed 32/32, engine checks 8/8 and the offline reader 22/22.
Both previously failing methods and all six CLI checks passed. Each
graph sample lane reopened 23 links and withheld all 37 negatives.
Denials, rollback and revocation passed. The checkout was clean and
no owned containers remained.

### Independent review and CI

Independent review returned **GO** for the corrected synthetic workflow. One
nonblocking gap remains in the [counter check](../tools/cloud_suite.py).
Missing failure or error event counters can be treated as zero. Both
Cloud receipts contain explicit integer zeros in every counted stage.
Live graph egress isolation and cleanup after a hard interruption
remain unverified.

The hosted offline [push job](https://github.com/kaiello/NEAT_v2/actions/runs/51644478292)
passed on the reviewed head. The [PR job](https://github.com/kaiello/NEAT_v2/actions/runs/51644478658)
passed on test merge `53eb9f9caf853bc8537a593d8d049eb25e620bea`
with the same tree. These results cover the tested source. Check later
documentation commits separately with the [offline command](#acceptance).

| Receipt | SHA-256 |
| --- | --- |
| Cloud A | `3ed402a7888e39b6728b2002f959ffc01d9aa2f0cd569305282261fea587970d` |
| Cloud B | `a4fafd03dcc94c3d7108d21e2629b6e102315c80716bb0fd7dc73b8b16e990a7` |
| Native Windows | `4f72aa00353deac00468aef0ec98bb96a5e379fb407b84537f272c2410a9de1b` |

Keep receipts outside Git. Engineering acceptance grants no corpus
access, AWS changes, deployment or production approval.
