---
name: review-ingest
description: Inspect a staged or active NEAT synthetic ETL release read-only. Use to verify shards, provenance, asset entries, graph paths and exact source reads before reporting a recommendation.
---

Read `tools/etl/README.md`. Confirm the source revision, private local
synthetic run, edition, scope, generation and pins against the handoff.
Use the prepared repository environment. For a staged run use only the
first command. Use the second only after separately authorized activation.
Replace `first` with the requested run name.

```sh
python -B -m tools.etl review --run first
python -B -m tools.etl review --run first --active
```

Check exit status and digest against the handoff. Report document,
page, OCR, asset, evidence and entry counts, required shard count,
quarantine, vector and candidate counts. Confirm the CLI verified the
complete manifest, unique ordered tasks, hashes, entry IDs, geometry,
physical and printed pages, continuations and original replay.
Record graph reconciliation and full and range citation readback only
for a successful active check. Label the persistent CLI graph a double.

Withhold a recommendation on any discrepancy, missing or duplicate
shard, failed task, stale grant or incomplete active readback. A box
candidate confers no crop permission. Never interpret a figure, alter
the store, run ingestion, repair data, approve, activate, roll back,
upload or contact another system. Report the result for human decision.

For R70 index review, compare the supplied local receipt with the exact
revision, tree and independent expectations in `docs/pr13.md`. Require
ONLINE indexes and matching scope, edition, generation and grants before
each lane's first candidate limit. Check mixed-edition raw results,
typed paths, exact source reopenings, clarifications and abstentions.
Separate the three-result ranking from the eight-key delivery check.
Record visual skips explicitly. Withhold index acceptance if the receipt
is missing or differs. A graph double alone cannot demonstrate native
index behavior. Do not run the separate index build during review.
