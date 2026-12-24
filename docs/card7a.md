# Card 7A · Test printed-reference expansion on the frozen reader

Status is local development only. This is a small integration of the Card 7
research design with [R50–R54](spec.md#card-6d-planned-evidence-retrieval).
No acceptance decision, release or change of production selector follows.

## Provenance and scope

Start a new worktree at public PR4 `168275d8489e04bb3a1ae1f03e2abe89edcea460`.
A supplied 163,708-byte source-only diff with SHA-256
`7076f13041705838c3fcd6fb450b8cc310a9b29effce628aacc1559eadb12827`
passed indexed apply checks. The index wrote exactly the requested tree
`c2943d8d385767a4bddeddcff88a3c28410036ca`. The local reconstruction
`1eefa4e084a8f20194d07dca53b2b47eadcb1b82` has different history from
the owner's frozen commit `c6c59cd9625159cec491b80b9c715cda3aaa6935`.
Only the tree is attested here. No Windows receipt was imported. Preserve
all prior reservations, failed acceptance decisions and historical scores.
The separate research branch at `070b2f3be52baa431072e3156ed1165960de16ca`
used an older reader and 47 visible examples. Keep its results separate.

## Contract fixed before implementation

1. **R50, R51 · Selection boundary.** Card 6d dispatches v3 to
   `neat.evidence.select`. Do not intercept the lower NLP fallback. Add
   one Python-only dependency on an explicitly injected runtime. It must
   default to absent, have no event, environment or template switch,
   and leave earlier selectors and the exact-key fast path alone. Require
   read authorization and current pins before exposing projected records.
   Use a copy, the scoped ranker and a restricted decision shape. Never
   permit a replacement reader response, claim of verified exactness,
   link, raw graph request or caller-supplied authority.
2. **R51 · Test one change.** Use one checked publication and the existing
   typed targets, bounded passage windows, printed edges and evidence
   decision functions. Compare the unchanged Card 6d method against direct
   window search and that same search with printed references expanded.
   Only an explicit in-edition chain may nominate its starting entry from
   a destination window. Retain each window's real owner and part. Limit
   scoring to 96 source windows per target, at most three targets and eight
   distinct nominated roots. Preserve named roots and withhold on ambiguous
   truncation. Compare lexical and local pinned E5 modes. No hosted traffic.
3. **R52 · Safety.** A window can nominate a root without proving a
   qualifier. Require the right endpoint, kind and a single supporting
   caption or numbered row plus header. Reject missing, contradictory or
   mixed evidence and inferred visual content. Clarification has two or
   three eligible alternatives and no links. A compound must be complete.
   Leave graph traversal, exact path checking, source linking and
   reauthorization with the reader. Exercise malformed injection, request
   tampering, outsider, stale state, limited source rights, revocation
   and scope changes during scoring.
4. **R54 · Evidence.** Freeze new self-authored synthetic questions and
   ordered part truth in [the fixture](../tests/card7a_cases.py) first.
   Validate those originals with the frozen extraction and projection
   interfaces. Capture the actual nomination and decision in memory during
   the same handler request. Count exact bypasses separately. For the
   remaining positives report all-seed recall at three and at the bounded
   shortlist, ordered selections and exact evidence after authorized
   readback. Check all returned links including mistakes. Count extra
   parts even for a correct seed. Keep clarification, abstention, denied
   access, revocation and unsupported evidence separate. Compare the
   observed incumbent against an uninjected call on the same release.
   Expose only aggregates to the local report. No questions, paths or
   traces in the reader response.

## Development decision

Require zero experimental unsupported or surplus returns, exact permitted
alternatives, every negative withheld, full and range reads verified against
original bytes, and no unauthorized bytes. Treat any miss as a failed
expectation. Report unaltered comparator misses. Only attribute gains to
expansion by comparing direct and expanded modes with the same scorer and
checker. Equal totals alone cannot establish a common cause. Document
the first results and preserve failures. A development pass earns no
unseen accuracy claim. A future independent evaluation requires a separate
decision, frozen candidate and complete structural preflight before sealing.

Keep new integration checks explicitly invoked outside the pinned legacy
discovery set. That runner verifies the exact identities of the old tests.
The new checks supplement the old suite without editing its tests, floors
or allow-list. Record actual graph provisioning, platform, omitted gates
and commands in a separate acceptance log. No cloud calls, package changes,
new operator pack, prior pack access, publication to GitHub or merge.

### Public review control before a small correction

The first comparison improved candidate recall without increasing complete
support. A separate paper-crate control reproduces an avoidable rejection
when the reader treats an indefinite article as a required caption word.
Require the same decision with a definite, indefinite or omitted article.
Preserve material and location constraints and all frozen greenhouse
expectations. The first and subsequent measurements both belong in the log.
