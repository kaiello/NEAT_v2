# NEAT_v2 goal

**Client brief, paraphrased.** Help a reader of a technical manual find a
term, table or illustration and verify the answer on the correct original
page, even when the page is scanned or the illustration continues elsewhere.

A useful answer preserves the exact supported words, document edition,
printed label and physical viewer page. A redirect includes its evidence as
well as the destination. If the evidence only locates the parent illustration,
say so. A link to the original page does not establish a panel boundary or a
crop. Never explain what a diagram means or invent missing details.

Readers may ask natural-language questions about the active manual.
Return source passages, page links and named alternatives. For comparisons,
present each supported passage separately. A related passage can help a
reader without resolving the question. Never promise an answer to every
question. Ask for a more precise identifier or abstain when support is
missing. See [semantic retrieval requirements](docs/spec.md#semantic-retrieval).

## Decisions and scope

- The execution target is **Lambda only**. Use separate ingestion, publication,
  search and authorized source functions. Keep a local test path that exercises
  the same rules without cloud credentials.
- Use a small versioned PDF or a bounded bundle of related PDFs in one trusted scope. Support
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
The upstream repository is public. Share only reviewed source, documentation and
synthetic development checks. Keep sealed evaluations, private receipts
and build artifacts local. Public visibility does not grant a project license or clear redistribution.

## Second corpus review

Test the same search path against a fictional optical bench guide and a
separate service atlas. A term may redirect to another original in the
same release. Preserve the exact source of each step. Require clarification
for ambiguous names. Report every unsupported part of a request by
abstaining on the whole request when complete coverage is unavailable.
See [the bundle requirements](docs/spec.md#second-corpus).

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

## Card 5c review

Route requests using the active inventory and printed evidence. A mention
of an event cannot establish its duration. Analyze compatible units, linked
evidence, repeated targets and explicit exclusions before returning a source.
Exercise a three-original [Relay](docs/spec.md#local-language-routing)
edition with a scanned image under a native page marker. Keep the older
selectors and their measurements for comparison. The optional search
image runs the approved E5 model locally. No live inference or deployment.

## Card 5d review

A count must describe the requested row. A redirect must start and end in
the named documents. An offline semantic search image must carry and
verify its own approved model. Use the four-PDF [Valve exercise](docs/spec.md#local-handoff)
and [operator pack](docs/asset-contract.md#handoff-pack) to check these
requirements. Count an unmet required positive as a failed handoff even
when every returned link is correct. An engineering rehearsal still
leaves the second operator's independent Gate 3 review outstanding.

## Card 5e local freeze

Measure whether ordinary changes in wording preserve evidence boundaries.
A supported handoff requires complete expected results, exact authorized
reopens and revocation. Preserve failed measurements and distinguish a
local archive replay from a clean offline rebuild. The [R29–R32 gates](docs/spec.md#paraphrase-safety-and-handoff-replay)
use synthetic regressions. A separate model supplied a post-freeze pack.
Independent operator validation remains open.

## Card 6

Help readers distinguish a term from the passage, caption or table that
mentions it. Prefer a focused clarification or abstention when qualifiers
or facts are missing. Preserve exact source links and report retrieval and
readback separately. See [R33-R36](docs/spec.md#card-6-contextual-evidence)
and the [post-freeze results](docs/acceptance.md#card-6-results).

### Locate the original

A reader can ask for a figure's original pages or its printed caption.
Return ordered, authorized evidence and exact page links. A request to
infer what an image depicts, guess a missing feature or crop a panel
still requires abstention. See [R38-R40](docs/spec.md#original-page-navigation)
and [R41](docs/spec.md#r41-visual-navigation-completeness).

## Card 6b

A measured value must be supported by the requested row. Verify the
document of the entry as well as the destination of a link. Preserve
ordinary requests for a verbatim caption or an original page without
interpreting an image. See [R42-R45](docs/spec.md#card-6b-safety-and-navigation).

## Card 6c

Return all and only the evidence requested. Clarify a shared name or
caption before showing sources. Keep the printed qualifications on each
request and withhold unsupported details, even for an exact asset name.
[Card 6c](docs/card6c.md) tracks the review gate and remaining evidence.

## Card 6d

Find the evidence for each requested detail before choosing a route.
A number on a different row cannot support a request. Keep long passages
and every original continuation available. The approved [public comparison](docs/card6d.md)
may send bounded synthetic candidate excerpts and fictional questions to
DeepSeek Flash. No real documents or hosted selector in the deployed path.
