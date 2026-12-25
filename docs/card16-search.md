# Card 16A · Local collection search and lifecycle experiment

R01, R04, R07–R08, R11, R13–R17, R70–R71. Extend the
[local edition experiment](card16-editions.md) on synthetic sources
only. Keep earlier releases, the default indexed reader, payload budgets
and the private baseline unchanged.

## Acceptance contract

* Bind one immutable digest and length to each source key and version
  across all approvals. Competing or later different bytes must fail.
  Reopen persisted originals without trusting a new caller-supplied
  digest. Use a fresh experimental store. Refuse earlier ambiguous
  digest-keyed stores without attempting migration or repair.
* Validate the exact persisted collection head against the existing
  state size limit before any graph preparation. Test the allowed
  boundary and overflow, including sixteen members with maximum grants.
  One conditional switch still controls visibility. Read-only attachment
  must recheck the active generation, pins, originals, graph and indexes
  after reopening the store. Missing evidence must never trigger repair.
* Only an actual earlier active collection can be rolled back. Use a
  new generation, the current grants for each identical original and
  newly verified tickets. Reject missing or unmatched sources, stale
  operators and inactive candidates. Never restore earlier permissions.
* Authenticate the current organization and subject. Restrict eligible
  releases by both grants **before** any nomination, scoring or fusion.
  Use the existing indexed reader, full-text and pinned E5 routes on the
  bounded eligible members. Recheck after I/O and before returning.
  Exact source restrictions may narrow the request. Never silently
  choose an edition, substitute a missing source, infer a table value or
  interpret a figure. Preserve actionable ambiguity or abstain.
* Support bounded navigation questions, ordered independent lookups
  and an explicit request to follow a printed connection. Verify the
  printed relationship and both exact endpoints on their originals.
  Separate returned passages never establish a new relationship.
  No similarity score creates evidence. Return only selected witnesses
  and authenticated original locators. Never return a partial successful
  answer to an unsupported combined request.
* Exercise a three-original synthetic fixture with conflicting editions,
  scoped access, unseen-by-ranking denied members, open wording, mixed
  evidence, ambiguity, absence, printed links, full and range readback,
  grant rotation, read-only restart and rollback. Run focused controls
  in both Python modes. Keep wider corpus migration and independent NLQ
  evaluation behind the [existing gates](build-plan.md#card-16a--legacy-pilot-and-staged-integration).
