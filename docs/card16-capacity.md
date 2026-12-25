# Card 16A · Bounded synthetic corpus experiment

R01–R04, R07, R11, R61–R67, R70 and R71. This is a local experiment
on self-authored PDFs. Actual ingestion still requires the Card 15
baseline and [source approval](build-plan.md#card-16a--legacy-pilot-and-staged-integration).
Keep the full-corpus and both evaluation gates ahead of any Lambda work.

## Constraints

* [Ordinary ETL](../tools/etl/pipeline.py) plans at most 16 pages total.
  Its [join](../tools/etl/registry.py) and [reader](../neat/core.py) allow
  16 pages per original, up to four documents and 128 assets. The store
  allows 3 MiB per object. This path and its publication keys stay unchanged.
* The [single-atlas trial](../tools/etl/capacity.py) stops at 192 pages
  and 16 MiB. Qualified v1/v2 independently allow 192 pages total, up
  to four documents and a 16 MiB canonical manifest. Keep both intact.
* [Portable inventory](../tools/assets8a/portable.py) accepts a 1,024-page
  original in windows of 16. Keep the parser's 64 MiB input limit,
  64 KiB roots, 2 MiB page shards, geometry and per-page limits.
  Never split an original into new source identities, renumber physical
  pages, or promote a candidate region.

## Acceptance boundary

Use a separate opt-in qualified/v3 staging profile. One scope and edition
share one approved immutable manifest. The physical-page budget is two
maximum-size portable originals, 2,048 pages total. At most sixteen
documents bound source checks per snapshot. Keep the existing limits of
2,048 logical assets, 4,096 parts and 4,096 printed links **across the
release**. Cap the approved manifest at a single local object. Reject
duplicate documents, colliding names, incomplete approvals and overflow
before any release becomes visible. Do not split, normalize or rename
conflicting keys to fit. Reject unsupported geometry and unverified cells.

1. Independently pin canonical manifest bytes, every original key, version,
   length and digest, page count, ordered transcript digest and reviewed
   assets and links. Each job receives one bounded original. Check every
   physical page, label, extraction method and ordered line against the
   transcript commitment. Preserve unindexed lines in the page packages.
   Match each reviewed evidence anchor exactly. Require every discovered
   caption to have its correct approved occurrence. Reconcile adjacent
   continuations across windows without modifying the portable packages.
2. Checkpoint ordered immutable windows. Resume by verifying completed
   work. Bind document receipts under one final corpus seal. Reject
   damaged or missing completed artifacts without repair. Do not activate
   a partial corpus or alter the ordinary release, registry or grant keys.
3. Reopen the approved originals and compare the complete staged
   projection before indexing. Only the disposable synthetic graph may
   expose an experimental ticket. Require exact ONLINE membership before
   conditional activation. Exercise Search and Source with independently
   checked physical pages, quotes, full and range bytes and denial after
   grant changes. Keep reader delivery budgets and legacy payload limits.
4. Test both Python modes, original identity drift, missing pages,
   interruption, over-budget input and compatibility. Measure a benign
   full-volume ingest, wall time, throughput and peak resident memory.
   Count original pages separately from indexed pages. State explicitly
   which stages and sizes ran. This is neither a capacity promise for a
   denser corpus nor an acceptance result for private data.

## Operational boundary

[Staging](../tools/etl/volumes.py) takes a trusted, independently
approved digest of the canonical manifest and a bounded lookup of each
exact original. The caller must bound bytes before allocation. Use v2
document fields plus byte `size` and `transcript` in each document. The
transcript is SHA-256 over canonical JSON arrays of physical page number,
label, method and ordered line texts, each followed by one LF. The pin
must come from review. Hashing a candidate cannot prove a complete owner
inventory. The [rehearsal](../tools/etl/volume_smoke.py) constructs its
own expected lines and anchors from a fixed synthetic design.

Process one original at a time. Each job binds the parser profile,
approval digest and document name. Each window has its own immutable
checkpoint, with physical shards isolated between approvals. Retry the
same plan after interruption. A completed corpus needs one conditional
seal write. Full replay verifies every window without parsing or writing.
A new approval starts new jobs. Keep one builder and immutable storage.

The [disposable graph probe](../tools/etl/volume_probe.py) requires
all originals to fit the existing **3 MiB each** for Search and Source.
Larger originals can pass inventory up to 64 MiB but block activation.
Keep them whole. A separately reviewed, authorized large-object readback
path is required for those originals. No truncation or split PDF fallback.
The probe replays all pages before indexing and before each ticket
switch, including grant rotation. Requests check the current grant,
pinned manifest and receipts, graph membership and exact original bytes.
They do not reparse all page packages. The probe never writes ordinary
HEAD, rollback or registry state.

The qualified loader batches 30 texts at a time. Vectors, the index
projection and graph membership checks still scale with the full bounded
release. A snapshot can reopen all originals. Index only reviewed anchors.
Preserved transcript lines do not by themselves certify asset coverage.
Repeated logical keys, mixed editions, unsupported regions, unresolved
captions, overflow and missing originals block this profile. Require
separate design and review before attempting larger or denser releases.

## Synthetic evidence log

Base `797d6d514021c1c9091779ba8678390020eb2338`. Runtime
`1dd2c27a943d0e538ad4cc89453f8f76e33506d0`, tree
`1064bfcd392cf7b073c117acf8ea6d2ce2ae04c6`. The next two commits
add tests only, ending at `f1ddfff811325b595ad2d7c473f439d5cb07d864`.
Use the same Linux x86-64 [pinned versions and offline inputs](card14b-acceptance.md#reproduction).
Run in a clean checkout with local Neo4j and E5 already staged.

~~~sh
export HF_HUB_OFFLINE=1 AWS_EC2_METADATA_DISABLED=true TOKENIZERS_PARALLELISM=false
export OMP_THREAD_LIMIT=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -B -m unittest -v tools.etl.hybrid.test_volumes tools.etl.test_volumes tools.etl.test_capacity.Windows tools.etl.test_registry
python -B -m unittest -v tools.etl.test_completion tools.etl.test_view
python -B -I -S tools/verify.py --offline --expect "$(git rev-parse HEAD)"
export NEAT_RANK_TEST=1
python -B -m tools.etl.volume_smoke --full --native
python -B -O -m tools.etl.volume_smoke --native
~~~

At `f1ddfff`, repeat both unittest commands with `-O`. Each mode
passed 19/19 capacity, inventory and registry tests and 6/6 completion
and reader checks. A synthetic 3,935,058-byte PDF staged and replayed
but could not activate. Two same-page figures and a continuation over
pages 16–18 matched a contiguous extraction. Omitted and altered
occurrences failed. The offline verifier passed 54/54 controls in
each mode and 22/22 reader checks.

| Measurement | Normal at 1dd2c27 | Optimized at 388acf8 |
| --- | ---: | ---: |
| Synthetic originals × pages | 5 × 400 | 5 × 17 |
| Windows | 125 | 10 |
| Staged pages / indexed pages / E5 passages per ticket | 2,000 / 2,000 / 2,000 | 85 / 85 / 85 |
| Stage seconds | 29.990 | 8.082 |
| Stage pages per second | 66.69 | 10.52 |
| Full replay seconds | 0.996 | 0.078 |
| Graph exercise seconds | 166.639 | 71.292 |
| Peak parser child RSS in KiB | 115,040 | 110,052 |
| Peak Python parent RSS after graph in KiB | 549,416 | 485,156 |

Each run verified two ONLINE full-text/vector pairs, one grant change,
five Search results, five full and five range readbacks, and seven
denials. Probes covered the first and last originals. Graph time includes
startup, preparation of both tickets, replay, handlers and shutdown.
Peak RSS uses Linux `getrusage` per process and excludes Java. Fixtures
have one short native text asset per page. Shared-host timings are
observations only. No optimized full-volume, dense OCR, Windows, actual
migration, legacy or fresh NLQ evaluation, CI or cloud release ran.

### Prior gaps retained

The initial controls found missing roadmap edges and volume support.
The first full synthetic run at `454ddad` passed readbacks, but two
subsequent regressions failed. Separate reviews shared package storage,
and activation could miss damaged page shards. Both controls now pass.
An intermediate parallel suite at `388acf8` stopped one of 24 tests
before the simulated competing completion reached its hook. The cause
was not established. Both isolated repeats above passed. An intermediate
optimized offline verifier also correctly refused a moving checkout
during source recheck. Preserve these results and require independent
review of the exact candidate before adoption.

The two negative controls ran on `7d229e669764370b2d75a70b33e90cabe10861e3`.
The [local edition and streaming experiment](card16-editions.md)
preserves these results and the original delivery ceiling.
