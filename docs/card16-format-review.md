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

Use one trusted, current snapshot per decision. The host supplies the
following pins separately from the records. Never derive the expected pins from a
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
* `review` is absent or supplies the authorized reviewer's ID and digests
  of the decision record and independently verified supporting evidence.
  The trusted context establishes the reviewer's role for this exact
  case. An ID declared inside the record grants no authority.
  A digest binds bytes. Only a trusted host can establish the origin,
  independence, freshness and authority of these records.

Both mock envelopes use [canonical JSON](../neat/core.py), at most
4,096 bytes each, with a fixed `schema` and the exact fields below. These are observations of a gate, separate from the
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
current length adds nothing and must not dispatch work twice. Reject a
stale expected length, changed receipt in an occupied slot, missing predecessor, reordered history or new decision
on a closed case. Keep invalid submissions outside the trusted history.
Quarantine on discrepancy and preserve the active generation, tickets,
grants, source references and prior decisions on every failure.

## Operator boundary

The proposed queue holds only the pinned record and reason. Deduplicate
by preflight digest, append decisions to the prior observation and
recheck the current pins before acting. Keep originals, detailed evidence
and receipts private. Do not retry automatically or resolve conflicts by arrival order.

Request a qualified independent human format review or obtain an
authoritative replacement copy from the source owner. Verify provenance,
rights, scope, edition and source identity separately. A replacement
needs its own owner-approved inventory entry, independent review and
normal preflight. It cannot inherit approvals, satisfy the original's
coverage requirement or change a frozen denominator.

Reconcile one current disposition per distinct approved identity against
the frozen inventory. Separate accepted, held, quarantined and missing
rows. Flag unexpected entries, duplicate identities and conflicting
receipts. Preserve each hold even if another version has the same bytes.
A disposition proves neither ETL completion nor source coverage.
Unresolved originals block
[full-corpus acceptance](build-plan.md#card-16a--legacy-pilot-and-staged-integration).

The [local page boundary](card16-local-pages.md) and
[edition and original delivery controls](card16-editions.md) are unchanged.
No evidence, grant, index, activation, publication or Source handoff can
be created by this workflow. The [engineering board](board.md)
records synthetic evidence separately from adoption.

## Synthetic evidence

[Format16](board.md) covers the [metadata checker](../tools/etl/disposition.py)
and its [14 synthetic tests](../tools/etl/test_disposition.py). The
contract and controls preceded the implementation. At `c7448d4` the
test import failed because the checker was absent. The first local draft
lacked the independent review pin required by the expanded controls at
`2dad87b`. The acceptance boundary now includes size, independent reviewer
authority, verified evidence and conflicting history.

In an isolated Linux worktree at
`aa10d57bdc70287f1d0e71b81128041641aac4a8`, tree
`8d40ff7617fa6627789ae904bb3e15e77a917aaf`, CPython 3.12.14 and
Git 2.56.1, each command passed 14/14 with zero skips.

~~~sh
python3.12 -B -S -m unittest -v tools.etl.test_disposition
python3.12 -OB -S -m unittest -v tools.etl.test_disposition
~~~

The tests use invented identities, receipt bytes and mock authority.
They exercise both paths, stale and conflicting inputs, replacement
separation and retry behavior. They do not establish real authorization,
format support, durable writes, ETL readiness or release safety.
No source bytes or live services are needed.

## Independent review

The separate review gate remains pending. Before publication, have an
independent operator confirm the exact candidate commit and tree, run
both commands and check the [engineering graph](engineering.md#local-checks).
Use only the receipt fixtures. Run `tools/engineering.py --check` and
`-m unittest tests.engineering_checks` in both modes. Record a new
receipt for that revision. A successful synthetic review cannot clear
any source hold. Operational review, compatibility changes and ingestion
remain unapproved and unvalidated.
