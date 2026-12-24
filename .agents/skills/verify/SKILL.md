---
name: verify
description: Verify an exact NEAT_v2 revision for a synthetic engineering handoff, CI or review.
---

1. Read [AGENTS](../../../AGENTS.md), [goal](../../../GOAL.md), the relevant
   specification, [board](../../../docs/board.md) and [R69](../../../docs/cloud.md).
   Obtain the approved SHA and tree independently. Confirm the feature
   parent and lane. Use a full, clean public checkout. Keep the receipt
   outside it.
2. From the root, use `python3 -I -B -S tools/verify.py --offline --expect "$SHA"`
   for CI. For a focused change, reproduce its failure, then check the fix
   in isolation. Review the exact candidate before a full replay. For failures
   in original PDF identity use the [scan checks](../../../docs/cloud.md#reproduce-the-scan-checks).
3. For authorized Cloud A or fresh task B, check the Linux prerequisites
   and run `python3 -I -B -S tools/verify.py --expect "$SHA" > ../receipt.json`
   once per candidate per lane, choosing a new output name. Never use a
   warm cache for a clean rebuild claim. Preserve the first failure.
4. Compare the receipt to the reviewed source, pins and expected counts.
   Check expected and observed packages, graph identity, method digests,
   smoke, original PDFs, synthetic input hashes, Stage pin, E5 calls,
   readbacks, denials,
   rollback, skips and exits. Report each unrun gate. A CI pass, prepared
   cache or prior receipt cannot certify a new runtime. Verify a clean
   checkout and removal of owned disposable containers.
5. Stop on provenance drift, failed gates or missing authority. Keep the
   independent Card 6d no-go visible. No real data, remote endpoints for
   retrieval, paid models, held evaluations, merge, deployment or publishing.
