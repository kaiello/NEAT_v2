# Card 16A · Local edition and original delivery experiment

R01, R03–R04, R07–R08, R11, R15, R17 and R70–R71. Extend the
[synthetic capacity experiment](card16-capacity.md) in an isolated local
path. Preserve all existing profiles, API limits, portable artifacts and
reader defaults. Actual migration still follows the independent Card 15
baseline and [owner approval](build-plan.md#card-16a--legacy-pilot-and-staged-integration).

## Contract

1. Freeze an exact immutable original in at most 256 binary blocks of
   256 KiB each. Check the observed version, source key, length and
   SHA-256. Bind order and content in an immutable receipt. Reject extra,
   short, missing, swapped or changed bytes. Never repair a damaged
   completed freeze or deliver an unverified prefix.
2. Use an independently approved canonical `editions/v1` manifest.
   One trusted scope owns one to sixteen single-document `qualified/v3`
   members. Keep their real document names, editions and versions.
   Cap the complete manifest at 3 MiB, physical pages at 2,048, assets at
   2,048 and evidence parts and links at 4,096 each. Retain per-original
   limits and all occurrence and transcript checks. No inferred aliases.
3. Stage and replay every original. Prepare each immutable member ticket,
   its own grants and ONLINE indexes before one conditional generation
   change for the collection. Replay and recheck readiness before switching.
   Reject partial or competing changes. Ticket identity includes the
   enclosing collection. Rotate grants by preparing a fresh generation.
4. Accept at most three ordered exact selectors. A pinned selector gives
   document, edition, version and key together. A bare key requires access
   to the whole collection and exactly one match. Ties return ambiguity.
   Missing targets abstain. Neither returns partial evidence. No latest
   fallback, ranking across editions, figure reading or inferred values.
   An explicit follow request may traverse one approved printed reference
   with exact target key, document, edition and version. Check both endpoints
   against the graph and originals. Reject cycles, chaining or branching.
5. Obtain identity from the trusted local session only. Check current
   generation and both read and source grants for every selected version.
   Bind an opaque locator to caller, release, evidence and original page.
   Accept no external URL, object path or caller-selected identity. Return
   binary 200 or 206 streams. Deny unauthorized or stale requests without
   bytes. An authorized invalid single range yields 416. Verify the whole
   bounded original before first byte, recheck blocks as delivered, and
   reauthorize during streaming. Stop on revocation or storage drift.
6. Test alternate editions of the same document and a separate cross-
   referencing document. Exercise both Python modes, negative controls,
   real local graph membership, at least one synthetic PDF above 16 MiB,
   exact full and range comparisons, and bounded delivery allocation.
   Record constraints and observed failures. Keep adoption gates open.

### Review controls

Use a trusted local source provider that reports the observed key,
version and digest alongside the bounded stream. Identical bytes cannot
establish version identity. Match the full observed reference before
writes. Authorize a pinned revision before checking whether it contains
a key. Match each attached engine to the exact expected member ticket,
including the member build, edition, seal and collection. Enforce the
existing 96-passage evidence window budget **across** all requested
versions, including repeated identifiers. Abstain on overflow.

Require the trusted session's organization scope and subject at each
check. Do not mix equal subject IDs in different scopes. Preflight every
passage with the exact local E5 tokenizer, prefix and special tokens
before preparing any graph member. Reject inputs above 512 tokens. No
truncation or implicit resegmentation. Keep production authentication,
durable reattachment after restart and rollback as separate adoption
gates. A disposable exercise cannot satisfy them.
