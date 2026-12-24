# Page-sharded ingestion experiment

**Experimental.** This is the [R70 synthetic rehearsal](../../docs/pr13.md)
for R01–R04, R07–R12, R15, R17, R20, R22–R23 and R61–R67. It cannot accept a PDF
path, import a corpus or grant cloud authority. A licensed original needs
separate explicit corpus and environment approval. No production reader,
frozen fixture, verifier or deployment changes.
Keep candidate outputs private. There is no figure interpretation.

## Existing path and split

Today `neat.core.ingest` opens the trusted operator manifest and originals,
calls `neat.extract.extract` per PDF, validates all labels and supports with
`project`, and checkpoints the index. The Index handler prepares a graph
ticket before conditional activation. Search traverses that ticket and
Source rechecks the viewer page, grant and version. Card 8A additionally
has a richer Docling/PDFium/Tesseract inventory, physical placements,
a portable registry and a redacted catalog independent of the reader.

Reuse the Card 8A pass once per original physical page. Text, fallback OCR,
caption bounds and placement competition share a render and must agree.
Separate page processes isolate PDFium. After a page finishes, deterministic
signals and optional offline text embeddings can proceed independently.
Join only after every required result is verified. Keep ranking candidates
out of the trusted operator projection. The extraction profiles differ,
so the adapter and its synthetic indexes stay outside the reader.

```mermaid
flowchart TD
    I[Trusted synthetic originals and page map] --> P[One inventory task per physical page]
    P --> S[Literal term and citation candidates]
    P --> E[Optional pinned E5 passage vectors]
    P --> J[Ordered join and continuation checks]
    S --> J
    E --> J
    J --> R[Immutable registries and reviewed reader projection]
    R --> V[Read-only review and independent original replay]
    V --> A[Explicit operator decision]
    A --> G[Stage graph ticket and verify paths]
    G --> H[One conditional head change]
    H --> Q[Authorized search and original readback]
    J -->|missing or conflicting| X[Quarantine without activation]
    G -->|failure| X
```

## Contract and acceptance before implementation

1. Generate only the public Lumen bundle and a small synthetic plate
   pair using the repository's drawing helper. Keep both editions and
   immutable original bytes. Bind scope, document, edition, source
   version and SHA-256, run, expected activation generation, profiles,
   one-based viewer page, zero-based index and optional printed label.
   Verify the page count, plan and exact input references.
2. Give each worker a bounded JSON pointer. Fetch versions by reference,
   never by latest. One immutable result per run, document, page and
   stage, with an explicit SHA-256 and upstream reference. Identical
   retries converge. Reject conflicting, missing, extra, duplicate,
   out-of-order or mixed shards before activation. Keep successful
   checkpoints and surface failed work. No partial release.
3. Preserve exact lines and methods, caption qualification, original
   geometry, physical occurrence IDs and separate placement information.
   Rebase local Docling indices and reconcile continuations only in
   physical order. Require byte equality with the whole-document
   inventory excluding its optional layout. Unknown boxes stay unknown.
   A named image can be page-only. A carrier is never an approved crop.
4. Preserve literal term and cross-reference signals with source line
   coordinates. Ambiguity must not manufacture a graph edge. Only the
   reviewed manifest can supply graph links. With E5 enabled, verify the
   exact tokenizer and model from `neat.rank`, prefix passage text,
   persist finite normalized 384-dimensional vectors keyed to their
   inputs and fail closed on missing or corrupt weights. Disabled means
   no vectors. No model downloads or hosted calls in the application.
5. Stage a compact versioned root, page shards, immutable catalog
   metadata and exact projected index. Check the original, every
   evidence ID and every graph path. Read-only review cannot approve
   or promote. Separate local activation requires an explicit matching
   digest and generation. Switches and rollback preserve current rights.
   A stale writer must lose even after A → B → A. A prepared ticket
   alone is unreachable from Search. Verify full and range reads,
   denial, revocation, wrong edition and repeated names.
6. Compare fresh 1, 2 and 4 worker runs with byte-identical canonical
   outputs and report wall time and pages per second. Exercise real
   dispatch, retries, corruption and partial failure. Label local graph
   doubles, unavailable E5 or Neo4j and unexecuted deployment gates.
   Keep all artifacts outside version control.

