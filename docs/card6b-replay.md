# Rebuild and verify Card 6b locally

This is the [R45](spec.md#card-6b-safety-and-navigation) procedure for
the [reviewed reader](https://github.com/kaiello/NEAT_v2/commit/6a5a04d729b772b2169190e532bc1f68df39db7f).
Use a clean, writable checkout with that commit in its history. Keep the
reader, dependencies, reference tests, packaging and verification paths
frozen. A second person or separate author should seal the synthetic
[handoff pack](asset-contract.md#handoff-pack) before revealing any results.
Keep the pack, both report files and all artifacts private.

## Worktree verification update

The [new reader checks](acceptance.md#card-6b-review-follow-up) supersede
the reader used by the first draft. Both lexical and E5 selectors passed
the 51 public review combinations. In memory, 72 targeted tests passed,
including 13 runner tests. The preflight verified both files in the parent
model cache. On a stale checkout the gate returned exit 2, stage
`checkout` and `CalledProcessError` without accessing any pack. The desktop
session still could not write its checkout or reach Podman. Build, graph
and fresh evaluation results remain pending.

## First draft verification at febbc76

The desktop session could read the checkout but could not write Git's
fetch state or access the local Podman engine. The checkout remained at
`e9a4a6decb5abdf4cc2b6492018efa3ea4afac96`. We verified the seven
changed Python files against the GitHub blob IDs from the reviewed reader
and loaded their contents in memory.

On CPython 3.12.7, 49 targeted tests and 10 verification tests passed.
The latter use simulated reports and process outcomes. The actual check
on the older checkout stopped at `checkout` with exit 2 before pack access.
The selector replay used projected synthetic PDFs, real extraction and OCR,
in-memory storage and local ONNX Runtime 1.23.2. Lexical scored 108/135
and E5 scored 135/135. Each mode passed the 475 generated cases,
54 review probes and 60 additional negatives. These are regressions.

The pinned 33-wheel inventory, E5 files and reader dependency ZIP matched.
Reassembling the ZIP in memory reproduced the
[earlier digest](acceptance.md#verification-still-needed). No persisted
candidate ZIP or container build was verified. The graph suite, package
checks, fresh results and independent review remain open. No deployment
or change to the reader is part of this check.

## Public checks

Use the Windows host for this gate. One opt-in test specifically exercises
Windows native library loading, and the runner rejects skipped tests.
In a separate Git worktree, check out the verification branch only. It
already includes the pinned reader. Do not check out the reader branch
again or copy any model into Git. Keep the worktree's `out/` writable
for the ZIP and private reports.

Use [Python 3.12 and the local prerequisites](../README.md#local-quickstart)
with a running Podman engine. Preload the pinned Neo4j Community and Python
images. Follow the [offline build instructions](../README.md#local-lambda-rehearsal)
with cached ingest layers, the verified reader dependency ZIP, search wheels
and E5 files. Use a dedicated local image store or preserve any existing
`pilot1` tags first. The build replaces those tags and `out/reader.zip`.

```powershell
$ErrorActionPreference = 'Stop'
# For a worktree immediately under the parent checkout's out/ use '..'.
# For a standalone checkout containing its own caches use './out'.
$cache = (Resolve-Path '..').Path
$env:NEAT_READER_BASE = (Resolve-Path "$cache/review-6801984/out/reader.zip").Path
$env:NEAT_MODEL_DIR = (Resolve-Path "$cache/models").Path
$wheels = (Resolve-Path "$cache/wheels5c").Path
podman build --pull=never --network=none --http-proxy=false --platform linux/amd64 --target ingest -t localhost/neat-ingest:pilot1 -f Containerfile .
if ($LASTEXITCODE) { throw 'Ingest build failed' }
podman build --pull=never --network=none --http-proxy=false --platform linux/amd64 --volume "${wheels}:/opt/wheels:ro" --build-context "models=${env:NEAT_MODEL_DIR}" --target search -t localhost/neat-search:pilot1 -f Containerfile .
if ($LASTEXITCODE) { throw 'Search build failed' }
python -B tools/package.py
if ($LASTEXITCODE) { throw 'Reader build failed' }
python -B tools/check_card6b.py
if ($LASTEXITCODE) { throw 'Public checks failed' }
```

Use real directories and single-link files. Pass absolute paths with no
symlinks, junctions or parent traversals. The verifier checks the model
directory, both digests and the dependency ZIP. The demo, ranking tests
and verifier share `NEAT_MODEL_DIR`, defaulting to the checkout's
`out/models`. The offline build uses the same cache as a named context.
The model override only affects reads. Keep the pinned files private.

The check reads the application bytes from both images, verifies the pinned
model and ZIP contents and runs the package tests by immutable local image ID.
The isolated search smoke uses a test graph. The subsequent Python suite with
both opt-ins, smoke command and five evaluation commands require real disposable
Neo4j. The suite must have no skips. In both modes require all 38 negatives,
14 clarifications and zero extra links across the four public matrices.
Check strict support against the [recorded regression](acceptance.md#card-6b-review-results)
in each split, with 83/83 overall for E5 and at least 56/83 for lexical.
Keep historical comparators separate. A package pass establishes neither a
cold build nor independent acceptance.

## First evaluation on a sealed pack

The author provides SHA-256 digests for the exact manifest and cases bytes
through a private channel. The manifest binds every PDF digest. Use all
three expectation modes. Set the following two variables to those digests
and supply a new directory under ignored `out/`. Run from the same clean
checkout with the same dependency ZIP and model settings. Proceed only after the public run
returns exit 0 with `result` equal to `public_only` and `stage` equal to `done`.

```powershell
python -B tools/check_card6b.py --pack out/operator --manifest-sha256 $manifestDigest --cases-sha256 $casesDigest
```

This repeats the public checks before reading any pack input. It reserves
`out/card6b-<cases digest>/` exclusively, then invokes the existing handoff
verifier once per mode. The two private JSON receipts contain the exact
verifier reports. The reservation prevents accidental reuse in this checkout.
It cannot prevent a run elsewhere. Preserve the reservation and any partial
reports after an interruption. Do not retry or change the reader against
exposed questions.

Exit 0 with no pack means only the public checks passed. With a pack,
exit 0 requires both reports to match the same clean commit and pinned
inputs, every requested seed, all clarifications and abstentions, zero
extra links, verified source reopens and successful revocation. A completed
lexical miss still permits the E5 measurement. Exit 1 records measured
misses. Exit 2 means verification was blocked or incomplete. Investigate
the reported stage and allow-listed error class before taking any further
action. An unrecognized exception is reported as `Exception`. No exception
message or child log is printed. A project-authored
pack cannot establish independent team acceptance.
