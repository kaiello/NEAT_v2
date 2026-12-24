---
name: ingest
description: Stage or retry NEAT synthetic page ingestion. Use for a requested local rehearsal or a separately approved local activation or rollback.
---

Read `tools/etl/README.md` and use its prepared Python 3.12 environment
at the repository root. Confirm the requested source is the generated
`bench` bundle, edition `r1` or `r2`. Confirm the run name, expected
generation and whether the pinned offline E5 pair is required. Stop on
any other input, private corpus, remote target or missing approval.
Never import files, fetch models, call a service or interpret a figure.

For the first synthetic run in a fresh checkout, inspect the plan, then
execute the same plan. Substitute only the agreed controls. If using
`--e5`, use it on both commands. Retry the identical command on a transient
failure. Never edit the private store or ignore a failed check.

```sh
python -B -m tools.etl ingest --run first --edition r1 --expected 0 --workers 2 --plan-only
python -B -m tools.etl ingest --run first --edition r1 --expected 0 --workers 2
```

Report the pinned source revision, run, counts and release digest.
Stop for independent `review-ingest`. Ingestion grants no publishing rights.

Only on separate explicit operator authorization of the exact reviewed
digest, run and generation, activate in the private local graph double.
Use the approved SHA-256 supplied by the operator. Never infer approval
from the ingest output. A rollback also needs explicit approval for the
prior run at the current generation and the `--rollback` flag.

```sh
python -B -m tools.etl publish --run first --expected 0 --approved "$APPROVED_SHA256"
```

Return the new generation for active review. Do not deploy or upload.

For R70, include the tree and exact CLI options in the handoff. Keep the
separate native index comparison and its receipts outside this procedure.
A successful rehearsal establishes no corpus rights or release approval.
