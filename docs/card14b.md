# Card 14B · release and original registry

Local synthetic development only. Keep all R70 measurements, limits and
reader paths. No question selection, scoring, deployment or hosted inference.

* **R04** Verify all shard and artifact versions first. In one SQLite
  transaction complete the run seal and build registry together. An abort
  during the second insert must leave both absent. Ordinary ingest retries
  may reuse immutable pre-completion objects. A completed retry verifies
  without writes. Refuse a missing side, changed reference, invalid version
  or damaged finalized object. Never infer completion from a staged build.
* **R04/R07/R11/R15** In the integrated Neo4j + E5 release, prepare the
  candidate graph and ticket-specific indexes under the previous head
  (or no head). Check ONLINE schemas, exact projected records and authorized
  graph membership before the sole conditional head write. No scoring
  during staging. A failed index, ineligible projection or stale writer
  must leave the current generation usable. Repeat on rollback, with a
  fresh ticket and current permissions. The separate capacity experiment
  must obey the same order on its own head. Keep the graph double and
  lexical release paths available.
* **R01/R03/R42/R51/R52/R61–R67** Expose a source-authorized registry
  view keyed by the reader's exact evidence IDs. Distinguish logical asset,
  occurrence, ordered part role, owning table caption, reviewed region,
  immutable source revision and activation generation. The reviewed table
  caption and rows share a physical occurrence. Each row has its own evidence
  ID. A caption-only anchor cannot establish an image boundary. Preserve
  the existing stored release format, including absent layout candidates.
  Derive a [normalized bundle](card14b-bridge.md) from verified originals
  without changing the reader's link IDs. Keep reader markers and support
  [verified printed folios](card14b-folio.md).
* **R05–R08/R43/R70** Preserve original and destination documents on
  explicit redirects. Distinguish suggestions and branching ambiguity.
  No automatic link from an unreviewed signal. Check moved continuations,
  distinct objects on a page, counted row versus header and sibling row,
  full and range reads, revoked access and stale releases. Card 14A owns
  selection of matching and contextual evidence in Search. Legacy response
  and input bounds do not change.

Exercise the ordinary CLI and handlers, plus failure injection at SQLite
and Neo4j boundaries. Only the upstream adapter can verify a normalized
bundle against originals. Its digest alone never grants reader access.

## Additional compatibility controls

Before dispatching new tasks or returning a plan, reject incomplete
lookup pairs and any attempt to recreate a known active or predecessor
release. A native rollback must preserve source revocation. A trusted
builder can check its staged projection even with no source readers.
That capability cannot score questions or issue links. Only the reviewed
T7 fixture supplies cells. Preserve unannotated rows as whole quotes,
and retain unnumbered captions as printed anchors without geometry.
For v2 references only, allow the reader's ASCII case variant of a
reviewed target while preserving its exact printed span. Redirects and
qualified/v1 retain literal matching.

For an ordinary release, feed the registry's route projection and the
active engine directly to the qualified resolver. Preserve the reader's
original build, evidence IDs and ticket when checking printed edges in
Neo4j. The separate import of a canonical bundle creates distinct IDs.
Do not issue a reader link with a normalized import ID.
