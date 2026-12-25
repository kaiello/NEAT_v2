# Card 16A · Format review after preflight

## R01, R04, R10 and R70 contract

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

* `identity` is `core.identify("source/v1", scope, document, edition, source)`
  from the approved inventory. Reuse the immutable `key`, `version` and
  `sha256` [source reference](../neat/store.py) under the same scope.
* `run` identifies the current authoritative preflight attempt, including
  its policy and inventory revision. A retry of the same observation
  keeps the same ID. A new assessment requires a new ID.
* `preflight` pins the SHA-256 of the current canonical outcome record.
  `review` pins the current independent decision record, or is absent.
  Only a separate qualified reviewer can supply the latter after checking
  the supporting evidence. A digest binds bytes. The trusted host must
  establish origin, independence, freshness and authority.

The two mock envelopes use [canonical JSON](../neat/core.py), at most
4,096 bytes each. These are observations of a gate, separate from the
existing task quarantine counts and immutable source receipts.

* `preflight/v1` carries `run`, `issuer`, `scope`, `document`, `edition`,
  `source`, `outcome` and `reason`. Accepted requires a null reason. Held
  requires `unsupported_format` or `inconclusive`. Unknown outcomes and
  reasons stay quarantined. Do not infer a reason from source contents.
* `format-review/v1` binds the exact `preflight` digest, distinct
  `reviewer`, `evidence` digest, `decision` and `replacement`. Decisions
  are `recommend_recheck`, `propose_replacement` or `quarantine`.
  Only a proposal carries a non-null replacement reference. It must
  identify different bytes at a distinct immutable version in scope.

## Operator boundary

The proposed queue holds only the pinned record and reason. Deduplicate
by preflight digest, append decisions to the prior observation and
recheck the current pins before acting. Keep originals, detailed evidence
and receipts private. No automatic retry or competing decision wins.

Request a qualified independent human format review or obtain an
authoritative replacement copy from the source owner. Verify provenance,
rights, scope, edition and source identity separately. A replacement
needs its own owner-approved inventory entry and normal preflight.
It cannot inherit approvals, satisfy the original's coverage requirement
or silently change a frozen denominator. Unresolved originals block
[full-corpus acceptance](build-plan.md#card-16a--legacy-pilot-and-staged-integration).
