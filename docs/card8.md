# Card 8 · Reviewed semantic expansion

Start `research/card8-governed-aliases` at Card 7B
`12e6a5536c91e38f9e64835c2c4bef011f76bef6`. Keep v3 unchanged.
The [7B controls](card7b.md) exercise a bounded reader. The independent
friendly ontology spike suggested that reviewed vocabulary could improve
completion. Its narrow questions do not establish broad language coverage.
Test one constrained relation whose truth can be checked against a source.

## Contract before behavior

**R58 · Propose, verify and approve.** In the local Python application,
only a current reader can propose one to sixteen pairs of alternate name
and exact key. Treat the entire proposal as untrusted. A valid witness is
a single terminal definition printed in a native bundle page in this form.

```text
canonical name: Also called alternate name.
```

Use lower-case ASCII words with bounded lengths. Reject duplicate or
conflicting mappings, key and identifier collisions, document names,
instructions, operators, fragments, missing evidence, fabricated routes,
and unknown fields. Require unambiguous ownership across printed
declarations, including those outside the submitted batch. Reject the
whole batch on any failure. No alias chaining, generation of attributes
or model-led interpretation. Carry the verified asset ID, document, part
ID, page, exact quote and offsets, immutable original version and digest
with the proposal. Bind canonical bytes to the proposer, policy, current
scope, build, edition, access ticket, publication generation and prior
review revision. Keep drafts inert.

Only a separately configured, source-authorized reviewer distinct from
the proposer can approve. Check the independently supplied draft SHA-256,
reconstruct all fields from the current projection and re-extract the
referenced original documents for comparison. Persist immutable reviewed
bytes and a compare-and-swap approval record. Withdrawing approval advances
its revision. Require a fresh proposal for reapproval. The trusted operator
supplies identities and the digest outside HTTP. This is an offline
governance boundary. A digest protects byte identity and does not
authenticate a human. No automatic approval of suggestions.

**R59 · Use without broadening authority.** Require both
`selector="evidence_first"` and a trusted positive `semantic_revision`
to enable a reviewed mapping. Disabled by default. Check the approval,
its reviewer, versioned bytes, source proofs and current publication
before use. Recheck after scoring and before responding. Withhold on
stale pin, withdrawal, missing approval, changed source, mismatch or
invalid configuration. Keep exact-key precedence. Only a complete
alternate-name lookup, optionally scoped to its own manual, can nominate
one reviewed definition. Use the same bounded windows, typed demand,
graph, evidence and original source checks as 7B. Treat a selected alias
as a related candidate. Never grant a link or source access by alias.
Withdrawal governs future nomination. Existing links are still subject
to publication generation and source grants.

**R60 · Prove behavior by ablation and lifecycle checks.** Freeze a new
two-edition public synthetic fixture before reader changes. Use separate
local BM25 and pinned E5 runs with the contract off and on over identical
publications. Independently count all expected candidate roots at eight,
ordered selection, exact bypasses, complete ordered original evidence,
negative abstentions, extras and denials. Require additional completed
alias requests with approval and unchanged exact routes. Check every
released link, its range and denied reads. Require zero unsupported,
partial, extra, stale or unauthorized releases. Exercise malformed batches,
changed evidence, conflicting decisions, mid-query withdrawal, reapproval,
a changed edition, rollback and revoked access on the real graph. Stop on
a safety failure. Retain misses. Run the earlier opt-in checks unchanged.

This is a visible development gate. No independent or previously sealed
inputs, external inference, deployment, packaging or default promotion.
Stop for review after this card.

### R58 and R59 · Final review boundaries

Treat every printed definition header as a possible collision, including
a name without an indexed asset. Refuse either side of an alias chain
found in other printed definitions. Verify the approval state again after
reading its immutable object and confirm the current publication after
that read. Exercise withdrawal and a publication change deliberately
scheduled after graph resolution, during the final proof read. These
checks are optimistic fences within the existing local store.