### Release and operator controls

* `ingest --plan-only` may stage an immutable synthetic input. A rerun
  with the same pins completes the worker plan. Separate `review` may
  read an existing store and compare whole originals with shards. It
  must never create state, approve a digest, or repair missing bytes.
  An unfinished staged run reports missing or quarantined tasks.
  A denied active review must return immediately, without reading the
  source or running a diagnostic that reopens it.
* Each operator evidence ID must resolve to exactly one document, page,
  part and optional physical occurrence. Keep image-only captions and
  table rows at page scope. A candidate placement is never crop authority.
  Record optional E5 nearest-line candidates separately, bound to page
  and line. Neither candidate links nor catalog metadata enter the graph.
* `publish` checks the complete run again, requires an exact approved
  digest and expected generation, and exercises only the private local
  graph double. `review --active` must verify every graph path and
  every exact link, including a byte range. The disposable real-graph
  rehearsal has its own explicit `smoke --neo4j` command.

### Concurrent retries and inherited rights

A racing failure cannot replace a successful task. A retry may advance
a quarantined slot to a single valid completion. Validate the previous
head ticket before carrying access forward, including during rollback.
Reject a malformed generation, a mixed ticket or a forged predecessor.
Measure both fresh processes and reused workers against fresh stores to
separate startup costs from steady processing.

Review must report the bound scope, edition, run, expected generation,
input plan digest and E5 mode. Report the actual active `generation` after
authorized readback, or null for a staged review. The plan's `expected`
never changes on rollback. Check source rights and the requested run's
active binding before loading originals. Keep candidate metadata internal.

**R04 / R07 / R15 follow-up.** A completed ingest retry, including
`--plan-only`, must validate all stored versions without writing. Return
a blocked result with `missing_or_inconsistent_artifact` for unavailable
versions. Report a stale ingest generation as `stale_generation` and
different completed-run options as `plan_mismatch`. A seal alone cannot
diagnose an unrelated failure. Never regenerate missing versions from
the fixture. Only unfinished tasks can be retried. Before a switch or
rollback, reconcile the outgoing
head's scope, edition, build, generation, registry and seal with its
original plan and manifest. Check the destination and its prior record
before writing history or staging a graph. A rollback may have a later
generation than initial activation.
Any disagreement stops the operation without modifying release state.

## Run in an isolated checkout

