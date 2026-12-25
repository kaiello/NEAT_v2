# Card 16A · Format review after preflight

## R01–R04, R07–R08, R10, R17 and R70 contract

The approved work is a source-free rehearsal of the handoff. No actual
format review, compatibility implementation or ingestion is approved or
validated. Keep every existing hold in place. The ordinary preflight and
[canonical ingest controls](../tools/etl/README.md) remain mandatory.

| Current canonical outcome | Independent record | Advisory route |
| --- | --- | --- |
| Accepted, no reason | None | `canonical_etl` through the unchanged entry point and all its checks |
| Held, explicit reason | None | `independent_review` in an isolated queue |
| Held | Reviewed evidence recommending another assessment | `held_for_recheck` pending separate approval and fresh canonical preflight |
| Held | Proposed replacement with separate provenance | `held_replacement` for separate intake, original still held |
| Held | Quarantine decision | `quarantine` |
| Missing, stale, conflicting or invalid inputs | Any | `quarantine` |

No route grants access, starts a job or promotes a source. Never use a
review recommendation, an operator flag or a different reader's result
as preflight acceptance. A new accepted result requires the canonical
gate on that exact identity. Retain the earlier record.

## Receipt boundary

Use one trusted, current snapshot per decision. The host supplies four
pins separately from the records. Never derive the expected pins from a
submitted record. Tests use mock pins only.

* `identity` is `core.identify("source/v1", scope, document, edition, source, size)`
  from the approved inventory. Reuse the immutable `key`, `version` and
  `sha256` [source reference](../neat/store.py) under the same scope.
  Bind the exact positive byte count. Equal bytes at another version
  still require their own evidence. No input size limit changes.
* `run` identifies the current authoritative preflight attempt for one original, including
  its policy and inventory revision. A retry of the same observation
  keeps the same ID. A new assessment requires a new ID.
* `preflight` pins the SHA-256 of the current canonical outcome record.
  `review` is absent or supplies the authorized reviewer's ID and digests
  of the decision record and independently verified supporting evidence.
  The trusted context establishes the reviewer's role for this exact
  case. An ID declared inside the record grants no authority.
  A digest binds bytes. Only a trusted host can establish the origin,
  independence, freshness and authority of these records.

The two mock envelopes use [canonical JSON](../neat/core.py), at most
4,096 bytes each. These are observations of a gate, separate from the
existing task quarantine counts and immutable source receipts.

* `preflight/v1` carries `run`, `issuer`, `scope`, `document`, `edition`,
  `source`, `size`, `outcome` and `reason`. Accepted requires a null reason. Held
  requires `unsupported_format` or `inconclusive`. Unknown outcomes and
  reasons stay quarantined. Do not infer a reason from source contents.
* `format-review/v1` binds the exact `preflight` digest, distinct
  `reviewer`, `evidence` digest, `decision` and `replacement`. Decisions
  are `recommend_recheck`, `propose_replacement` or `quarantine`.
  Only a proposal carries a non-null replacement reference. It must
  bind an independent `source` and `size` for the same scope, document
  and edition. Require a distinct immutable object version and digest.
  Other documents or editions need their own separate owner decisions.

## Immutable decisions

A run has at most two immutable entries, the preflight pins followed
only for a hold by the independently reviewed pins. Keep both canonical
records and evidence in their respective trusted archives. A new run
never overwrites a prior one. The offline `plan` function returns an
advisory route and proposed immutable history. Invalid input returns
`quarantine` with no proposal. An explicit valid quarantine decision
retains both entries. No call stores anything or issues a ticket.

A future host must recheck authority, current pins and the exact recorded
history before conditional append. An identical retry against the
current length adds nothing. Reject a stale expected length, changed receipt in an
occupied slot, missing predecessor, reordered history or new decision
on a closed case. Keep invalid submissions outside the trusted history.
Quarantine on discrepancy and preserve the active generation, tickets,
grants, source references and prior decisions on every failure.

## Operator boundary

The proposed queue holds only the pinned record and reason. Deduplicate
by preflight digest, append decisions to the prior observation and
recheck the current pins before acting. Keep originals, detailed evidence
and receipts private. No automatic retry or competing decision wins.

Request a qualified independent human format review or obtain an
authoritative replacement copy from the source owner. Verify provenance,
rights, scope, edition and source identity separately. A replacement
needs its own owner-approved inventory entry, independent review and
normal preflight. Reconcile each approved identity as accepted, held
or quarantined. Record missing or conflicting rows explicitly. Count
none of these statuses as proof of ETL completion or source coverage.
A replacement cannot inherit approvals, satisfy the original's coverage
requirement or change a frozen denominator. Unresolved originals block
[full-corpus acceptance](build-plan.md#card-16a--legacy-pilot-and-staged-integration).

The [local page boundary](card16-local-pages.md) and
[edition and original delivery controls](card16-editions.md) are unchanged.
No evidence, grant, index, activation, publication or Source handoff can
be created by this workflow. The [engineering board](engineering.md)
records synthetic evidence separately from adoption.
