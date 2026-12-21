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
