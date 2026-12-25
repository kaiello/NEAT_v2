# Architecture and trust boundaries

[Requirements](spec.md) · [Contract](asset-contract.md) · [Console review](aws-console-checklist.md)

## Implemented local reader

Solid arrows show the default v3 path. Dotted arrows show the separate
[Card 8A experiment](card8a.md). Search can also clarify or abstain.

```mermaid
flowchart TD
  O[Pinned synthetic PDF and reviewed manifest] --> I[Ingest and publish locally]
  I --> S[(Versioned originals and active grants)]
  I --> G[(Neo4j evidence graph)]
  Q[Question and local identity] --> A[Check grants and pin generation]
  S --> A
  A --> K{Exact key?}
  K -->|Matching kind| V
  K -->|No| R[Rank eligible passages and check support]
  G --> V[Verify path and reopen original]
  R --> V
  V --> E[Quoted evidence]
  E -->|Whole-source grant| L[Physical page link]
  L --> B[Reauthorize source request]
  S --> B
  B --> P[Full original PDF]
  B --> T[Authorized range]
  O -.-> M[Bounded v7 inventory and separate review]
  M -.-> X[Check selected IDs and render verified original]
  P -.-> X
  X -.-> Y[Recheck grants and generation before returning pixels]
```

The [synthetic preview harness](../tools/assets8a/guard.py) opts into
[evidence-first selection](card7b.md) and verifies both source links. Preview requires full HTTP 200 PDF responses
with matching original digests. A byte range cannot supply a preview.
The [local preview](../tools/assets8a/preview.py) favors the whole page
when a crop is uncertain. If the harness expects two reviewed regions
and either check fails, it withholds both. See the [v7 receipt](card8a-paper.md).

## Format review boundary

**Implemented experiment.** The [offline checker](../tools/etl/disposition.py)
compares synthetic observations with trusted pins and an immutable
history of at most two entries per attempt. It returns a proposed
disposition. It cannot open a source, write a queue, issue a grant,
change a ticket or invoke ETL. The existing reader and preflight are
unchanged.

**Proposed operations.** This diagram describes the
[review contract](card16-format-review.md). The isolated queue and
trusted authority integration have no implementation or approval here.

~~~mermaid
flowchart LR
  I[Approved inventory identity] --> P{Existing preflight}
  P -->|Accepted| E[Canonical ETL with all checks]
  P -->|Held with reason| H[Isolated independent review]
  P -->|Missing or invalid| Q[Quarantine]
  H -->|Unresolved| Q
  H -->|Reviewed evidence| R[Still held pending a new authorized assessment]
  H -->|Proposed replacement| N[Separate identity and owner review]
~~~

Only a fresh canonical decision can admit a previously held identity.
A replacement must pass its own review and preflight. Neither proposal
alters the original or counts toward coverage.

## Proposed Lambda deployment

The diagram below describes the deployment target. Local checks do not
establish cloud operation. A future [portable registry](card8a-portable.md)
would pass a scoped pointer with the extraction profile, S3 version and
SHA-256 of the root, then read bounded page shards. The optional
[OpenMetadata projection](card8a-catalog.md) exports one record per
document version through a local test transport outside the query path.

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

