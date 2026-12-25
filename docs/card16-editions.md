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

## Local interface and limits

The [release builder](../tools/etl/editions.py) accepts a canonical
manifest and independent SHA-256 approval. Each member has a unique
document, edition and version tuple and distinct original digest.
Approval, frozen [source block receipts](../tools/etl/source_blocks.py)
and access policies must cover exactly the member digests. Use one
private builder with an authorized reviewer for every member. Staging
may assemble one bounded PDF at a time for the existing inventory parser.
A collection seal grants no access. A private builder replays all members
around index creation. Only one conditional change to the local collection
head exposes the ready tickets. Rebuild the attachments on grant rotation.

The trusted host binds a [reader](../tools/etl/edition_reader.py) to an
active release and a callback that returns the authenticated organization
scope and subject. The user supplies only the lookup, or a locator and a
single byte range. This is an in-process adapter with a trusted caller.
A local object reference is never a public or bearer URL.

* `search` accepts `targets` and a Boolean `follow`. A bare selector gives
  `key`. A pinned selector supplies `document`, `edition`, `version` and
  `key`. Request two pins for a comparison. Results preserve each exact
  quote, source version, digest, asset and evidence IDs, printed label
  and physical page in order. Unsupported or missing targets do not
  resolve to another version.
* For one explicit follow request the collection must bind both exact
  pins and the source passage must print the complete reference in the
  [fixture form](../tools/etl/edition_fixture.py). Check both ticket
  memberships and both originals. Cross-ticket links live only in the
  reviewed collection manifest. This experiment has no automatic join,
  cross-ticket graph mutation or free-form question parser.
* `open` binds the evidence ID and physical page to the exact original,
  subject and generation. A single range still requires a complete
  integrity pass. Each returned block gets its own digest and current
  access checks. Discard a transfer if iteration is interrupted. Previously
  delivered bytes cannot be withdrawn. The parser and graph remain
  outside the streaming allocation bound.

## Earlier results

The initial reader and source controls failed before implementation.
The first live run on `48b3ecd` passed its readbacks. Additional controls
on `992b57c` exposed a missing aggregate evidence budget for repeated
keys, distinguishable responses for denied keys and a swapped engine
with identical grants. The initial freeze accepted a bare stream without
independent version evidence. Further controls required the trusted
organization, verified provider identity and tokenizer preflight.
All negative checks remain. A prior ordinary completion error did not
recur. Its test now includes the blocked reason if the expected hook was
never called. The underlying cause remains unconfirmed.

## Synthetic Linux results

Base `35c9febb8149b90337971f935805e9359f619a19`. Both live runs used
`8405caecfafe053591cffc8d68567259f15f0734`, tree
`0941779608ea57b27457e21012b023f1c998dcf6`. Use the
[pinned Linux environment](card14b-acceptance.md#reproduction).
Run each command again with `-O` after `-B`. The last two new unit
controls are at `cbadf374f466fd8b6e7fec13a676096e3d536e86`. They add
a losing grant update and a damaged reference target. Runtime files
are identical.

~~~sh
export OMP_THREAD_LIMIT=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false AWS_EC2_METADATA_DISABLED=true
python -B -m unittest -v tools.etl.test_completion tools.etl.test_view tools.etl.hybrid.test_volumes tools.etl.test_volumes
export NEAT_RANK_TEST=1
python -B -m unittest -v tools.etl.test_editions tools.etl.test_source_blocks
python -B -m tools.etl.edition_smoke
~~~

Both modes passed 16/16 compatibility checks and 17/17 initial focused
checks, extended to 19/19. The tokenizer accepted a 512-token passage
and rejected 513 and 514 tokens. The 514-token passage contained 2,039
characters. Each live run used three synthetic originals of 3,147,531,
16,779,022 and 1,860 bytes. Inert PDF comments generated the larger
files. Only two pages per original were needed for this byte-size check.

| Per run | Normal | Optimized |
| --- | ---: | ---: |
| Staging including fixture generation, seconds | 4.306 | 4.669 |
| Graph exercise including launch and shutdown, seconds | 63.343 | 60.758 |
| Four full/range pairs and four invalid ranges, seconds | 2.789 | 2.492 |
| Largest delivered block, bytes | 262,144 | 262,144 |
| Highest traced full-read allocation, bytes | 893,320 | 896,494 |
| Highest traced range allocation, bytes | 387,135 | 388,033 |
| Parser child peak RSS, KiB | 245,640 | 245,664 |
| Python parent peak RSS, KiB | 481,216 | 474,836 |

Each run checked six ONLINE full-text/vector index pairs over two
generations. Five verified requests covered ordered edition comparisons
and printed references. One ambiguous, one absent and three denied
requests returned no evidence. Four full digests, six ranges including
three block crossings, four invalid ranges, six denied opens and one
mid-stream revocation all matched expectations. Python `tracemalloc`
measures one read at a time. Linux peak RSS excludes the JVM. These are
shared-host observations on sparse synthetic content.

## Remaining gates

Require independent review, the Card 15 baseline, approved source scope
and actual capacity measurements before private migration. The original
2,048-page aggregate limit and 64 MiB per-original input limit still
apply. Oversized token sequences require separately reviewed versioned
segmentation. No production identity binding, durable restart attachment,
collection rollback, dense-corpus performance, Windows parity, private
evaluation, known or unseen NLQ acceptance, packaging or deployment
is established by this experiment. All [Lambda prerequisites](build-plan.md#card-17--lambda-packages-and-console-review)
remain open.

A [separate synthetic successor](card16-search.md) tests local
question retrieval, version binding across generations, state preflight,
read-only reattachment and rollback for identical original sets.
