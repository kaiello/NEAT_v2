# NEAT_v2 goal

**Client brief, paraphrased.** Help a reader of a technical manual find a
term, table or illustration and verify the answer on the correct original
page, even when the page is scanned or the illustration continues elsewhere.

A useful answer preserves the exact supported words, document edition,
printed label and physical viewer page. A redirect includes its evidence as
well as the destination. If the evidence only locates the parent illustration,
say so. A link to the original page does not establish a panel boundary or a
crop. Never explain what a diagram means or invent missing details.

## Decisions and scope

- The execution target is **Lambda only**. Use separate ingestion, publication,
  search and authorized source functions. Keep a local test path that exercises
  the same rules without cloud credentials.
- Start with one small, versioned PDF per release in one trusted scope. Support
  native text, English OCR, definitions, captions, figures, images and tables
  using an operator-reviewed manifest. Require explicit source support.
- Exact identifiers and explicit relationships come first. Measure lexical
  retrieval alongside optional local E5 candidates. Use a separate private
  Neo4j Community graph for typed traversal. See the [decisions](docs/decisions.md).
  An index score cannot establish a fact or an entitlement.
- The current pilot uses original synthetic documents only. Exclude real
  standards and client material, hosted production inference, public document delivery,
  a new UI, unconstrained question answering and production identity claims.

Only permissively licensed open weights are eligible. One developer-only
exception permits a capped DeepSeek Flash routing test with fixed fictional
questions. It can suggest a lookup. It cannot see documents or create evidence.
Keep this project private pending a rights and license decision.

## Gates

1. **Local pilot.** Pass all [acceptance cases](docs/acceptance.md) from a
   fresh project, including a real scanned page, independent original-byte
   checks, ambiguous identifiers and denial after rollback or revocation.
2. **Console review.** Record the decisions in the [operator checklist](docs/aws-console-checklist.md)
   privately. Reconcile region and identity. Owner approval is required before
   any cloud write, deployment, upload, account change or paid call.
3. **Handoff.** A second operator builds the pinned revision, supplies an
   independently authored synthetic pack and truth set, reproduces the gates
   and records misses and assisted steps. A working local pilot alone cannot
   establish production readiness.

Use the [requirements](docs/spec.md) and [build cards](docs/build-plan.md)
to evaluate proposed changes. Preserve prior evidence when those change.
