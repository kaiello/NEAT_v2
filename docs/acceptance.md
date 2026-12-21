# Acceptance and evidence log

Use [the local commands](../README.md#local-quickstart) with newly generated
synthetic data. Pin software and input identities, record the exact command,
test revision, counts and limitations. Keep raw receipts outside Git.

| Requirements | Runnable gate | Pass condition |
| --- | --- | --- |
| R01–R03 | `python -B -m neat.demo smoke` | Native and scanned page supports, table, image and figure types, zero-based and physical pages, printed labels and continuations match source truth. |
| R04 | Full suite with `NEAT_GRAPH_TEST=1` | Identical retry, failed input, competing publication, stale generation, rollback and current grants behave correctly. |
| R05–R06 | `python -B -m neat.demo smoke` | Verify pull angle, toe temper and B23(J), each B16 variant, family ambiguity, graph-off, no match and unsupported figure interpretation. |
| R07–R08 | Full suite with `NEAT_GRAPH_TEST=1` | Missing or spoofed identity, wrong scope or edition, stale links and revocation withhold evidence. Authorized full and partial responses match the pinned original. Unauthorized direct and range calls return no PDF bytes. |
| R09 | Local builds and handler invocation | Check dependency boundaries, templates, handler entry points, configuration and size limits. Record the commands actually used below. |
| R10 | Review Git history and the [operator checklist](aws-console-checklist.md) | Only allow-listed synthetic source and documentation may enter the local review branch. Cloud work remains on hold. |
| R11 | Enable NEAT_GRAPH_TEST=1 with the host suite | Real constraints, repeat projection and typed paths, stale ticket and wrong grant denial. |
| R12 | Enable NEAT_RANK_TEST=1 and run the synthetic routing tests | Compare lexical and E5. Separate validated live routing from mock or disabled outcomes. Never credit a fallback as model success. |
| R13–R16 | Frozen matrix, source checks and integration suite | Measure exact, expanded lexical and local semantic retrieval separately. Block link mismatches, unauthorized results, stale references and unsupported claims. |
| R17 | [Bundle tests](../tests/test_bundle.py) and [real reader](../tests/test_bundle_access.py) | Pin every PDF independently. Reject broken editions and cross-document substitutions. Keep schema 1 identity stable. |
| R18 | [Facet tests](../tests/test_facets.py) | Exercise qualified components, explicit contrasts, multiple keys and list requests. Label similarity-only retrieval as related. |
| R19 | [Paired CLI gate](../tests/bench_gate.py) | Reopen every link including false positives. Compare fixed splits at k=3 and record both complete evidence and unsupported returns. |
| R20 | Full suite, CLI and [package checks](../tools/check_packages.py) | Exercise stale scope, edition and grants, readback and rollback. Recheck the original cases and Lambda artifacts locally. |

## Lumen review · 2026-12-21 UTC

**Local evaluation only. The unsupported-question gate remains open.**
This run recovered more complete evidence on the development cases.
It showed no gain on the holdout. One unsupported request still returned
a related excerpt from the right manual. The excerpt does not answer it.

### Frozen inputs and method

The local branch `review/semantic-evidence-v2` starts at
`b9de2afae711cc9a266430ff8c30cb9b1494d1a2`. The [guide and atlas](../neat/bench.py)
and [20 development and 15 holdout cases](../tests/bench_cases.py)
were frozen at `7a595e900293a3e8b5844e827f6643e39e7689d9`.
The matrix SHA-256 is
`9ba1664f33dc1438635e028fab9253dd99d74c655afcd8d16b7d43617405708e`.
The gate checks both editions' four PDF hashes. Another project agent wrote
the holdout from the source map. No normalized questions overlap across
splits. The questions and topics were visible within the project, so this
does not establish independent or blind accuracy.

The first scored implementation was
`f13fbfb827a1c870b7fca7ee4571478b4f1e2a26`. The previous version could
only ingest a single PDF. Both selectors therefore ran against the same
new r1 bundle, projection, access policy and generation. The [v1 selector](../neat/discovery.py)
is byte-identical to the predecessor. The [v2 layer](../neat/facets.py)
handles explicit contrasts, shared nouns and literal lists. Neither saw
the expected keys. E5 denotes lexical retrieval **with** local E5 ranking.
The graph ablation disables redirects while retaining Neo4j direct-path
checks. The harness reused score vectors for identical question and quote
inputs across variants in this run (25 distinct E5 batches). No GET,
graph resolution, grant or application response was cached.

Complete support requires every expected seed and the full ordered paths,
including redirect evidence, continuation captions and table rows.
The gate checks every returned part, even an unwanted one, against the
frozen document, quote, printed label, page index, physical page and line.
It checks links through the authorized Source handler, matches all returned
bytes and re-extracts each distinct returned PDF once to check offsets,
text hashes and OCR/native method. Counts below are link occurrences.
Exact source identity alone cannot establish relevance.

| Group | Route | Complete | Negative abstentions | Correct clarifications | Reopened links | Unwanted links |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Dev | v1 lexical | 6/12 | 6/6 | 1/2 | 17/17 | 2 |
| Dev | v1 + E5 | 8/12 | 6/6 | 1/2 | 20/20 | 2 |
| Dev | v2 lexical | 10/12 | 6/6 | 2/2 | 25/25 | 0 |
| Dev | v2 + E5, redirects disabled | 8/12 | 6/6 | 2/2 | 16/16 | 0 |
| Dev | v2 + E5 | 11/12 | 6/6 | 2/2 | 26/26 | 0 |
| Holdout | v1 lexical | 0/10 | 3/3 | 1/2 | none | 0 |
| Holdout | v1 + E5 | 4/10 | 2/3 | 1/2 | 6/6 | 1 |
| Holdout | v2 lexical | 0/10 | 3/3 | 1/2 | none | 0 |
| Holdout | v2 + E5, redirects disabled | 3/10 | 2/3 | 1/2 | 4/4 | 1 |
| Holdout | v2 + E5 | 4/10 | 2/3 | 1/2 | 6/6 | 1 |

No positive had partial expected support or extra seeds alongside its
complete evidence. All 120 link occurrences reopened on each run. The current combined route
reopened 32/32, including one unwanted link. Inspect the counts even on
exit 0. The command checks evidence integrity and reports retrieval
errors without turning a score into a pass.

### Findings

- Dev 5, 6 and 9 account for the three additional E5 successes. They need
  a qualified exclusion, a caption contrast and a three-item list.
  Coordinated component names also helped the lexical route on dev 3.
  The earlier selector exposed both alternatives on dev 13. The new one
  offers clarification without evidence. Dev 10 still abstained. The
  correct cleaning instruction led a parts table by only about 0.003.
- Disabling redirects cost dev 1, 2 and 12 and holdout 2. The last one
  requires the printed alias and its destination. A direct target alone
  cannot supply the alias evidence. This measures explicit link traversal,
  with no inferred edges.
- Holdout 3 and 7 missed the score margin. Holdout 4 and 6 use exclusions
  or alternatives beyond the literal grammar. In holdout 8 two clauses
  converge on the same illustration and the selector rejects repeated
  seeds. In holdout 9 the quantity clause lacks a clear leader. Holdout 11
  safely abstained without offering the two desired filter choices.
- **Holdout 13 failed negative abstention.** The air-cycle question asks
  for seconds. The green beacon entry has no duration. Its E5 cosine was
  about 0.881 versus 0.804 for the runner-up. All three E5 variants
  exposed that related excerpt. None upgraded it to verified or produced
  a number. Lexical retrieval abstained. Future work needs a separate
  development set for attribute support and a new independent test.
  The later punctuation repair left these measurements unchanged.

### Original-corpus regression and review revision

The [stagecraft matrix](../tests/semantic_cases.py) and its original
[gate](../tests/semantic_gate.py) are unchanged. These are observed
regressions, separate from the earlier first-run receipt below.

| Lexical + E5 | Dev complete | Holdout complete | Misses |
| --- | ---: | ---: | --- |
| Prior v1 | 9/10 | 8/9 | Dev 6 and holdout 2 |
| First v2 (`f13fbfb`) | 10/10 | 7/9 | Holdout 2 and 8 |
| Reviewed v2 (`6801984`) | 10/10 | 8/9 | Holdout 2 |

Dev 6 lost all but one content token in v1. The collection grammar now
allows a table to qualify at the same thresholds. The puppet inventory
scored 0.8003 against 0.7615. Holdout 2 asks for a contrast using a
paraphrase. The supplied phrases don't both occur verbatim in
captions. The system abstains instead of equating “spread out” with the
caption wording “Open paper wing.”

The first v2 run misread punctuation following a completed comparison
as a third list element (holdout 8). An unrelated cedar and slate
comparison reproduced the failure. The [regression test](../tests/test_facets.py)
failed before the fix. Commit
`6801984f4863edefbe86c4f8c0aa5edfdd9d9c9c` limits the new comma grammar
to lists that begin before the conjunction. It leaves scoring, thresholds,
source data and the previous selector unchanged. This change followed
inspection of the old regression. We made no changes to fit Lumen holdout
questions. The Lumen CLI produced byte-identical JSON
on replay. Stagecraft reopened 36/36 links on the corrected combined
route, abstained on all seven negatives and clarified both ambiguous cases.

### Reproduce locally

Use the [quickstart](../README.md#local-quickstart) and
[local E5 prerequisites](../README.md#optional-comparison-and-complete-suite).
Use already cached model and graph assets to run these commands locally.

```powershell
python -B -m neat.demo bench-eval
python -B -m neat.demo query "Find latch service and where is the red maintenance warning?" --corpus bench --semantic --edition r1 --generation 1
python -B -m neat.demo evaluate dev
python -B -m neat.demo evaluate holdout
$env:NEAT_GRAPH_TEST = '1'
$env:NEAT_RANK_TEST = '1'
python -B -m unittest discover -s tests -v
```

The mixed CLI example at `f13fbfb` returned two separately marked hits.
The guide's “latch service: See F21A.” (G-1, page 1) resolved through
`REFERENCES` to both atlas captions (S-1 and S-2, pages 1 and 2).
The E5-related OCR hit read “Red status flag means service is due.”
on atlas page 5, printed 8, line 2. All four links reopened.
This is a local event adapter. Its temporary links expire when the
command ends.

The full suite at `f13fbfb` passed 80/80 with both integration flags
in 578.246 seconds. For `6801984`, we split the tests by environment.
With E5 enabled the host passed 61 and deferred 20 Neo4j tests to the
next two commands. All 20 passed (7/7 and 13/13). That gives **81/81**
across the three runs. No real hosted requests were made. Grant changes during ranking use a controlled callback.
The CLI comparisons use the real local encoder and graph.

```powershell
$env:NEAT_GRAPH_TEST='0'; $env:NEAT_RANK_TEST='1'; python -B -m unittest discover -s tests -v
$env:NEAT_GRAPH_TEST='1'; python -B -m unittest -v tests.test_bundle_access.BundleAccess tests.test_graph.GraphIntegration
$env:NEAT_GRAPH_TEST='1'; python -B -m unittest -v tests.test_semantic_access.SemanticAccess tests.test_pilot.Reader
```

### Local packaging and scope

Windows CPython 3.12.7 used Podman 5.7.1 with the pinned Neo4j Community
image and Python driver 6.0.3. Host extraction used Docling Parse 4.7.1,
Tesseract 5.5.0.20241111 and pypdfium2 4.30.0. Fixture generation used
ReportLab 4.4.9 and Pillow 11.3.0. ONNX Runtime 1.23.2, tokenizers 0.21.4
and NumPy 2.2.6 used the cached, verified [E5 profile](decisions.md).
Each comparison ran in a fresh local store. The host and model cache
were reused. This was not a cold installation.

The [Lambda rehearsal](../README.md#local-lambda-rehearsal) reused
cached dependencies with the additional build flags
`--pull=never --network=none`. To preserve previous outputs we used
`localhost/neat-ingest:review-6801984` and directed the packager's
`OUT` to `out/review-6801984/out` and the checker's `ROOT` to
`out/review-6801984` with the same image tag. Public Python wheels
were fetched with hash verification. The isolated reader loaded the ZIP
and denied anonymous search. The offline, read-only ingest container
passed both schema retries and bundle readback. Application fixtures,
the hosted router and local E5 weights remain outside the artifacts.

- Linux amd64 local ingest configuration ID
  `78121a25c6230c8fd2f0328af2c2de1ac626d236a1318129cdfa6778578ac462`
- Reader ZIP SHA-256
  `8262a997ef6bd84fe6c79e8a30975d846c72ebc186c590e50416be6755c74474`

The package checks do not exercise deployed identity, storage, a persistent
private graph or gateway behavior. The local store substitutes for cloud
storage and the CLI uses synthetic identity claims. No new hosted inference,
paid services, real documents, AWS operations, publishing or remote CI.
Independent validation, fine-grained document grants, production semantic
inference and [console review](aws-console-checklist.md) remain open.

## Local R13–R16 expansion · 2026-12-21 UTC

Baseline `5b2c983f712a784588e96b9225e3670937d44403`. The local branch
`review/semantic-evidence-v1` froze [the matrix](../tests/semantic_cases.py)
at `371f9a32114e435d5b42bccaf6c6c762c5cb5fa3` before calibration.
Matrix SHA-256 `7282d737436b678a8132855e73039e53e5dfb6f5cb98c3e1da1e7ee0a7614245`.
The first holdout run used frozen implementation
`ef35866c31b7315a9e8b57a78e88d404b0b613f6`. No holdout retuning.
A second agent wrote the 12 holdout cases from the same fixture.
The questions were visible to the project before scoring. There was no
normalized duplicate between the splits or between the holdout and the
historic four-probe demo. Shared concepts and project visibility preclude
an independent blind accuracy claim.

### First result

The [gate](../tests/semantic_gate.py) uses the same handler, verified r1
original and active generation on all three lanes. The baseline preserves
the previous exact and all-words lexical rules. At k=3, discovery requires
every expected seed key. Complete support also requires the full chain,
all captions and the original links. Link checks count occurrences across
questions. The gate reopens each one through Source and compares the
original bytes, quote, line, printed label, page index, physical page,
method and evidence IDs. It does not give the selector any expected keys.

| Group | Retrieval | Discovery | Complete support | Reopened links | Extra seeds |
| --- | --- | ---: | ---: | ---: | ---: |
| Dev | Baseline | 3/10 | 2/10 | 4/4 | 0 |
| Dev | Expanded lexical | 7/10 | 7/10 | 17/17 | 0 |
| Dev | Lexical + E5 | 9/10 | 9/10 | 19/19 | 0 |
| Holdout | Baseline | 0/9 | 0/9 | none | 0 |
| Holdout | Expanded lexical | 2/9 | 2/9 | 4/4 | 0 |
| Holdout | Lexical + E5 | 8/9 | 8/9 | 15/15 | 0 |

- E5 added six complete holdout retrievals beyond expanded lexical.
  A link can be accurate even though its passage does not settle the
  question. The two multi-source requests in each group were recovered
  by the combined lane. No prose comparison was generated.
- Across both groups the two expanded lanes each abstained on all seven
  unsupported questions and offered the correct three variants on both
  ambiguous requests. Baseline abstained on all nine. The combined lane
  missed dev 6 (a marionette list with too little residual text after
  normalization) and holdout 2 (a contrastive wing description). The
  conservative selector withholds contrastive requests. Both strict
  literal lookups retained their verified status. Other successful
  retrievals are source lookups or related passages, never verified
  answers to arbitrary questions.
- The access tests cover wrong scope, edition and generation before
  ranking, no stale quotes passed to E5, changes during scoring, a broken
  second path, shared destination deduplication, graph-off abstention,
  loss of full-document access, and direct and range denial after rollback.
  In these timing tests a controlled callback replaces E5. The comparison
  runs use actual pinned E5. All graph integration tests use Neo4j Community.

### Reproduction and scope

Run from the local branch with [quickstart prerequisites](../README.md#local-quickstart)
and [the ranking dependencies](../README.md#optional-comparison-and-complete-suite).
Each evaluation creates a new synthetic project. Treat reruns as regression.

```powershell
python -B -m neat.demo evaluate holdout
python -B -m neat.demo evaluate dev
python -B -m neat.demo query "Where is the blue pen kept?" --semantic --edition r1 --generation 1
$env:NEAT_GRAPH_TEST = '1'
$env:NEAT_RANK_TEST = '1'
python -B -m unittest discover -s tests -v
```

**62/62 tests passed** in 501.708 seconds with both integration flags.
The CLI example returned a related semantic candidate. The OCR line
“Blue marker inside green tray.” came from page index 5, viewer page 6,
printed label 7, line 2. The original reopened successfully. No generated
answer was added. Startup and cleanup of the isolated databases dominated
elapsed time. This is a functional test, not a query latency benchmark.

The local [package checks](../README.md#local-lambda-rehearsal) reused
cached Linux amd64 layers with `--pull=never --network=none` and verified
public PyPI wheel hashes. To preserve the original pilot artifacts the
packager output and checker root were redirected under
`out/semantic-ef35866` and the test image was tagged
`localhost/neat-ingest:semantic-ef35866`. The isolated ZIP withheld an
anonymous search. The read-only, network-disabled image passed ingest and
retry. The local image configuration ID was
`d665a7890578f524a23755376687cab0a58e698a0b63c922bab012f4df2e0e1e`.
The reader ZIP SHA-256 was
`423fe0a2168b2ed736e15424ffe9154b759c4089133bdbae3b7f5be53703e06e`.

Windows CPython 3.12.7 used the pinned local ONNX cache and the same
[component profiles](decisions.md) as the earlier pilot. The Lambda
artifacts contain deterministic selection only. The hosted adapter and
E5 remain outside them. No new live model request, paid service, AWS
operation, deployment, publication or CI run occurred. The earlier
developer routing result below belongs to the earlier revision.
Small synthetic sample, English-only heuristics, whole-edition grants
and original-page-only figure locators remain limits. Independent
evaluation on a different corpus and the console gates remain open.

## Earlier local evidence · 2026-12-21 UTC

Tested [implementation 6306e62](https://github.com/kaiello/NEAT_v2/commit/6306e62725f270de279fe263e0d70028f4eacd86)
after the [intent checkpoint](https://github.com/kaiello/NEAT_v2/commit/b9a0df04a6710274579925f53626644cf3f705bf).
Windows, CPython 3.12.7, local Linux amd64 Podman engine. See
[component pins and licenses](decisions.md). Each CLI run creates an empty
graph and temporary state store. Existing dependency caches were used.
No independent install, hosted CI or AWS execution is claimed.

### Inputs and packages

The [fixture generator](../neat/fixtures.py) reproduced each original
twice with identical bytes on this host. Local object VersionIds are
new for each new store. Replay stability is measured against the same
pinned manifest within one store.

| Item | Identity |
| --- | --- |
| r1, 6 pages, 23,112 bytes | SHA-256 `dba1b67b79a2e8e3a16b44d108e7a283cf5e8adc08af082b0c2f2c7d182baaf5` |
| r2, 7 pages, 23,617 bytes | SHA-256 `c3b5c97aa592d5dabe378da5d95d2b60638526d6b6e4528fb710075be2ad6710` |
| Neo4j Community 5.26.12 | Pinned Docker Hub digest `sha256:b944bf395bc785d9f3f270a7f0dc3ff0b25c5f4268d01d63b727485fda5587d2` |
| Ingest image | Local configuration ID `fafa374fcaa197f08430d7667f94b39745fc4a41e9c29e38bf6184d7a26b1716` |
| Shared reader ZIP | SHA-256 `68d02804fc5d15a88379d92cd589c00bfefc5921122e49784907e842fc96f3c4` |

### Commands and outcomes

Follow the [quickstart](../README.md#local-quickstart) first for prerequisites.
These PowerShell commands cover the executed local checks. The build used
a cached base. The first package check preceded the final OCR digest gate.
Both final artifacts were rebuilt and rechecked.

```powershell
python -B -m unittest discover -s tests -v
python -B -m neat.rank prepare
python -B -m neat.demo compare
python -B -m neat.demo query "Show B23(J)"
python -B -m neat.demo smoke
$env:NEAT_GRAPH_TEST = '1'
$env:NEAT_RANK_TEST = '1'
python -B -m unittest discover -s tests -v
podman build --pull=never --platform linux/amd64 -t localhost/neat-ingest:pilot1 -f Containerfile .
python -B tools/package.py
python -B tools/check_packages.py
```

- The default suite ran 39 checks successfully with eight opt-in skips.
  With both opt-ins, **47/47 passed** in 349.549 seconds including fresh
  graph startup and cleanup. The router tests used mocked HTTPS.
  All tracked Python files compiled. Offline cfn-lint 1.42.1 reported
  zero findings. The offline SAM transformation used a placeholder ZIP
  location and showed four functions and two protected gateway routes.
- Neo4j returned the ordered chain through SEE_ALSO and REFERENCES.
  Repeating preparation preserved nine nodes and ten edges on the graph
  test fixture. Missing grants, wrong scope, ticket, edition or build
  yielded no path. Two local state writers produced one winner at both
  initial publication and the next generation. This tests the conditional
  store operation. It does not simulate concurrent AWS invocations.
- The original-page query returned both B23(J) captions with zero-based
  indices 2 and 3, physical pages 3 and 4 and printed labels B-1 and B-2.
  The smoke followed r1 → r2 → r1 at generations 1, 2 and 3. The physical
  pages shifted to 4 and 5, then back to 3 and 4. Both stale links failed.
  Pull angle reopened two citations and toe temper reopened three.
  Both redirected lookups abstained with link following disabled.
  The three B16 variants, table, image and OCR text were verified.
  B16 remained ambiguous. Missing B16D, a wrong type and an interpretation
  request all abstained. No unsupported factual answer or unauthorized
  PDF byte was observed in this finite suite.
- A caller without the whole-document grant could see permitted quotes
  without receiving a source link. Full, prefix, suffix and open-ended
  ranges matched the exact PDF. Invalid authorized ranges gave 416.
  Denied calls, stale links, withdrawal during read and forged pins
  withheld the file. A separate revocation test advanced to generation
  four without restoring the previous reader.
- The isolated ZIP imported its packaged SDK and graph driver and returned
  404 to an anonymous synthetic search. The read-only image ran its ingest
  handler as an unprivileged user without network access and reused its
  completed build. These were direct handler tests. Runtime API startup,
  the Lambda environment, managed authorizer and binary gateway integration
  remain untested.

### Candidate ranking and routing

At k=3, the expected candidate appeared in **2/4 lexical** and **4/4 E5**
probe sets. Both found the marker for green tray and included B16A for
paper wing. Only E5 found the marker for the pen paraphrase and T4 for
the marionette inventory paraphrase. These are self-authored candidate
checks. Paper wing is deliberately ambiguous. No score verifies a claim.
Windows exposed a Docling-first ONNX DLL conflict. The optional scorer
now isolates that load in a local Python process and rechecks both pins.

The separately authorized `python -B -m neat.demo live-route` invocation
made **one** synthetic request with zero retries. DeepSeek reported
`deepseek-flash` on 2026-12-21 UTC. Its lookup intent and full literal
term passed schema checks. The local application followed SEE_ALSO
and verified the redirect and definition against two independent
evidence IDs on r1 page 1. The original object digest matched both times.
The temporary route receipt remains outside Git. No source bytes, evidence
identifiers or authentication context entered the model input. A hosted
alias cannot attest the served checkpoint. Do not repeat that paid command
without new approval.

### Remaining gates

The test host injected synthetic claims and local adapter state.
S3 and DynamoDB request tests used test clients. Readback verifies exact
original bytes plus the trusted completed extraction, without a second
PDF parse. No pilot acceptance, deployment, real corpus evaluation, viewer
navigation, reliable region cropping, visual interpretation or independent
handoff is implied. Follow the [console gates](aws-console-checklist.md)
before any cloud work. Enforceable reader isolation on the proposed graph
service is a blocking pilot decision.
