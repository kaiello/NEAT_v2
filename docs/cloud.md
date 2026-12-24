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
   public discovery. Require at least 294 tests with only the Windows DLL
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
workspace on a saved environment. This run used the Cloud Linux computer,
not a remote desktop session on an operator's PC. No saved image was
published, shared or verified reusable. No repository connection is needed
if the public revision is available for cloning.

### Clean rebuild

Use Git with full history in an empty workspace. Obtain the reviewed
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
only the reviewed source mailbox on the exact parent and compare the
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
  This is observed access, not a platform allowlist. Setup uses the
  existing HTTPS proxy where configured. No account access, tokens,
  signed links or personal settings are required. The runtime uses
  offline pip, local files and local Docker. It does not enforce
  system-wide network isolation.
* **Graph.** Pull the [digest-pinned image](../neat/local.py) during
  setup and check Community 5.26.12. Each graph context uses
  `NEAT_LOCAL_ENGINE=docker`, `--pull=never`, a random one-use password,
  loopback Bolt and HTTP disabled. Outside this runner Podman remains the
  default. Only the owned container and its anonymous volumes are removed.
  After a hard interruption, check for a remaining `neat-test-` container
  on the isolated task daemon. Confirm the exact ID and ownership before
  cleanup. Never prune shared storage.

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
pins and verifier source, inventories and hashes. It rebuilds the venv and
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
  single synthetic sample sets no target. Hosted PR #12 duration must
  wait for a hosted job.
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
can select Arial. Font selection is a variable. Establishing the native
cause requires a comparison of the pre-render PDF and decoded raster
hashes on Windows. Do not transfer proprietary fonts or substitute
platform-specific gold.

## Preparation receipt

At `011bfad5a81125ea60f9dafd522c44598a64e06b`, tree
`648ae67a457c85785b3c34f77b8700fe7549124a`, both the offline command
and the first [prepared task command](#prepared-tasks) exited 0. The
board matched. Controls passed 34/34 per mode and the offline subset
passed 22/22 without skips. Setup took 74.391 seconds with new wheel
and model directories and the pinned image already present in Docker.
A wrong SHA and a stale cache both exited 2. This evidence covers
preparation only. Repeat full verification on the final head.

## Acceptance

Run `python3 -I -B -S tools/verify.py --offline` for the board,
28 engineering and six verifier checks in each Python mode, then 22
unchanged offline reader checks. CI uses the checkout SHA, which can
represent a test merge. No dependency install or graph in this lane.

Full mode adds the engine control, `python -B -m neat.demo smoke`,
benchmark, original-byte test, 149 explicit synthetic tests including
POSIX OCR per mode, and the synthetic, portable and real reader
[asset commands](test-index.md#replaying-the-asset-experiment) per mode.
Finally run normal discovery with `NEAT_GRAPH_TEST=1` and
`NEAT_RANK_TEST=1`. The verifier uses unittest's CLI loader with a
counting runner. Check the actual method counts, skips, first failures
and exit of each step. Subtests may fail multiple times in one method.
Expect 294 discovered methods, only the Windows compatibility skip on
Linux and no errors. The separate Windows/Podman gate remains 294/294.

Exit 0 covers only the requested mode. Exit 1 means a check failed,
including unexpected skips or coverage gaps. Exit 2 means a setup or
execution error. A missing stage is unverified. Require a final source
recheck and matching SHA, tree and inputs for every receipt. Do not
reuse prior results across runtime edits. Retain failed receipts.

The [board](board.md) records the focused measurements. Cloud remains
blocked on PDF identity. CloudA, CloudB, Review12 and CI12 reserve
separate evidence on the final candidate. Record those external results
against their exact tested revisions after execution. Candidate receipts
stay outside their own source tree. Neither PR #12 nor this procedure
authorizes live data, packaging, a held evaluation or release.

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

## Review corrections

R69 follow-up on the published draft. Stop before another expensive
replay. Keep all historical outcomes, inputs, hashes and retrieval
unchanged. Test each of these corrections independently before integration.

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

## Synthetic scan decision

The owner approved one public Git exception on 2026-12-24 for
`tests/fixtures/scan-sheets.bin`, exactly 36,329 bytes with SHA-256
`de400b2365f2ef7f2a67735c68fe6d90261e4fdc8ba08d78aec2346fccb442cc`.
Use only the four reviewed synthetic raster sheets in this order,
Stage, Atlas, Diagrams and Schematics. Require a single bounded zlib
stream, exactly 7,387,200 grayscale bytes, and the approved pre-render
PDF and decoded RGB digests per sheet. Fail closed. Do not include any
other binary, PDFs, archives, fonts, personal information, client data
or private records. Preserve the existing PDF assembly and every frozen
source and scoring pin. Keep native rendering independently reproducible.
