---
name: validate-corpus
description: Reconcile one approved NEAT original and edition with its read-only release, indexes, grants and source bytes before a blind baseline. Use for a validation receipt or public synthetic rehearsal.
---

Read the [Card 15 contract](../../../docs/card15.md) and
[gate order](../../../docs/build-plan.md#card-15--corpus-and-independent-evaluation).
Choose **one** scope. Never substitute a rehearsal for missing authority.

## Public rehearsal

In a fresh Linux process at the repository root with the
[offline dependencies](../../../tools/etl/hybrid/README.md#offline-reproduction),
run the fixed synthetic bundle on the disposable archive launcher.

```sh
python -B -m tools.indexed.rehearsal validate-corpus
```

Only this example builds indexes and rotates synthetic grants. Require
exit zero, `synthetic=true`, `status=passed` and the contract counts.
Report the initial ticket separately from lifecycle reads. Keep the
disposable PDF renderer out of shared processes.

## Authorized validation

1. Require owner approval for the source, rights, environment and test
   identities. Obtain independent pins for one immutable original,
   edition, version and SHA-256, reviewed extraction and link inventory,
   release, code and model. Require a separately prepared active ticket
   and a reviewed local runner with an explicit read-only indexed runtime.
   Stop before access if anything is missing. Never use default handlers,
   synthetic claims or the rehearsal for a private source. Never ingest,
   build, publish, repair or change grants.
2. Through the runner compare the complete active head with the approved
   scope, edition, build, generation, ticket and read and source grants
   before and after I/O. Check original bytes independently. Reconcile
   the registry snapshot with the reviewed manifest in both directions.
   Compare logical assets, physical occurrences, ordered parts, exact
   quotes, extraction method, physical page, printed label and anchors.
   Distinguish same-page objects, continuations and rows sharing a table
   header. Require independent evidence for every cell or reviewed region.
3. Verify native index readiness and membership read-only. For the bundle
   adapter use `rt.indexed.current(subject)`, `rt.indexed.adapter.snapshot(subject)`
   and `rt.indexed.adapter.engine.verify()`. Reconcile source,
   asset, part and typed directed edge sets including empty sets. Count
   original pages separately from indexed pages. Check model revision,
   vector dimensions and counts, expected index types, ONLINE state and
   exact ticket membership before candidate selection. Equal totals alone
   cannot establish identity.
4. Exercise authorized Search and Source through the reviewed runner
   using non-held probes. Apply the [citation checks](../../../docs/card15.md#citation-checks)
   to every result. Require ambiguity or abstention for unresolved or
   unsupported requests. Exercise readers without Source permission,
   absent and revoked identities, wrong editions, stale tickets and
   altered links. Require `404 withheld` without evidence or PDF bytes
   for denied Search and full and range Source calls. Compare authorized
   controls in the same session. Use
   independently supplied before/after revocation evidence. Never rotate
   real grants. An error, timeout or invalid range cannot prove denial.
5. Record the [private receipt](../../../docs/card15.md) with expected,
   observed, missing, extra and mismatched totals for each inventory,
   coverage of each probe class, readback pairs, denials, failures,
   skips and quarantine. Withhold on any drift, unverified item, leak,
   substitution, unsupported claims or incomplete coverage. Hand off
   to an independent reviewer. Validation grants no evaluation permission.
