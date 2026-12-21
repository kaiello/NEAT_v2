# Architecture and trust boundaries

[Requirements](spec.md) · [Contract](asset-contract.md) · [Console review](aws-console-checklist.md)

```mermaid
flowchart LR
  O[Approved operator] --> I[Ingest Lambda]
  O --> P[Index and promote Lambda]
  I --> S[(Private versioned S3)]
  I --> D[(DynamoDB build records)]
  P --> S
  P --> D
  U[Reader] --> A[REST API and Cognito]
  A --> Q[Search Lambda]
  A --> R[Source Lambda]
  Q --> D
  R --> D
  Q --> S
  R --> S
  P --> G[(Private Neo4j Community)]
  Q --> G
  R --> G
```

## Write side

One trusted deployment scope limits the object prefixes and state keys.
Operator-only invocation supplies a pinned manifest reference. Ingestion
checks original bytes and page labels, reads native or scanned pages, and
builds an immutable evidence index. A conditional completion record names
one exact artifact version and hash. Retries reuse that completion. A
losing or interrupted write may leave an unreferenced object version.
Without a completion it cannot be published.

The operator invokes the index function to verify the artifact, links and
source bindings and promote the chosen build. An atomic generation check
guards publication, access changes and rollback. A build has no authority
to grant access. Permissions live in deployment state, separate from the
document. Rollback retains current grants. The small pilot can read a whole
verified index in memory. Larger corpora need measured storage, latency
and indexing work.

## Native graph

The application graph port prepares one immutable projection and resolves
an exact key. Neo4j runs separately. Parameterized Cypher binds every hop
to the ticket for one scope, build, edition, generation and reader set.
Prepare before activating the pointer. A losing or abandoned projection
cannot be selected. Application checks match graph evidence against
the completed artifact. The transactional state store owns activation,
not graph relationships. Local trials start a disposable Community process
per run. A persistent, independently operated private endpoint with a
reviewed access boundary is required for a pilot. See [decisions](decisions.md).

## Read side

Only API Gateway should invoke the reader functions. Cognito verifies the
identity token. Check the intended issuer, audience and subject in the trusted
request context. Do not treat JSON claims supplied to a directly invokable
function as authenticated. There is no anonymous route. Restrict function
invocation and protect API ingress separately.

Search loads the current generation and checks the subject before reading
or scoring any candidate. One scope, edition and build supply the entire
answer. Exact matches may follow source-backed links. Text retrieval ranks
possible supports separately. An optional candidate interface cannot alter
grants, produce quotes or invoke commands.

Source resolves only a known evidence ID in the active snapshot. Even a
small range discloses document bytes, so it requires whole-document access.
A PDF fragment requests a viewer page. It cannot constrain file access.
A client must send authorization on each call. Recheck the active generation
and subject immediately before returning a response. Never issue a
long-lived direct storage URL.

## Local equivalents and bounds

Generate fixtures at runtime. Local immutable object versions and a transactional
state adapter stand in for versioned S3 and DynamoDB. Local calls provide
synthetic request contexts to the same handlers. They test policy logic,
not token validation by the deployed gateway. Native parsing and OCR stay
in the ingestion image. Reader and publication packages exclude those
dependencies. Limit the pilot to 3 MiB PDF bytes before Base64 and explicit
page, text and index budgets. Reject oversized inputs. There is no public
fallback for a large document. Review an authenticated alternative before
expanding this limit.

## Design provenance

This is a fresh implementation. It draws on the public
[GraphRAG starter](https://github.com/kaiello/di-graphrag-starter/tree/1f15f5ae0a7332583548c5f32aec1cd0b28a3386)
for filtering before retrieval, typed supported edges and reopening source
bindings. The brief supplied the exact-reference, immutable stage completion
and constrained-viewer requirements. No earlier Git objects, client source,
documents, figures or answers belong in this repository. Native text and
OCR follow the public [Docling](https://github.com/docling-project/docling-parse)
and [Tesseract](https://github.com/tesseract-ocr/tesseract) interfaces.

## Model boundary

The deployed path performs deterministic lookup. In local comparisons the
ranker sees only eligible strings and returns one score per candidate.
An approved routing experiment may propose a literal subject. Search can
accept that term only when it consumes the full lookup question. Other
proposals fall back to the deterministic parser. Neither adapter is part
of the two Lambda packages. The reader port accepts a validated proposal
and the developer [schema validator](../neat/router.py) rejects
unknown intent fields, nonliteral terms and malformed JSON.

For a future in-boundary OpenAI-compatible endpoint, use a separate
transport under explicit platform approval. Enforce a private endpoint
allow-list, a vetted weight revision and a no-egress policy. Reuse the
literal proposal parser and measure false routes before enabling it.
There is no production transport or external fallback. Keep the
developer-only model entirely outside that deployment.
