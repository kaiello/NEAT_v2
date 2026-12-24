# Page-sharded ingestion experiment

**Decision pending.** This is an isolated synthetic rehearsal for R01–R04,
R07–R12, R15, R17, R20, R22–R23 and R61–R67. It cannot accept a PDF
path, import a corpus or grant cloud authority. A licensed original needs
separate explicit corpus and environment approval. No production reader,
frozen fixture, engineering manifest, verifier or deployment changes.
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
  A rejected run reports missing or quarantined tasks without raw errors.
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
input plan digest and E5 mode. Check active source rights before reading
the private release for active review. Keep candidate metadata internal.
