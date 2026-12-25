---
name: blind-eval
description: Prepare or audit a one-shot NEAT evaluation of frozen Search and Source against independently held truth. Use for aggregate scoring controls or a public synthetic rehearsal.
---

Read the [Card 15 contract](../../../docs/card15.md) and
[baseline prerequisites](../../../docs/build-plan.md#card-15--corpus-and-independent-evaluation).
Keep the operator, caller and evaluator boundaries below. Never open or
paste held material into this session.

## Public rehearsal

From the repository root in a fresh Linux process with the
[offline dependencies](../../../tools/etl/hybrid/README.md#offline-reproduction),
exercise the existing public book on the disposable archive launcher.

```sh
python -B -m tools.indexed.rehearsal blind-eval
```

Check exit zero, `synthetic=true`, `status=passed` and the contract
counts. Each reopening covers both full and range bytes. This public
regression has no sealed inputs or blind acceptance authority.

## Independent run

1. Require separate evaluation approval and an independently accepted
   [validation receipt](../validate-corpus/SKILL.md) for the same original,
   edition and release. Require an approved isolated local runner with
   explicit indexed runtime, authenticated caller, no external calls or
   payload logging, and a durable one-use record. Stop before access if
   any prerequisite is absent. Never use the public CLI or synthetic
   claims for this step.
2. Freeze candidate commit and tree, dependencies, model, adapter,
   configuration, release and grants, source pins, harness, scorer,
   thresholds, failure policy and output schema before unsealing. A
   separate author prepares fresh ordered questions and original-backed
   truth disjoint from development and prior packs. The custodian pins
   their separate digests, pairing, order and counts independently of
   the implementation team. Verify the sealed package against the handoff
   without reading its contents. Reject drift, overlap or prior consumption.
3. The custodian must atomically and durably mark the sealed pack consumed
   for those pins **before first access**, including concurrent attempts.
   No retry, resume, substitution or discarded failure. On interruption
   retain the failed run and require a fresh independent pack and approval.
   No author or developer operates the caller or sees item-level results.
4. The isolated caller receives only the next question and approved
   edition and generation. Authenticate out of band. Submit each once to
   Search with the pinned runtime. Keep truth, keys, expected routes,
   labels and scoring out of requests. Seal responses in order before
   scoring. Only the independent evaluator joins them to truth. Apply
   the [citation checks](../../../docs/card15.md#citation-checks) to every
   returned link, including context, wrong and extra results.
5. Keep the frozen denominator. Count exact matches over all items and by
   expected support, clarification and abstention. Require the exact
   disposition, ordered selections, routes and typed evidence. Require
   exact clarification choices or empty abstention as appropriate.
   Count related results, unsupported claims, missing or surplus evidence,
   duplicate or missing links, page errors, full and range matches over
   attempted and expected reads, denials and execution failures separately.
   Never credit withholding, timeout, missing output or errors as abstention.
6. Preserve the private receipt, consumption proof and all failures.
   Compare against the predeclared rules. Incomplete evidence, access
   failure, disclosure or unsupported claims block acceptance. Return
   only approved aggregates with denominators and gate status after
   independent review. Suppress revealing slices and differences. Never
   return cases, identifiers, artifacts, digests or per-item scores.
   Never tune on held feedback or reuse the pack for a changed candidate.