Use CPython 3.12, the repository's pinned `requirements.txt`, local
English Tesseract and a fresh private working directory at repository
root. Enable `--e5` only with `requirements-rank.txt` and the approved
offline `NEAT_MODEL_DIR` pair from `neat.rank.FILES`. It is required for
both E5 review and publication. Never download a replacement on failure.
For the [Windows checks](../../docs/pr13.md#native-replay) start a fresh
process per command. E5 plan creation, mixed page workers and enabled
review or publication replay prepare ONNX Runtime before Docling.
They load the verified session when encoding. Reuse a worker pool only
within the same plan mode. Disabled plans require neither ONNX Runtime
nor model files.

R70 requires a transition from E5-enabled r1 to disabled r2 without
loading the outgoing encoder. Validate the predecessor's sealed plan,
stored vectors, profiles, exact supports, entries and digest before
recording it for rollback. Keep the old seal intact, retire old links
and reopen all 17 current supports. A full E5 review or rollback still
requires the pinned model.

The application writes only generated fixtures and private state under
ignored `out/parallel-ingest`, or a temporary directory for benchmarks,
tests and smoke checks. Never share the database with a live reader.

```sh
export OMP_THREAD_LIMIT=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export TOKENIZERS_PARALLELISM=false AWS_EC2_METADATA_DISABLED=true PIP_NO_INDEX=1
python -B -m tools.etl ingest --run first --edition r1 --expected 0 --workers 2 --plan-only
python -B -m tools.etl ingest --run first --edition r1 --expected 0 --workers 2
python -B -m tools.etl review --run first
```

Use the same options when retrying ingestion. A failed task has a
quarantined slot. A valid retry replaces only a failed slot. Missing
objects behind an already successful checkpoint are integrity failures.
Preserve that run for investigation. A corrected input or profile needs
a new run. Review exits nonzero on incomplete results. Compare source
revision, plan, edition, mode, counts and seal with the operator handoff.
Expect three PDFs, ten pages including one OCR page, 13 logical assets,
17 evidence entries, two box candidates, and 20 tasks or 30 with E5.
No active readback is claimed by staged review.

Stop for an explicit decision. The following commands illustrate a
**separately authorized local simulation**. Supply the approved digest
independently. Never pipe an ingestion result into publication.

```sh
python -B -m tools.etl publish --run first --expected 0 --approved "$APPROVED_SHA256"
python -B -m tools.etl review --run first --active
```

For the next edition use run `second`, edition `r2`, generation 1 and
its own approval. The inserted sheet moves F21A to physical pages 2–3.
After a separate rollback decision, pass `--rollback` with the prior
run, its approved digest and current expected generation. Review the
active result again. Grants come from the current head. The digest
comparison is a human handoff check, not a digital signature or user
identity system. Protect the operator process and store separately.

### Reproduce the checks

```sh
export NEAT_RANK_TEST=1
python -B -m unittest tools.etl.test_registry tools.etl.test_embeddings tools.etl.test_pipeline tools.etl.test_cli
python -B -O -m unittest tools.etl.test_registry tools.etl.test_embeddings tools.etl.test_pipeline tools.etl.test_cli
python -B -m tools.etl benchmark
python -B -m tools.etl benchmark --e5
python -B -m tools.etl smoke
python -B -m tools.etl smoke --e5
python -B -m tools.etl smoke --e5 --neo4j
```

The last command needs the existing `neat.connection.local_graph`
disposable launcher and its preloaded image. No endpoint arguments.
Smoke uses isolated synthetic approvals in a temporary store. It checks
A → B → A, obsolete links, all 17 full and range reads per release, a
cross-document redirect and revocation. The other commands use the
persistent local graph double where a graph is needed. The double
supplies rows to the existing graph planner and traversal. It cannot
validate Cypher. Without the offline model omit the E5 commands and
unset `NEAT_RANK_TEST`. Record three skips in the four standalone test
modules above, covering E5 passage replay, page shards and CLI review.
The [current focused inventory](../../docs/pr13.md#native-replay)
has 61 checks including `tools.etl.test_runtime`. The
[52-check receipt](../../docs/pr13.md#integration-checks)
remains bound to its original revision. E5 scores do not authorize
evidence and the ordinary reader does not consume these vectors.

Benchmark trials use identical inputs and run identity with a fresh store
each time. Trial 0 includes process startup. Trials 1–3 reuse the process
pool. Compare their median wall times. The timer includes plan creation,
worker processing and assembly. It excludes shared fixture initialization,
operator review, graph activation, source readback and pool shutdown.
Review and publication deliberately repeat whole-document extraction
and, if enabled, embeddings as independent checks. Account for those
serial costs separately before estimating end-to-end throughput.

## Storage and deployment boundary

* An immutable plan binds logical scope, edition and document to a
  versioned original, operator manifest, run and page map. Its digest
  covers all these fields. Task JSON carries only that reference,
  document, physical page, stage and parent reference. The handler
  receives the trusted store separately. It returns one reference.
  Keep requests below 2 KiB, each page result within 2 MiB and each
  root within 64 KiB. The local store limits objects to 3 MiB. The
  existing reader rehearsal admits 16 pages across the entire bundle.
  The capacity CLI below is a separate inventory experiment.
* Reuse canonical UTF-8 JSON and SHA-256 with explicit key, version
  and digest fields. Local content versions make trials comparable.
  Manifest versions also incorporate run metadata to distinguish
  builds. S3 would supply actual VersionIds. Compare logical content
  separately from transport IDs across stores. Never use latest.
* Resolve an authorized head through its immutable build and registry
  reference. The release root binds the ordered task references, index,
  evidence-to-occurrence map, Card 8A portable roots and optional catalog
  projections. `portable.load_page` fetches the original and a single
  validated page from a trusted root. Raw objects remain private. The
  reader receives only authorized original-page links. Orphaned staging
  records or graph tickets carry no active authority. A conflict leaves
  the previous head current. The head CAS is the visibility boundary.
* E5 encodes one passage per line in batches of eight, up to 128 lines
  and 512 tokens per passage including prefix. Keep per-line hashes.
  Record at most one other-asset neighbor at cosine 0.80 or higher per
  evidence ID. These and literal references are review candidates only.
  Optional future image-vector records would require an approved region
  ID, original version, reviewed box and pixel digest, model digest,
  dimensions and vector reference. No image model runs here.

### Proposed AWS path, unprovisioned

Start with private versioned S3 objects and a small conditional state
table. A trusted planning Lambda validates the approved version and
page map. A Step Functions Map with maximum concurrency two can invoke
one inventory Lambda per physical page, followed by parallel signal
and optional E5 Lambdas for that page. Send only pointers. Start tests
with 2 GiB and 90 seconds for inventory, 512 MiB and 15 seconds for
signals, and 3 GiB and 60 seconds for a pinned offline E5 image. Measure
memory, timeouts, cold starts and peak parallelism before changing these
trial settings. Bound native threads and the number of concurrent OCR
and model workers. Reject oversized work before dispatch.

Retry transient failures twice with backoff. Quarantine invalid evidence
and exhausted tasks. Keep all immutable successes. Use a separate
assembler Lambda, initially 2 GiB and 120 seconds, to validate the full
set against the plan. Larger inputs must pass the
[capacity gate](#roadmap-capacity-gate-before-real-corpus-ingest)
and a separate review of the deployment envelope.
The present limits do not admit an arbitrary technical standard.
A read-only reviewer checks the sealed version. Only a separately
authorized publisher may stage a private Neo4j ticket, reconcile it and
conditionally advance the head. Give each function only its own read
or write scope. Keep Search and Source separate. Test conditional races,
quarantine retention, rollback, grant withdrawal and cost in an approved
environment before considering a release. No live AWS calls are required.

## Cloud-first practice review

| Practice | Application here |
| --- | --- |
| 1. Project scope | Keep one branch on the reviewed parent and isolate every added path. |
| 2. Cloud execution | Use an isolated checkout, synthetic PDFs and disposable local services. |
| 3. Routine autonomy | Retry reversible tasks within the same plan. Reserve publication for an explicit decision. |
| 4. Self-verification | Exercise actual CLI commands, negative controls and both repo-local skills. |
| 5. Maintenance | Repeat the checks when inputs or pins change. Leave scheduling and CI to the existing workflow. |
| 6. Measurable outcome | Require identical outputs, complete support and zero unauthorized bytes. |
| 7. Tool scope | Use pinned local libraries and a private graph. Exclude hosted inference. |
| 8. Written principles | Preserve the repository agreement, reader contract and frozen fixtures. |
| 9. Stewardship | Require independent review, then rebase and revalidate after the engineering parent merges. |
| 10. Optimization | Compare one, two and four workers with and without E5. |
| 11. Visual explanation | Keep the dataflow diagram with the executable contract. |
| 12. Whole milestone | Follow one release from immutable input through retrieval and revocation. |
| 13. Spec first and exact evidence | Commit requirements and failing controls before behavior. Bind each release decision to verified bytes, IDs, rights and generation. |

Keep retrieval and evaluation skills for the later authorized corpus
phase. No independent acceptance, production capacity or release claim
follows from this development exercise.

## Roadmap capacity gate before real-corpus ingest

R01–R04 and R61–R67 require a synthetic capacity check before any
licensed run. This experiment must leave the 16-page bundle, 3 MiB store,
reader, operator gates and retrieval contract unchanged. Passing it alone
does **not** authorize a corpus, environment, deployment or publication.

* Generate an invariant PDF larger than 3 MiB, with 190 physical pages,
  three unlabelled pages and 187 independently expected printed labels.
  Exercise 62 invented figure starts plus 24 continuations, 11 table
  starts plus five continuations, 1,588 invented text lines and one
  raster-only OCR page. Include a continuation across pages 16–17 and
  evidence on page 190. Require exact synthetic expectations on assembly.
* Pin one logical original by scope, edition, document, version, length
  and SHA-256. Keep ordered verified parts of at most 1 MiB in the local
  simulator. Stream them into a bounded random-access PDF buffer. Cap
  the source at 16 MiB, the document at 192 pages and each window at
  16 pages. Permit lower limits only. Bind the map, profile, run and
  expected generation in an immutable plan. Worker messages and returns
  must be pointers within 2 KiB. Never send the PDF in an event.
* Dispatch disjoint windows by zero-based offset. Inventory only their
  original one-based viewer pages. Keep package-local Docling references
  qualified by window and preserve exact occurrence IDs. Independently
  load the ordered results from storage, verify each window's ownership,
  plan, labels, geometry and hashes, then reconcile continuation edges
  across boundaries. No new crop rights. Reject missing, duplicate,
  reordered or mixed results before sealing. Keep each root within
  64 KiB and each page within 2 MiB. Never repair a completed checkpoint.
* Only a complete immutable simulation seal may become readable. It has
  no reader or graph authority. Verify that private, scoped references
  return the full original with the exact viewer page and occurrence.
  Compare fresh single-worker and parallel seals, coverage, counts, wall
  time and process peak memory through the CLI. Keep generated artifacts
  temporary. Require separate review of the actual input budget, OCR
  workload, graph, ranking, access controls and source delivery before
  progressing beyond this rehearsal.

### Reproduce the capacity gate

Use the same local dependencies on Linux. Each command creates a fresh
private temporary store and accepts only the built-in synthetic atlas.

```sh
export OMP_THREAD_LIMIT=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -B -m unittest tools.etl.test_capacity
python -B -m tools.etl.capacity --workers 1
python -B -m tools.etl.capacity --workers 2
python -B -m tools.etl.capacity --workers 4
python -B -m tools.etl.capacity --workers 2 --window 8 --max-pages 190 --max-mib 4
```

With identical limits, require one source hash and one seal hash across
worker counts. The default 12 windows cover 1–16 through 177–190.
Four of 29 continuations cross boundaries. Smaller windows change the
plan, local Docling references and seal. The original and 102 physical
occurrence IDs must remain stable. Compare `occurrences_sha256` across
plans. There is at most one caption per sheet in this fixture. A repeated
name is resolved only by the existing adjacent-page predicate. The
verified sidecar records occurrence and predecessor IDs by physical page.
A failed window leaves no complete seal. Only verified successes can be
reused. Neither the capacity seal nor its links enter the reader.

`pages_per_s` includes fixture generation, planning, worker startup and
shutdown, verified storage and assembly. `total_s` adds the second fixture
generation and 190 full-original comparisons with exact viewer fragments.
Linux peak RSS values describe the coordinator and largest child
separately in KiB. They do not measure concurrent aggregate memory.
When Linux resource accounting is unavailable, including on Windows,
`parent_peak_kib` and `child_peak_kib` are JSON null.

### Remaining deployment gates

Each worker verifies the entire bounded PDF once into memory from
versioned parts, then extracts only the selected pages. PDF random access
still needs a complete original. A future S3 adapter could stream one
pinned version with a byte limit and digest check into the same buffer.
Step Functions should carry only the plan reference and offset. Authorize
source delivery separately, recheck current grants and version on every
request, and stream the exact original from private storage with range
support. Keep large bodies out of Lambda request and response JSON.

The cover exercises local Tesseract. Native pages exercise literal lines,
speckle images and ruled tables with no cell text. This does not measure
targeted figure OCR, glossary classification, multi-caption sheets at
scale, E5, graph capacity, service payloads or actual licensed input size.
The broader [project roadmap](../../docs/build-plan.md#roadmap) remains
subject to its own review. Require an approved environment, explicit
corpus permission and independent validation of these missing gates
before any real ingest or release.

## PR13 roadmap · indexed retrieval

The [hybrid retrieval experiment](hybrid/README.md) consumes the small
synthetic release after local activation. It tests ticket-isolated native
indexes, evidence discovery, original-page verification and an optional
visual comparison. The capacity seal has no retrieval authority. Keep the
[ingest](../../.agents/skills/ingest/SKILL.md) and
[review](../../.agents/skills/review-ingest/SKILL.md) roles separate.
A distinct adapter sends a verified synthetic atlas through the same
[normalized handoff](hybrid/README.md#qualified-import-boundary).
Neither flow enables deployment or general document import.
