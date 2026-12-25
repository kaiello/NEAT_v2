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