A [schema 2 bundle](asset-contract.md#schema-2-bundle) shares one ticket
and one reader population. Ingest validates each original separately,
then resolves explicit links over the combined inventory. Two different
PDFs may both have a page 1. Their asset and evidence IDs include the
document binding. Reopening a bundle verifies **all** original digests,
checks the requested document against the evidence and returns bytes
from that document alone. The added cost is bounded by four PDFs per
bundle. This approach assumes the full bundle can be read on each request.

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

## Evidence selection

The unit of authorization is the entire active edition. Readers first
pass the scope, edition, generation and grant checks. Exact matches retain
priority. The [original selector](../neat/discovery.py) can identify literal terms in
a bounded lookup phrase and split up to three references joined with
`and`, `&`, `vs` or `versus`. Kind constraints restrict each clause.
An explicit destination request must agree with a declared relation.
Missing identifiers, prohibited interpretation or crop requests, and
unresolved comparison clauses do not produce a comparison.

For related retrieval, tokenize English letters and digits, remove lookup
words and compare the remaining distinct tokens to the approved quotes.
Require complete coverage or at least two matches covering two thirds of
the content words. Return only the strongest overlap, at most three seeds.
With local E5 enabled, cosine breaks ties before stable key order. Without
a qualifying lexical match, the original selector requires two or
more content tokens, cosine of at least 0.80 and a 0.03 lead over any
runner-up. These development thresholds are uncalibrated. They do not
establish whether the source can answer the question.

The [facet layer](../neat/facets.py) runs after the direct lookup.
It derives sibling names from two-word keys with a shared final noun.
A bare component can trigger clarification. It completes a shared noun
in a coordinated lookup only when both distinct entries exist. Comma
lists require two or three literal references. If a recognized clause
fails, the whole request abstains. Explicit exclusions in the forms
`X, not Y` and `X rather than Y` need two different, uniquely matched
items of the same type. Either a literal key or a contiguous phrase in
the caption can qualify. A similarity score cannot decide an exclusion.
For a one-subject `list of …` request, the table must beat the full
competitor set at the same cosine and margin before semantic fallback.
The parser does not resolve arbitrary negation, pronouns or implicit joins.

Only a known key advances to graph resolution. Recheck authorization
before and after each model invocation, reopen the same immutable original
and extraction, and require exact graph path equality for every seed.
A bad second path invalidates the whole result. Deduplicate evidence IDs
in first-hop order. Recheck the head before returning. The source handler
independently checks the active pin and full-source grant on every request.
A future partial-document access policy would require filtering both
rankers and graph hops at the finer boundary before truncating the result.

## Model boundary

The Lambda package performs deterministic lookup. In local semantic mode the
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

## Inventory routing

The R21–R24 path recognizes only entities from one authorized snapshot.
Structural cues may constrain types and documents. Preserve references,
reject unresolved codes and check exclusions against actual siblings.
Only separate independent targets. Anaphoric clauses share their source.
Evaluate count, measurement and time requirements against the selected
path. A numeric identifier cannot serve as a count.

Compare competing terminal assets on the validated projection. Neo4j
resolution must reproduce the selected hops and evidence before returning
any source. No question controls graph syntax. A scorer instance reuses
locally verified E5 weights with bounded passage caching. Only the optional
search image loads it via a read-only model directory. The existing
Lambda ZIP supports deterministic routing without weights. Ingest stays
the default image. All container exercises are local.

## Card 5d trust boundaries

The optional search image obtains the two verified E5 files only from a
dedicated build context. It uses the same scorer on a read-only root
without a host model mount. The handler checks identity before opening
model files. A failed configured model is an operational error. Index and
Source do not need a model. The original reader ZIP remains lexical.

The [operator pack](asset-contract.md#handoff-pack) is input to a local
CLI only. The verifier checks file boundaries and byte identity, creates
fresh local versions, retries ingestion, and publishes with test identities
to a disposable Neo4j Community graph. It compares Search paths to the
manifest, opens full and ranged Source responses, and verifies denials for
limited and unrelated readers. It then publishes empty grants at the next
generation and rechecks issued links. Emit aggregate counts only. A pack
cannot choose its own readers, graph connection or object store.

## Card 6 contextual retrieval

The verified active edition supplies typed names, labels and quoted lines.
A definition, comparison, caption or measurement request is checked against
that inventory. When a subject is mentioned inside another passage request,
only an eligible entry that mentions it may win. Field and row checks
precede the [two-channel ranking](decisions.md).
Ranking only proposes keys. The same parameterized Neo4j traversal,
original-source reopen, reader grants and generation checks apply.
No user-controlled ranker, model tools or generated conclusions enter the
reader. Every link points to a physical page in a specific original.

The recognizer uses bounded English patterns. It can miss paraphrases,
qualified names, complex rows and multi-clause questions. Similarity can
only distinguish among entries that survive the constraints. Measure the
cost of false abstentions separately from incorrect sources.

## Original-page requests

The active manifest supplies asset names, kinds, documents and ordered
evidence. Navigation language can select those fields. A request to open
a caption is different from a claim that the caption depicts an open
object. Recognize the command only in command position and check residual
modifiers against the same printed caption. A real continuation requires
a caption header on another page. Table rows are evidence within the
table, with no independent continuation status.

A redirect starts with its named source. A linked figure retains both
the original reference and the destination evidence. The reader checks
the complete path through Neo4j before offering links. Every source
request still checks the active build, generation, document, physical
page and grant. Figure lookup never grants access to an arbitrary page,
generates text, extracts a crop or interprets a graphic. These bounded
English rules can miss legitimate phrasing. See the
[navigation evaluation](acceptance.md#original-page-results).

## Card 6d selection boundary

Search authenticates the caller and pins the active head, then loads the
authorized projection. A request plan carries the qualifiers for each
target. Local recall scores bounded windows, individual captions and
header-plus-row passages. Candidates keep their asset and part identity.
A shortlist limits eligible roots. An explicit reference can expand only
along recorded relationships. A selector must account for every target
before a link is returned. The existing graph traversal, second source
snapshot and final release check remain mandatory.

The synthetic comparison runs in a separate operator tool. It assigns
opaque IDs within one authorized candidate set. It permits only an
enumerated disposition and IDs from that set. No credentials, source
locators, graph commands or generated prose can travel back into Search.
The model and hybrid share one proposal per question. Ranking and proposal
validity never establish a grant.
