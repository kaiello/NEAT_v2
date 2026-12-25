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
| R21 | [Routing cases](../tests/test_nlp.py) and paired CLI | Separate inventory lookup, related evidence and ambiguity. Require a compatible measurement or abstain. |
| R22 | [Scorer and selector tests](../tests/test_nlp.py) with local E5 | Check pin reads, valid scores and margins between distinct destinations. Check grants and active head again after scoring. |
| R23 | [Draft tests](../tests/test_draft_manifest.py), [ingestion](../tests/test_extract.py) and [graph](../tests/test_graph.py) | Reproject all three drafts, reopen stamped scans and explicit prose references against the immutable source. |
| R24 | [Five-lane evaluation](../tests/relay_gate.py), [semantic template](../tests/test_semantic_template.py) and [packages](../tools/check_packages.py) | Run each variant, reopen every issued link and independently check the ZIP and both image entry points. |
| R25 | [Inventory and numeric tests](../tests/test_nlp.py), four [paired evaluations](../tests/relay_gate.py) | Distinguish row subjects, current, qualified endpoints, literal family members and semantic alternatives. |
| R26 | [Drafting tests](../tests/test_draft_manifest.py) | Re-pin and read back all four corpora, keep table and prose separate, resolve repeated prose tails. |
| R27 | [Handler tests](../tests/test_pilot.py) and [offline packages](../tools/check_packages.py) | No anonymous model initialization, 503 for authenticated model failure, verified weights in a mount-free search image. |
| R28 | [External verifier](../tools/verify_handoff.py) and [negative control](../tests/test_handoff.py) | Require every operator case, original and range read, denial and revocation. Score Valve against frozen criteria separately. |

## Card 5d

Local engineering review, 2026-12-21 UTC. [R25–R28](spec.md#local-handoff)
extend the previous [Card 5c result](#card-5c). Branch
`review/semantic-evidence-v4` keeps the existing internal selector name
`v3`. Use the revision to distinguish these measurements.

| Checkpoint | Git commit |
| --- | --- |
| Prior review | `0c6d0d28bf3002ec45900711d909662821929f5b` |
| Requirements, generator and questions | `accd6b26ab127b2c2860d874854ade250e7ec517` |
| Frozen implementation tested below | `b7840313a30b52cf6a338fc0aafce2c7aff9fab8` |

The [Valve case file](../tests/valve_cases.py) SHA-256 is
`5fafb4c8205da75fbc7db64df2582ee62b15f75823b13d0991caa41f67e4eb69`. All 135 normalized
questions are distinct. The supplied brief shaped the synthetic content.
Stagecraft, Lumen and Relay are post-inspection regressions. Valve has a
new project-authored evaluation group. Only development examples were
used for calibration. This is separate from a blind trial by a second team.

### What changed

- At the prior revision, a synthetic W9 table with six towels returned a
  result for the quantity of spacers. “Check 2 a day” supported a current
  question. The new checks require requested nouns on the same numbered
  line, preserve generic collective requests and distinguish the case of
  current units. A compatible measurement remains necessary but cannot
  establish arbitrary numeric reasoning.
- A source-only manual qualifier wrongly filtered out the diagram target.
  “Which part” could discard the right asset before any similarity scoring.
  Both endpoints are now constrained separately and every eligible
  competitor can participate in ranking. [ADR 4](decisions.md#adr-4--r25r28-handoff-and-packaging)
  records the bounded scoring changes. A compound table title distinguishes
  a kit from an ambiguous component family.
- The prior draft repeated “silver pad” and absorbed a prose citation into a
  table. The R26 CLI tests re-ingested all four synthetic corpora. Valve r1
  has 18 assets and 21 evidence parts. The two prose keys are “guide pin”
  and “test probe”. P8 ends with the two count rows. The separate chamois
  cloth instruction points to V32B. The r2 drafting replay also accepted a
  reversed input order, the inserted sheet and eight wave springs.
- An authenticated request with unavailable local weights originally
  returned 404. Non-injected handler tests checked bad claims before
  loading, 400 for a bad authenticated body and 503 for missing or
  corrupt configured weights. The lexical ZIP does not configure E5.
  These tests use synthetic claims and patched cloud adapters.

### Paired CLI evidence

The active lane with E5 and redirects recovered **83/83 supported requests**,
with **38/38 abstentions**, **14/14 clarifications** and **162/162 verified
link occurrences**, none unwanted. All 135 cases met their expectations.
On the 99 previously inspected questions this is 62/62 positives, 27/27
negatives and 10/10 clarifications. Compare to the [original 59/62](#card-5c).
This closes the three known Relay retrieval misses as regression cases.
The first Valve held score is **9/9**, above the minimum 8/9. Neither score
estimates accuracy on a new operator's documents.

Every command used the same pinned r1 corpus across five lanes at k=3.
The first five numeric columns are complete support over supported cases.
The final four describe the active v3 E5 lane. Complete and strict counts
matched with zero partial answers. Each ambiguity required the exact
alternatives and no evidence.

| Group | v1 E5 | v2 E5 | Patched lexical | Patched E5 redirects off | Patched E5 | Abstain | Clarify | Links | Unwanted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Stagecraft dev | 9/10 | 10/10 | 7/10 | 7/10 | 10/10 | 5/5 | 1/1 | 21 | 0 |
| Stagecraft holdout | 8/9 | 8/9 | 4/9 | 8/9 | 9/9 | 2/2 | 1/1 | 16 | 0 |
| Lumen dev | 8/12 | 11/12 | 9/12 | 9/12 | 12/12 | 6/6 | 2/2 | 27 | 0 |
| Lumen holdout | 4/10 | 4/10 | 5/10 | 8/10 | 10/10 | 3/3 | 2/2 | 16 | 0 |
| Relay dev | 5/12 | 6/12 | 9/12 | 9/12 | 12/12 | 6/6 | 2/2 | 26 | 0 |
| Relay holdout | 3/9 | 3/9 | 6/9 | 6/9 | 9/9 | 5/5 | 2/2 | 16 | 0 |
| Valve dev | 8/12 | 9/12 | 10/12 | 9/12 | 12/12 | 6/6 | 2/2 | 23 | 0 |
| Valve holdout | 4/9 | 4/9 | 6/9 | 6/9 | 9/9 | 5/5 | 2/2 | 17 | 0 |
| Total | 49/83 | 55/83 | 56/83 | 62/83 | 83/83 | 38/38 | 14/14 | 162 | 0 |

Removing E5 lost 27 complete supports. Suppressing redirects lost 21.
The latter retains graph authorization on direct hits. Across 675 searches
the harness reopened 593 links (100, 110, 115, 106, 162 respectively).
These include 12 unwanted links on v1 and five on v2. Both older selectors
abstained on 35/38 negatives and clarified 8/14 and 10/14 respectively.
All three patched variants passed the negatives and clarifications with
no extra links. Retrieval and support were scored separately from byte
identity. A source can be authentic yet irrelevant.

The paired [gate](../tests/relay_gate.py) compares ordered graph steps and
evidence to the source map and checks every original response, PDF hash,
document, version, build, generation, physical page, printed label, line,
span, quote and method. It repeats extraction once per distinct original
and reopens every link even for older wrong hits. The r2 and rollback test
also checked V32B moving 3 → 4 → 3, stamped OCR page 11 moving 4 → 5 → 4,
wave springs 6 → 8 → 6, previous-link denial and restricted range access.

### Commands and observations

Windows with CPython 3.12.7, Tesseract 5.5.0.20241111 and Podman 5.7.1
running Linux amd64 containers. Each CLI command used a fresh loopback
Neo4j Community 5.26.12 container and temporary local stores. Semantic
ranking used the pre-existing pinned CPU [E5 pair](decisions.md#component-inventory).
Use the [local setup](../README.md#local-quickstart). No external model
requests, upload, AWS operations or remote CI were part of this run.

```powershell
$env:NEAT_GRAPH_TEST = '0'
$env:NEAT_RANK_TEST = '1'
python -B -m py_compile @(git ls-files '*.py')
python -B -m unittest discover -s tests -v
python -B -m neat.demo evaluate dev
python -B -m neat.demo evaluate holdout
python -B -m neat.demo bench-eval
python -B -m neat.demo relay-eval
python -B -m neat.demo valve-eval
$env:NEAT_GRAPH_TEST = '1'
python -B -m unittest discover -s tests -v
python -B -m neat.demo smoke
python -B -m neat.demo compare
python -B -m neat.demo query "From the guide, where does seat check point in the schematics?" --corpus valve --semantic --edition r1 --generation 1
```

- Compiled 48 tracked modules. The fast run reported `Ran 129 tests in 18.838s`,
  `OK (skipped=24)`. The full run reported `Ran 129 tests in 885.605s`,
  `OK` with no skips. The opt-in graph suite and the paired runs used
  separate disposable graphs and overlapped in time.
- Smoke verified both redirect kinds, two graph-off abstentions and two
  stale denials. B23(J) moved 3–4 → 4–5 → 3–4 while B-1/B-2 stayed fixed.
  The retained four-probe comparison found the expected candidate at
  k=3 in 2/4 lexical and 4/4 E5 probes. B16B outranked B16A for “paper wing”.
  This candidate-only experiment is separate from complete evidence.
- The direct Valve CLI returned `sources` for seat check. Its DIRECT step
  reopened “seat check: See V32A.” on guide page 1 (G-1). REFERENCES
  reopened “Figure V32A: Seated plug.” and “Figure V32A (continued):
  Return spring on the seated plug.” on schematics pages 1 and 2
  (V-1 and V-2). The output locates both original pages.

### Operator-format rehearsal

Export the frozen development cases using the
[README example](../README.md#valve-and-operator-verification).
The workshop directory is a separate, locally authored example with two
originals and six cases. It is outside Git. A different operator can supply
a new pack using the same contract.

```powershell
python -B tools/verify_handoff.py --pack out/valve-pack --semantic
python -B tools/verify_handoff.py --pack out/operator5d --semantic
```

| Project pack | Required support | Negatives | Clarifications | Reopened | Extra | Revocation | Result |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| Valve development | 12/12 | 6/6 | 2/2 | 23 | 0 | checked | passed, exit 0 |
| Workshop | 4/4 | 1/1 | 1/1 | 9 | 0 | checked | passed, exit 0 |

| Input | Valve SHA-256 | Workshop SHA-256 |
| --- | --- | --- |
| Manifest | `9d9075cbad211e3a58943d02a22fe9cd4ed03022558bfce2b3a7dcbc23e6c2d0` | `d2e4ec3b7d95d107b60e4ce27b0b100fd11e99c5a4312040cfa4557646a65d9b` |
| Cases | `79a11af3cba35da57a2a058c0ae4e7afcc510eb380b716425533f9010636c8ca` | `483593f3bd1bc8a8a3cb671eeff1ebbeb2575b978fac4013f2d8eef6fa2c4d8e` |

Each run verified the inventory, repeated ingestion, reconstructed the
projection from fresh extraction, checked graph paths and re-read all
original links. Source returned 200 for the original, 206 for bytes from
offset 5 to EOF and 416 for a range beyond EOF. Both restricted identities
received 404 on direct and range requests. Empty grants at generation 2
withheld both the old and updated links and denied a new search.

The [required-positive control](../tests/test_handoff.py) used the actual
schema 1 CLI with two required supports, one intentionally absent. It
reopened one valid link, clarified and abstained correctly, recorded
zero extras and verified revocation. It still returned `passed: false`
and a nonzero exit because only 1/2 positives succeeded. A malformed
input also failed without returning the supplied path or case content.

An engineering rehearsal exercises the verifier. Independent Gate 3
acceptance requires another operator to supply and review new synthetic
documents and expectations and report the result without project coaching.

### Local artifact checks

Existing pinned dependencies and the two E5 files were already cached.
The system did not download new packages or models. See the
[earlier offline inputs](#offline-artifacts) for the prior reader payload,
lock and local reconstructed wheels. The build process verified both
model digests as UID 65534. The final build reused that layer. The
container check read and hashed the two files again from inside the
image and required mode 0444. The wheel directory was available only
during the build. No E5 host volume was mounted at invocation.

```powershell
$env:NEAT_READER_BASE=(Resolve-Path out/review-6801984/out/reader.zip).Path
$wheels=(Resolve-Path out/wheels5c).Path
$models=(Resolve-Path out/models).Path
podman build --pull=never --network=none --platform linux/amd64 --target ingest -t localhost/neat-ingest:pilot1 -f Containerfile .
podman build --pull=never --network=none --platform linux/amd64 --volume "${wheels}:/opt/wheels:ro" --build-context "models=${models}" --target search -t localhost/neat-search:pilot1 -f Containerfile .
python -B tools/package.py
python -B tools/check_packages.py
podman image inspect --format '{{.Id}} {{.Os}}/{{.Architecture}}' localhost/neat-ingest:pilot1 localhost/neat-search:pilot1
git status -s
```

| Artifact | SHA-256 of ZIP bytes or local linux/amd64 image ID |
| --- | --- |
| `out/reader.zip` | `2496c788114f168d47c7d15d95278e9c5789c50cf111187790bc31ef5cf51db4` |
| `localhost/neat-ingest:pilot1` | `5c07372413acc262abdc59948bb11130c45c1398e1cf6cdee1251a1300459153` |
| `localhost/neat-search:pilot1` | `4e62d74fe35bed25bd64c309d1ab6bbc9971bf42b793284e2b6ea4155d8585ba` |

The ZIP passed isolated imports and anonymous denial. Ingest passed r1
and identical retry for schema 1 Stagecraft and schema 2 Lumen, Relay
and Valve. Search returned 404 before model initialization for an
anonymous caller, then used real local E5 for an authenticated marker
lookup against a direct-path test graph. Both images ran with network
disabled, read-only root and a writable temporary filesystem. The CLI
and graph suites above exercised actual Neo4j separately.

All artifacts stayed local and untracked. The image identifiers describe
this build only. No cold build, registry digest, hosted model, AWS service,
Lambda orchestration, production identity or independent handoff was
verified. The existing templates, original fixtures and historical
score tables are unchanged.

## Card 5c

**Local review, 2026-12-21 UTC. The Relay coverage gate remains open.**
The first v3 held run returned complete support on **7/9** Relay positives
(77.8%). The minimum of 85% requires 8/9. No selector edits followed
this observation. Stagecraft and Lumen met their retrieval thresholds.
All three corpora passed the measured negative, clarification, relevance
and source integrity checks with v3 E5. A gate on retrieval does not
establish correctness on arbitrary future questions.

- Base `daa466954602e432b3b9a92085e9c2266b17eaef`. The
  [v2 diagnostic](build-plan.md#card-5c-sequence) records the paired Lumen
  observations and first failure stages before changing ranking. The
  [earlier Lumen receipt](#lumen-review--2026-12-21-utc) is unchanged.
- Requirements and fixtures frozen at `6c6bf01dd919d06573bc6f9bd69b57a708b8db85`.
  Tested implementation `16b2c977ff46887baedd0cfcf3921c37af2cf9fc`.
  [Relay questions and truth](../tests/relay_cases.py) SHA-256
  `974ed79caa1a11695963eb49186283fbe536534727715356f44fe26726ecf757`.
  Stagecraft and Lumen matrix digests remained
  `7282d737436b678a8132855e73039e53e5dfb6f5cb98c3e1da1e7ee0a7614245`
  and `9ba1664f33dc1438635e028fab9253dd99d74c655afcd8d16b7d43617405708e`.
  Relay development and held groups have no duplicate normalized questions.
  The scenarios were supplied and the wording is project-authored.
  Treat the older corpora as post-inspection regressions and Relay as a
  frozen project evaluation. Independent blind testing is outstanding.
- Each CLI run used the same synthetic r1 originals across five variants.
  The [shared harness](../tests/relay_gate.py) checks byte pins and manually
  specified paths, keeping earlier gates and matrices intact. The semantic
  variants use the same verified local E5. The redirect ablation keeps
  Neo4j authorization and direct resolution active.

### Complete support at k=3

Complete means all required seed keys and their full ordered evidence paths.
The first five numeric columns are complete positives over supported requests.
The final three columns are for v3 E5 with redirects. They count correct
negative abstentions, exact clarifications without evidence and reopened links.

| Set | v1 E5 | v2 E5 | v3 lexical | v3 E5 redirects off | v3 E5 | Abstain | Clarify | Links |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Stagecraft dev | 9/10 | 10/10 | 7/10 | 7/10 | 10/10 | 5/5 | 1/1 | 21 |
| Stagecraft holdout | 8/9 | 8/9 | 4/9 | 8/9 | 9/9 | 2/2 | 1/1 | 16 |
| Lumen dev | 8/12 | 11/12 | 9/12 | 9/12 | 12/12 | 6/6 | 2/2 | 27 |
| Lumen holdout | 4/10 | 4/10 | 5/10 | 8/10 | 10/10 | 3/3 | 2/2 | 16 |
| Relay dev | 5/12 | 6/12 | 9/12 | 8/12 | 11/12 | 6/6 | 2/2 | 25 |
| Relay holdout | 3/9 | 3/9 | 5/9 | 5/9 | 7/9 | 5/5 | 2/2 | 10 |
| Total | 37/62 | 42/62 | 39/62 | 45/62 | **59/62** | **27/27** | **10/10** | **115** |

With v3 E5 there were no partial returns, extra seeds or irrelevant links.
Disabling redirects reduced complete support by 14. Removing E5 reduced it
by 20. These are paired differences on a small set. Direct references and
related passages remain distinct in the response. There are no generated
answers or inferred diagram details.

Across all 495 requests the harness reopened 433/433 evidence links
(74, 87, 81, 76 and 115 respectively). This includes four unwanted links
on v1 and two on v2. Both older selectors abstained on 25/27 negatives.
They returned unsupported excerpts on Lumen held 13 and Relay development 15.
They clarified 6/10 and 7/10 respectively. All three v3 variants had zero
unwanted links and passed all negatives and clarifications.

For every link the harness issued a fresh authorized Source request, checked
the original bytes and hash, immutable version, edition, generation, build,
document, evidence ID and physical-page fragment. It re-extracted text
once per distinct returned original in each run and compared method, index,
printed label, line, offsets, verbatim quote and text hash. No application
grant or GET result was reused. An authentic PDF can still be irrelevant.

### Observations and first missing stage

- The former Stagecraft wing contrast and Lumen filter contrast now
  distinguish the requested siblings. Lumen held case 13 withholds the
  ready-light passage because it supplies no duration. Relay returned
  “15 seconds” on schedule page 2 (K-2) and withheld unsupported coil timing.
- Relay development 7 abstained at the semantic margin. The general
  warning-light paraphrase scored about 0.842 for the fault lamp and
  0.834 for the hold coil before equal overlap credit. The lead was below
  0.03. The direct fault-lamp request in the held group reopened diagram
  page 4, printed 9, with OCR text under a native page marker.
- Relay held 2 abstained before scoring. “From the manual” and “in the
  diagrams” were treated as conflicting destination filters. The development
  request with a possessive source and one destination returns the manual
  entry and both D14A pages (D-1 and D-2). The separate prose reference
  from M-3 to D14B on D-3 also reopened.
- Relay held 5 abstained on the spare-kit count. The count check treats
  “each item” as row terms. Neither appears on a numbered S5 row. The
  source has valid counts. Both residual held cases need fresh development
  examples and another evaluation split before changes to the selector.

### Local execution

Windows, CPython 3.12.7, Tesseract 5.5.0.20241111, Podman 5.7.1 with
Linux amd64 containers, Neo4j Community 5.26.12 over loopback, local
[approved E5 and English OCR data](decisions.md#component-inventory).
No network inference, hosted requests, cloud operations or CI runs.
The graph suites used the real engine. Cloud request boundaries used
test adapters and injected synthetic identities.

```powershell
$env:NEAT_GRAPH_TEST = '0'
$env:NEAT_RANK_TEST = '1'
python -B -m py_compile @(git ls-files '*.py')
python -B -m unittest discover -s tests -v
python -B -m neat.demo evaluate dev
python -B -m neat.demo evaluate holdout
python -B -m neat.demo bench-eval
python -B -m neat.demo relay-eval
$env:NEAT_GRAPH_TEST = '1'
python -B -m unittest discover -s tests -v
python -B -m neat.demo smoke
python -B -m neat.demo compare
```

Compilation passed for 44 files. The first suite reported
`Ran 108 tests in 36.921s` and `OK (skipped=22)`, deferring the graph suite.
With both flags enabled the result was `Ran 108 tests in 532.630s` and
`OK` (108 passed, no skips). This includes revocation during scoring,
missing source request parameters, altered edge rejection, stale edition,
unauthorized byte ranges and [Relay rollback](../tests/test_pilot.py).
On promotion to r2 and rollback to r1, D14B moved 3 → 4 → 3, the printed
9 OCR page moved 4 → 5 → 4 and spring clips changed 4 → 8 → 4.
All four evaluations exited 0. Their measurement status is separate from
the coverage gate above.

The `smoke` run passed. It reopened 2 SEE_ALSO supports, 3 REFERENCES
supports, one each for B16A/B/C, I4 and the OCR marker, and 2 for T4.
Both redirect-off checks abstained. Two stale links were withheld.
B23(J) moved from viewer pages 3–4 to 4–5 and back with printed B-1/B-2.
Authorized byte ranges returned 206. The limited reader received 404.

The retained four-probe `compare` command uses the earlier candidate route
with expansion disabled. Expected-in-top-three was 2/4 lexical and 4/4 E5.
E5 ranked B16B ahead of B16A on “paper wing”. This is candidate recall only.

The [draft CLI example](../README.md#relay-and-local-routing) produced
a validated temporary projection with 8 manual, 5 diagram and 2 schedule
assets including prose headings. The draft still needs human review.
All three single or bundled fixture round trips were checked.

### Offline artifacts

The local build used pre-existing ingest layers, an offline Linux amd64
wheel mount and the exact prior reader payload. These are machine-local
prerequisites. The commands do not bootstrap an empty offline machine.

```powershell
$env:NEAT_READER_BASE=(Resolve-Path out/review-6801984/out/reader.zip).Path
$wheels=(Resolve-Path out/wheels5c).Path
podman build --pull=never --network=none --platform linux/amd64 --target ingest -t localhost/neat-ingest:pilot1 -f Containerfile .
podman build --pull=never --network=none --platform linux/amd64 --volume "${wheels}:/opt/wheels:ro" --target search -t localhost/neat-search:pilot1 -f Containerfile .
python -B tools/package.py
python -B tools/check_packages.py
podman image inspect --format '{{.Id}} {{.Os}}/{{.Architecture}}' localhost/neat-ingest:pilot1 localhost/neat-search:pilot1
git status -s
```

The packager checked the reader dependency lock
`eae71d368e58ec248a24cdeaa46bb25ff6cfab102e55e2adfd45aac6eac8f1cd`
and previous ZIP `8262a997ef6bd84fe6c79e8a30975d846c72ebc186c590e50416be6755c74474`.
Only dependency files were reused. The 33 local wheels were reconstructed
from previously installed dependency files in cached Linux images and
reader dependencies, using installed RECORD hashes. They are rehearsal
inputs, without a fresh upstream wheel provenance check. SHA-256 of the
filename-sorted LF wheel inventory (`sha256  filename`) was
`8a27704130f07f76930d437458823e0c4f80ac56878fbb9a5838a118417a40ed`.
The tested [search requirements](../requirements-search.txt) pin all six
direct packages. No new model, package download or hosted service was used.

The first package run failed on Relay. The test harness constructed
`sources/bench/r1/...` for both bundles. Ingest rejected the scope
mismatch. The sole change after scoring was to form the path with the
fixture's actual scope in [the checker](../tools/check_packages.py).
The initial scoring revision `8f849ba` differed from the recorded
implementation only on that line. No runtime, model, assertions, questions
or package inputs changed. Recompiled all modules and repeated
`python -B tools/check_packages.py` against the same artifacts with
all checks passing. The full host and paired runs were not repeated
for this packaging-only correction.

| Artifact | Local result | SHA-256 (ZIP bytes or local image ID) |
| --- | --- | --- |
| `out/reader.zip` | All ten app modules match disk. Isolated ZIP import including NLP and anonymous 404 passed. | `d9250179174e9b0b0ede16b14828f2f087ffd7db36e8e02a7d8700b711096fff` |
| `localhost/neat-ingest:pilot1` | Linux amd64. Stagecraft r1 schema 1, Lumen and Relay r1 schema 2 passed ingestion and identical retries. | `05bcb66411d86f09f18674749e1d86d56a15a315908035f4de9797f49898cecf` |
| `localhost/neat-search:pilot1` | Linux amd64. Anonymous 404 before scoring and authorized local E5 lookup returned the marker OCR excerpt on page 6. | `7647c3b84788215170b27775308a71bdb3a7839b241773b594c26e13ad471a48` |

Both image checks ran with no network, read-only root and a writable
temporary filesystem. Search used a direct-path graph test adapter and
read-only model mount. The ZIP test refused socket operations. These
checks invoke handlers, without Lambda runtime orchestration. The IDs
above refer to this local build. A clean dependency bootstrap, distribution,
model delivery to Lambda, real cloud identity and deployment remain
unverified. Neither template was applied. All generated artifacts remain
outside version control.

### Direct CLI readback

After the packaging check I also ran the real query entry point against
fresh local Neo4j with the development question below.

```powershell
python -B -m neat.demo query "What should I clean the silver contact pad with, and should the brush be wet or dry?" --corpus relay --semantic --edition r1 --generation 1
```

This returned `candidates` with a single related hybrid hit, `lint brush`.
The CLI reopened both pinned originals. The manual on viewer page 3
(M-3) says “Inspect the silver contact pad with a dry lint brush; see
Figure D14B.” Its `REFERENCES` edge ends at “Figure D14B: Lifted armature.”
in diagrams on viewer page 3 (D-3). The user sees both verbatim excerpts.
No wet/dry advice or interpretation was generated.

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

## Card 5e baseline

R29–R32 before changes, local application revision
`08449ddba97d7670e3e44e1b688178398e889c22`. Python 3.12.7, graph tests
off, rank tests on. `python -B -m unittest discover -s tests -v` ran 129
with 24 skips and zero failures. Fresh r1 extraction and exact-first
selector replay gave 108/135 lexical and 135/135 E5, zero negative returns.
These are visible project regressions.

The supplied Valve list actually contains 31 questions. Its 62 trials
reproduced 25 failures, of which 17 were failures to abstain. The reported
35-question denominator and 15 leaks could not be reproduced. Preserve
the list in order, with four explicitly separate development probes for
the requested 35. [Probe file](../tests/paraphrase_cases.py) SHA-256
`4a70dc5e9b5ec53f581200cab1fd04c14869f72350624cc4901305df862e840c`.

| Baseline | Lexical | E5 |
| --- | ---: | ---: |
| Valve review | 19/31 | 18/31 |
| Additional Valve development | 2/4 | 2/4 |
| POOL | 8/19 | 8/19 |
| Correct negative abstentions across 475 generated cases | 172/354 | 172/354 |
| Positive support across 475 generated cases | 59/121 | 59/121 |

[Generator](../tests/invariants.py) SHA-256
`c243c1d00c22dda7fbeebe351d810f0122da24f6a9a84586ecdf7a7ba21a8c3e`.
`python -B -m tests.invariants` produced case SHA-256
`1a64b5f36da5ddeb07b9a1db558acf0c18281ec7625f73eeefc434dd41393a81`.
Both lanes gave 19/133 COUNT_NEG, 49/49 COUNT_POS, 139/207 UNIT_NEG,
19/29 SCOPE (5/15 positive, 14/14 negative) and 5/57 CURRENCY.
All five families are project-authored. No independent prediction is implied.

The drafting boundary classified 8/12 review lines correctly.
`python -B tools/verify_handoff.py --pack out/operator5e-reordered --semantic`
exited 1 after reversing only the workshop ambiguity choices. It reported
4/4 complete, 1/1 abstained, 0/1 clarified, 9 reopens, zero extras and
successful revocation.

## Card 5e results

Local Windows run, 2026-12-21 UTC, CPython 3.12.7, Tesseract
5.5.0.20241111, Podman 5.7.1 with Linux amd64 containers,
Neo4j Community 5.26.12 and the [pinned local E5 pair](../neat/rank.py).
See [the baseline](#card-5e-baseline) and [ADR 5](decisions.md#adr-5--separate-paraphrase-safety-pack-acceptance-and-offline-reproducibility).

| Local checkpoint | Commit |
| --- | --- |
| Base, Card 5d | `08449ddba97d7670e3e44e1b688178398e889c22` |
| Frozen probes, generator and original counts | `836251a653616dfd389c2818c55c390539088634` |
| Tested implementation | `dc681c75a135020b6049f07e05854ef24e6b3fb4` |

### R29 and R31

Reproduced the review with a fresh r1 projection per corpus. The 31
reviewer questions, four separately identified additions and 19 POOL
checks gave 54/54 in **each** lane (23 expected seeds, 31 abstentions).
All eight stock rows and four prose boundaries were classified correctly.
The actual draft CLI retained the rows in a single synthetic PDF through
projection and re-ingest. The regex alone was insufficient. The original
validator rejected any table row beginning with a caption noun, and a
bare typed reference such as “per Figure K9” still needs to end the table.
Tests also reject captions and malformed continuations used as rows.

| Generated family | Lexical pass | E5 pass |
| --- | ---: | ---: |
| COUNT_NEG | 133/133 | 133/133 |
| COUNT_POS | 49/49 | 49/49 |
| UNIT_NEG | 207/207 | 207/207 |
| SCOPE | 29/29 | 29/29 |
| CURRENCY | 57/57 | 57/57 |

Both lanes abstained on 354/354 generated negatives and selected the
expected seed on 121/121 positives. No missed IDs. Counts are per trial.
Probe families and earlier questions can overlap. The templates and
Valve probes are known engineering checks. They provide no independent
estimate of performance on unseen language or other document layouts.

The graph test took every tenth entry starting at index zero in the
sorted inventory. It published four separate scopes in one disposable
Neo4j instance. In **each** lane, 11/11 positives, 37/37 abstentions and
23/23 link reopens passed through the handlers. There were no misses.
This samples 48 questions, so the selector totals above must not be read
as 475 graph-backed reopens.

### Paired CLI replay across four corpora

All groups here are post-inspection regressions, including Valve. They
use the same k=3 budget and active edition per run. The first five score
columns show complete support over positive cases. The last four describe
the current v3 selector with local E5 and typed redirects.

| Group | v1 E5 | v2 E5 | v3 lexical | v3 E5 redirects off | v3 E5 | Abstain | Clarify | Links | Unwanted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Stagecraft dev | 9/10 | 10/10 | 7/10 | 7/10 | 10/10 | 5/5 | 1/1 | 21 | 0 |
| Stagecraft holdout | 8/9 | 8/9 | 4/9 | 8/9 | 9/9 | 2/2 | 1/1 | 16 | 0 |
| Lumen dev | 8/12 | 11/12 | 9/12 | 9/12 | 12/12 | 6/6 | 2/2 | 27 | 0 |
| Lumen holdout | 4/10 | 4/10 | 5/10 | 8/10 | 10/10 | 3/3 | 2/2 | 16 | 0 |
| Relay dev | 5/12 | 6/12 | 9/12 | 9/12 | 12/12 | 6/6 | 2/2 | 26 | 0 |
| Relay holdout | 3/9 | 3/9 | 6/9 | 6/9 | 9/9 | 5/5 | 2/2 | 16 | 0 |
| Valve dev | 8/12 | 9/12 | 10/12 | 9/12 | 12/12 | 6/6 | 2/2 | 23 | 0 |
| Valve holdout | 4/9 | 4/9 | 6/9 | 6/9 | 9/9 | 5/5 | 2/2 | 17 | 0 |
| Total | 49/83 | 55/83 | 56/83 | 62/83 | 83/83 | 38/38 | 14/14 | 162 | 0 |

The active E5 lane met 135/135 expectations. All 162 link occurrences
were independently reopened and compared with fixture truth. The
current lexical lane met 108/135 with 115 reopens. Both current lanes
withheld all 38 negatives, clarified all 14 ambiguities and returned zero
extra links. The redirects-off variant retained those protections.
Historical v1 and v2 comparators each abstained on only 35/38 negatives,
with 12 and 5 extra links respectively. They are evaluation-only controls.

The 27 lexical misses by one-based split index were

- Stagecraft dev 5, 6, 8 and holdout 1, 3, 5, 8, 9
- Lumen dev 8, 10, 11 and holdout 1, 5, 6, 9, 10
- Relay dev 4, 7, 11 and holdout 3, 4, 5
- Valve dev 2, 6 and holdout 3, 4, 6

### R30 verifier

Both `--models out/models` runs reported `lane=v3_e5`, the clean tested
revision, model digests matching the pinned pair, `stage=done`,
`failed_cases=[]` and `passed=true`. Both passed full, range and
unsatisfiable reads, limited and unrelated reader denials and revocation.

| Local rehearsal | Complete | Abstain | Clarify | Reopens | Extra |
| --- | ---: | ---: | ---: | ---: | ---: |
| Valve development | 12/12 | 6/6 | 2/2 | 23 | 0 |
| Workshop with reversed choices | 4/4 | 1/1 | 1/1 | 9 | 0 |

| Input SHA-256 | Valve | Reordered workshop |
| --- | --- | --- |
| Manifest | `9d9075cbad211e3a58943d02a22fe9cd4ed03022558bfce2b3a7dcbc23e6c2d0` | `d2e4ec3b7d95d107b60e4ce27b0b100fd11e99c5a4312040cfa4557646a65d9b` |
| Cases | `79a11af3cba35da57a2a058c0ae4e7afcc510eb380b716425533f9010636c8ca` | `224f35d0be09861f81c45dc9c19194fec9f97eff2121637c3e559087fac93111` |

A separate missing-positive control returned nonzero at `stage=done`
with `failed_cases=[{"n":4,"mode":"support","status":"abstained"}]`.
Only 1/2 required positives succeeded. One correct reopen, no extra
links and successful revocation did not override the failure. Invalid
pack tests stopped at `pack` without echoing input text or paths.

### Reproduction at the implementation commit

Use the [local prerequisites](../README.md#local-quickstart), the two
preverified E5 files and cached local graph image. No installer or
external endpoint is needed for the following commands.

```powershell
$env:NEAT_GRAPH_TEST = '0'
$env:NEAT_RANK_TEST = '1'
python -B -m py_compile @(git ls-files '*.py')
python -B -m unittest discover -s tests -v
python -B -m neat.demo evaluate dev
python -B -m neat.demo evaluate holdout
python -B -m neat.demo bench-eval
python -B -m neat.demo relay-eval
python -B -m neat.demo valve-eval
$env:NEAT_GRAPH_TEST = '1'
python -B -m unittest discover -s tests -v
python -B -m neat.demo smoke
python -B -m neat.demo compare
python -B tools/verify_handoff.py --pack out/valve-pack --models out/models
python -B tools/verify_handoff.py --pack out/operator5e-reordered --models out/models
git status -s
```

The two pack directories are local test inputs outside Git. Regenerate
the Valve development pack using [the documented export](../README.md#valve-and-operator-verification).
For a portable equivalent to the reordered test use
`python -B -m unittest -v tests.test_handoff` with graph testing enabled.
The suite invokes `tests.test_invariants` in fresh processes to bind the
pinned model before native PDF libraries on Windows.

Compiled 53 tracked Python files. The graph-off run completed 148 tests
(122 passed and 26 skipped). The full run passed 148/148 without skips.
The smoke CLI withheld both stale links and abstained twice with graph
expansion disabled. It verified B-1/B-2 at physical pages 3–4 in r1,
4–5 in r2 and 3–4 after rollback at generation 3. The small comparison
CLI recovered the expected seed in the top three for 2/4 lexical and
4/4 E5 probes. This comparison measures retrieval only.

### R32 private packaging and cold replay

Follow the [normal package commands](../README.md#local-lambda-rehearsal).
Both image builds used local cached dependency layers and
`--pull=never --network=none`. Verified reader imports and anonymous
denial, all four ingestion and retry checks and an authorized E5 lookup
with injected local test adapters. Both containers ran read-only with
network disabled. Search needed no runtime model mount.

| Tested artifact at `dc681c7` | SHA-256 or local image configuration ID |
| --- | --- |
| Reader ZIP | `dcd847ab18a1e7e87b0246b012b853bfffe6c67c49ba0b3048c9a680a5edaf11` |
| Ingest image ID | `e313be8ffac513676a8dbe4d9197afe9e7cc8b1a6ecafdd3895e2cabd685098e` |
| Search image ID | `e8f2dce79692e2c4b9ad9b7510c79f5b025dc00fd816234c99d19d0ffb42739a` |
| Ingest OCI archive | `14fde65811a909f6b76124a69cd9b3f037d2d29c81d2f1afae0a1e4a8d21ad44` |
| Search OCI archive | `dd2c6db1ee68a4960ce01660206584ea82d30a62c1f995f44fda4b5771c0bf9e` |
| Kit SHA256SUMS | `8167cae0316bd7977f4f5bb48c363f29fba11214e5a971df6c5611a00e68f4b4` |
| No-cache search ID | `942811063fbbf434728cca8cca6d5473e8acfe7a8e5e899c0a305a68c96ac4f1` |

Ran `python -B tools/export_kit.py` from the clean implementation.
Separately rehashed 43/43 payload files. OCI manifest and configuration
links verified. The wheel inventory contains 33 local search repacks
with aggregate SHA-256 `8a27704130f07f76930d437458823e0c4f80ac56878fbb9a5838a118417a40ed`.
Archive bytes and local image IDs serve different purposes.

```powershell
python -B tools/cold_replay.py --kit out/handoff-kit/dc681c75a135020b6049f07e05854ef24e6b3fb4
```

**Exit 1, `passed=false`, stage `missing_ingest_inputs`.** The clean local
clone used `git clone --no-hardlinks` and detached checkout at the exact
implementation. The rebuilt ZIP was byte-identical. The local search build
with `--pull=never --no-cache --network=none` passed its mount-free package
check with a different image ID. No complete no-cache ingest build was
possible. The pinned base and existing dependency image had neither the
original Debian archives nor the ingest Python wheel set. The search
cache lacks Docling Core, Docling Parse, Pillow and PDFium wheels. The
required operator inputs and separate approval digest are described in
[the offline replay instructions](../README.md#private-kit-and-offline-replay).
The two-image functional gate remains open. No new dependency download,
cloud, hosted model, remote CI, deployment or external kit transfer ran.

### Freeze boundary

The local `card5e-freeze` tag designates the documentation successor
of the tested implementation. No sealed pack was obtained, examined or
run. A future independently supplied synthetic pack requires a separate
one-run-per-lane record on that frozen revision. Do not change retrieval
or expected answers in that record. Independent handoff and release
approval remain open.

## Card 6 results

**Draft for review. The independent handoff gate is open.** The latest
previously unseen project set reached 23/27 in each mode. All returned
links passed readback, but four supported requests had no complete result.
Source verification measures whether a returned citation opens the right
page. It cannot recover a missing result or settle disputed expectations.

The public reader implementation is
`531fd21bb655652ff225d85b6bf5aa1f27e26d57`. We compared its runtime and packaging
files byte for byte with the tested local snapshot. This review series
omits three private evaluation modules and the private receipts. One
development table identifier was renamed to avoid an accidental overlap.
The following public tests ran again on the review branch.

### Frozen and visible regressions

| Selector check | Lexical | Local E5 |
| --- | ---: | ---: |
| Four existing synthetic matrices | 108/135 | 135/135 |
| Complete support within those matrices | 56/83 | 83/83 |
| Abstention within those matrices | 38/38 | 38/38 |
| Clarification within those matrices | 14/14 | 14/14 |
| Generated inventory checks | 475/475 | 475/475 |
| Review probes | 54/54 | 54/54 |
| Context requests | 42/42 | 42/42 |
| Original-page requests | 53/53 | 53/53 |
| Visual completeness checks | 44/44 | 44/44 |

These are repeated selector checks, including fresh extraction of the
pinned synthetic editions. E5 mode retains exact routes. The difference
between columns does not isolate the contribution of rank fusion. The
initial navigation reader recovered 19/19 supported commands and withheld
33/33 unsupported ones in the visible navigation set, up from 9/19 and
23/33 respectively. The remaining case was a correct clarification.

### Original-page results

Each row is a paired lexical and local E5 measurement, shown in that
order. The 28-, 32- and 27-case sets were created by separate assistants
within this project and held back from implementation until the relevant
freeze. Each set was new only in its first paired comparison. Subsequent
measurements on that set are regressions. No second team has signed off.
Case text, source files, expected keys and operator records stay local.

| Synthetic set and reader | Correct cases | Complete support | Clarified | Withheld correctly | Extra links |
| --- | ---: | ---: | ---: | ---: | ---: |
| 30, separate model at Card 5e freeze | 12, 11 of 30 | 5, 5 of 18 | 0, 0 of 4 | 7, 6 of 8 | 9, 13 |
| 30, reviewed regression on final reader | 27, 27 of 30 | 17, 17 of 18 | 2, 2 of 4 | 8, 8 of 8 | 3, 3 |
| 28, first comparison with Card 5e | 24, 26 of 28 | 13, 15 of 17 | 3, 3 of 3 | 8, 8 of 8 | 0, 0 |
| 28, initial contextual search | 22, 24 of 28 | 11, 13 of 17 | 3, 3 of 3 | 8, 8 of 8 | 0, 0 |
| 28, final regression | 24, 26 of 28 | 13, 15 of 17 | 3, 3 of 3 | 8, 8 of 8 | 0, 0 |
| 32, first comparison with contextual search | 25, 25 of 32 | 11, 12 of 16 | 1, 1 of 2 | 13, 12 of 14 | 1, 2 |
| 32, initial navigation reader | 24, 25 of 32 | 9, 10 of 16 | 1, 1 of 2 | 14, 14 of 14 | 0, 0 |
| 32, final regression | 29, 30 of 32 | 14, 15 of 16 | 1, 1 of 2 | 14, 14 of 14 | 0, 0 |
| 27, first comparison with initial navigation reader | 22, 22 of 27 | 8, 8 of 13 | 3, 3 of 3 | 11, 11 of 11 | 0, 0 |
| 27, final reader at first evaluation | 23, 23 of 27 | 9, 9 of 13 | 3, 3 of 3 | 11, 11 of 11 | 0, 0 |

- The 30-case pack was written by a separate model from the public format.
  Its original one-run-per-mode scores remain frozen. Two AI reviewers
  agreed with 27 of the 30 labels. Two contested clarifications account
  for the three extra links in each final run. Preserve all labels, including
  the third disputed case, pending human adjudication. One required positive
  was missed even apart from the two clarification disagreements.
- The 28-case regression recovered both lost figure lookups. Two E5
  requests still missed the expected support. Lexical search missed two
  more. The first 32-case comparison exposed a drop in recall even as
  unsupported returns fell to zero. Its final regression still misses a
  clarification and at least one supported request.
- On the newest 27 cases both modes missed the same four requests involving
  page location in a collection, a politely phrased two-page request,
  verbatim caption lookup and a document-qualified redirect.
  Each mode reopened 17 links. These misses are inputs for future
  evaluation design. The reader was frozen before seeing these results.

Across the eight final verifier runs, every one of the **224 returned
link occurrences** passed original-byte, locator, quote, full and range
readback checks. Invalid ranges, restricted readers and revocation were
also checked. No run satisfied every required expectation. All eight
completed at `stage=done` with `passed=false` and exit 1 as required.

### Local verification

Windows, CPython 3.12.7, Docling Parse 4.7.1, PDFium bindings 4.30.0,
ONNX Runtime 1.23.2, Tokenizers 0.21.4, Neo4j driver 6.0.3 and disposable
Neo4j Community 5.26.12 in Podman. The public branch compiled 60 tracked
Python files. Host discovery passed 145 tests with 27 graph tests skipped.
The graph-enabled run on the byte-matched local implementation passed
172/172 tests, including the real search, source and revocation paths.

Use the [local setup](../README.md#local-quickstart) with the pinned E5
files already available. Run the development checks from the checkout root.

```powershell
$env:NEAT_RANK_TEST = '1'
$env:NEAT_GRAPH_TEST = '0'
python -B -m py_compile @(git ls-files '*.py')
python -B -m unittest discover -s tests -v
python -B -m tests.invariants
python -B -c "from neat import rank; from tests.test_navigation import evaluate; print(evaluate(None)); print(evaluate(rank.scorer()))"
python -B -c "from neat import rank; from tests.test_visual_completeness import score; print(score(None)); print(score(rank.scorer()))"
$env:NEAT_GRAPH_TEST = '1'
python -B -m unittest discover -s tests -v
python -B -m neat.demo query "Please retrieve both original pages of Figure B23(J)." --semantic --edition r1 --generation 1
```

The CLI reopened two native captions on viewer pages 3 and 4, printed
B-1 and B-2. For a separate [operator pack](asset-contract.md#handoff-pack),
use the commands below with the same reviewed input in both modes.
The aggregate private comparisons above cannot be replayed from Git alone.

```powershell
python -B tools/verify_handoff.py --pack out/operator
python -B tools/verify_handoff.py --pack out/operator --models out/models
```

The offline package checks used cached dependency layers, a pinned reader
dependency ZIP and the local model pair. We rebuilt the ZIP on the public branch
and verified an identical SHA-256. The ZIP loaded in isolation.
Ingest passed four synthetic editions with identical retries. Search ran
read-only without a model mount, checked baked E5, withheld anonymous
requests and served an authorized lookup against a test graph. The CLI
and integration suite exercised real Neo4j separately.

| Local artifact | ZIP SHA-256 or image configuration ID |
| --- | --- |
| Reader | `bf9d19fb4a35264763b4a7cd5cb943130a00a73dfe1dd11d6755bb8ef71b0fbe` |
| Ingest | `f6694008a3e4d745e6c52ca70b4796cc5bffe1011076a4508df6d3937988cf9d` |
| Search | `d152b6cc95b2d34c075837259cebd38f294458073eeb514191303bfaf35ab0ed` |

The image IDs are local configuration identifiers. The earlier missing
offline ingest inputs still block a full cold replay. There was no new
hosted model call, deployment, artifact distribution or cloud validation.

## Card 6b review results

**Draft.** The [R42-R45](spec.md#card-6b-safety-and-navigation)
regressions passed on the reviewed examples. A fresh operator evaluation,
a real Neo4j replay and the offline image checks remain open on this revision.
Keep the [earlier results](#card-6-results) as recorded. All previously
inspected sets below are regressions.

- Baseline `e9a4a6decb5abdf4cc2b6492018efa3ea4afac96`
- Safety controls `8e15f64ec8022710624944fd5ffa98989dc539b9`
- Frozen reader `1d3e9d60c161bbef3d7d086021e74131d0f66286`

### Measured changes

The extra controls use the visible synthetic development inventory. The
table family varies missing modifiers, superlatives and explicit identifiers.
The document family checks wrong source and destination qualifiers.
Both modes produced the same counts.

| Correct abstentions | Before | Frozen reader |
| --- | ---: | ---: |
| Table property | 10/40 | 40/40 |
| Navigation scope | 14/20 | 20/20 |

We found two additional ways a row could appear supported. A literal ID
could bypass candidate filtering. A measured value could also supply the
number of a different row. The reader now checks the row at the common
support boundary, including the subject, numbered label and applicable unit.
A source appositive qualifies the entry. A redirect verb still qualifies
its destination. The reader keeps singular panel requests blocked.

### Regression evidence

The desktop checkout was read-only. We compiled the candidate modules
in memory, verified the contents against the frozen GitHub files and
ran 47 existing selector tests plus 12 added tests. All 59 passed.
Both selector modes passed the original 475 invariants, 54 review probes,
42 context, 53 navigation and 44 visual completeness cases. The 60 new
cases run separately to preserve the original generator sample and case
digest. Together the two invariant groups exercise 535 cases per mode.

We used CPython 3.12, cached local E5, the real extraction and OCR path,
SQLite in memory and a graph test double using the graph publication plan.
The handler checks exercised ingest, identical retries, index and search
with ten pinned synthetic originals. The 135 public cases produced these
results.

| Mode | Complete support | Clarified | Withheld | Total |
| --- | ---: | ---: | ---: | ---: |
| Lexical | 56/83 | 14/14 | 38/38 | 108/135 |
| Local E5 | 83/83 | 14/14 | 38/38 | 135/135 |

The private comparisons used the same reader and the verifier's exercise
routine with a graph test double. We verified the previous input digests,
re-extracted the PDFs and checked original bytes, ranges, denials and
revocation. No fresh questions were consumed.

| Previously inspected cases | Lexical | Local E5 | Links checked, lexical / E5 | Extra links per mode |
| --- | ---: | ---: | ---: | ---: |
| Earlier project set | 26/28 | 28/28 | 33 / 38 | 0 |
| Navigation | 32/32 | 32/32 | 30 / 30 | 0 |
| Visual completeness | 27/27 | 27/27 | 25 / 25 | 0 |
| Separate model, original labels | 28/30 | 28/30 | 36 / 36 | 3 |
| Separate model, owner diagnostic | 30/30 | 30/30 | 36 / 36 | 0 |

The two lexical misses in the earlier project set are cases 4 and 16.
The separate model's original cases 19 and 20 remain mismatches. They
account for three extra link occurrences per mode against the original
labels. The diagnostic is a separate reading of the same cases, with no
change to the original inputs, scores or first-run record.

| Case | Owner decision for the diagnostic |
| --- | --- |
| 19 | Return both named passages for explicit comparison. |
| 20 | Return the uniquely qualified subtype. |
| 27 | Retain abstention because the table counts another object. |

### Verification still needed

The Podman socket was unreachable and the session could not create its
VM lock file. The checks above do not establish Neo4j behavior or a full
CLI or package pass. In memory we reproduced the previous reader ZIP
digest from the pinned dependency archive, assembled the candidate with
the same layout and checked its CRCs and module compilation. Candidate
in-memory SHA-256 was
`50a32a73f399f6124bb30fbf51d49e39facdc5b0b4ecb802aefb9b166110097f`.
There is no new persisted ZIP, image receipt or exported kit.

On a writable checkout of the frozen reader, use the
[local prerequisites](../README.md#local-quickstart), then run the following
checks. These are outstanding reproduction steps.

```powershell
$env:NEAT_RANK_TEST = '1'
$env:NEAT_GRAPH_TEST = '0'
python -B -m py_compile @(git ls-files '*.py')
python -B -m unittest discover -s tests -v
python -B -m tests.invariants
$env:NEAT_GRAPH_TEST = '1'
python -B -m unittest discover -s tests -v
python -B -m neat.demo evaluate dev
python -B -m neat.demo evaluate holdout
python -B -m neat.demo bench-eval
python -B -m neat.demo relay-eval
python -B -m neat.demo valve-eval
python -B -m neat.demo smoke
```

Follow the [package rehearsal](../README.md#local-lambda-rehearsal) and
[kit checks](../README.md#private-kit-and-offline-replay). The earlier
cold ingest prerequisite is still open. Use a separately authored, sealed
[operator pack](asset-contract.md#handoff-pack) after the freeze. Keep
questions, keys and receipts private. Run once per mode only when the
real graph and readback checks are available.

```powershell
python -B tools/verify_handoff.py --pack out/operator
python -B tools/verify_handoff.py --pack out/operator --models out/models
```

Do not change the frozen reader after seeing results. Any unmet positive,
unwanted link or failed safety check fails handoff. The review threshold
and handoff decision are separate.

## Card 6b review follow-up

The previous reader and its results above stay frozen. This follow-up
addresses [row wording and worktree replay](spec.md#r42-r45-row-wording-and-worktree-replay).
The new [development tests](../tests/test_context.py) check a named row
with and without table IDs, printed symbols, spatial axes, counts, units
of time, temperature scales and a document qualifier before "mean".
These are reviewed regression cases. No fresh evaluation was scored.

| Selector checks on 51 question and inventory combinations | Lexical | Local E5 |
| --- | ---: | ---: |
| Previous reader at `f3bef397a15a73527b5b194d51a0cfae09ebecf5` | 33/51 | 33/51 |
| Updated reader | 51/51 | 51/51 |

In each mode the older reader missed 16 supported cases and returned
evidence for two unsupported requests for seconds. The update recovered
all 18 supported cases and withheld all 33 negatives. The evidence must
still name the requested row and a compatible measurement. A generic
dimensions heading cannot supply a missing length or width. An unqualified
angle in degrees cannot establish temperature.

The frozen four public matrices retained 108/135 lexical and 135/135 E5
on freshly extracted synthetic PDFs. Both modes preserved all 38 negative
abstentions and 14 clarifications. The 475 generated checks, 54 review
probes and 60 safety cases passed in each mode. The context and navigation
checks also passed 42/42 and 53/53 respectively. These are selector results.

The local session could read Git objects but could not update the checkout.
We compiled and tested the candidate in memory on Windows with CPython
3.12.7, local E5, native extraction and OCR. We verified the shared cache
and used the pinned dependency archive to reproduce the preceding ZIP.
The new in-memory ZIP digest was
`761ab52901135e93e2c3bc4ba927d7011656651b6a6ae776b7ecc7a13a3af429`.
A persisted build and package rehearsal remain pending. The Podman endpoint
was unreachable. Run the public checks above on the updated reader before
opening any separately sealed pack. Neither independent acceptance nor
release readiness has been established.

## Card 6c development results

**Draft, awaiting the Windows public gate.** [R46–R49](spec.md#card-6c-evidence-selection)
start from the reviewed [Card 6b commit](https://github.com/kaiello/NEAT_v2/commit/3fce0f61b45cfa31fa447ad7701623474a0d5d53).
A later Windows receipt for that earlier commit recorded 205/205 tests
without skips. The separate first project evaluation scored 30/36 per
mode, including 15/18 supported, 3/5 clarified and 12/13 withheld.
Both modes recorded 41 source reopens, six extra links and checked revocation.
That evaluation is spent. Its scores and private artifacts remain unchanged.

### Development evidence

[Freeze](https://github.com/kaiello/NEAT_v2/commit/dcf4830c53dd02332954056b0f0e001c4fd30819)
preceded [reader work](https://github.com/kaiello/NEAT_v2/commit/df3c6d4b4bc4cc3573bf8fb08f156a09bf3094c6)
and [review corrections](https://github.com/kaiello/NEAT_v2/commit/96b82036756d913cefd2a533af74b79e55e66e77).
The wind tunnel inventory is a visible development set. The tests measure
exact ordered seeds, clarification choices and complete abstentions.

| Selector | Support | Clarification | Abstention | Total |
| --- | ---: | ---: | ---: | ---: |
| Previous lexical | 9/12 | 1/5 | 10/17 | 20/34 |
| Previous local E5 | 11/12 | 1/5 | 10/17 | 22/34 |
| Candidate lexical | 12/12 | 5/5 | 17/17 | 34/34 |
| Candidate local E5 | 12/12 | 5/5 | 17/17 | 34/34 |

The baseline returned multiple candidates for four ambiguous requests.
These misses were visible before traversal. The new selector checks
compound names and printed qualifiers, then clarifies fully anchored ties
or withholds the result. Follow-up probes reproduced incomplete material
matches and missed guards on contrast and polite commands. Added separate
tests for those cases. No change to the encoder or OCR.

Tested on Windows, Python 3.12.7, Docling Parse 4.7.1, pypdfium2 4.30.0,
ONNX Runtime 1.23.2 and tokenizers 0.21.4. This session had read-only
desktop access. We loaded candidate source in memory over the clean
Card 6b checkout and checked the published files against the candidate.
The following targeted tests passed.

| Test group | Passes |
| --- | ---: |
| Existing context, discovery, facets, fusion, navigation, NLP and three visual suites | 73/73 |
| Existing and new verification controls, with process and reservation doubles | 20/20 |
| New development selection tests | 6/6 |
| Local E5, Windows import ordering and cache choice | 3/3 |

Each selector mode also passed 475/475 generated cases, 54/54 probes
and 60/60 safety cases. We invoked the demo CLI parser and handlers in
memory with synthetic PDF generation, real native extraction and OCR,
a memory store and a graph path double. Smoke passed. The public
evaluation arguments were `evaluate dev`, `evaluate holdout`, `bench-eval`,
`relay-eval` and `valve-eval`. Lexical completed 56/83 supports and
E5 completed 83/83. Both clarified 14/14, withheld 38/38 and returned
zero extra links. This reproduces the historical scores under those
adapters. It does not establish a new Neo4j result.

The Valve CLI example in the [runbook](card6c.md#run-the-public-gate)
returned both requested IDs and three source links. The separate redirect
probe recorded one eligible seed, two verified path nodes and three
evidence records. Viewer pages for the figure moved from 1–2 to 2–3
with the edition. Byte comparisons, range reads, stale links, access
and revocation checks passed with the same doubles.

In-memory ZIP assembly reproduced the prior reader digest before applying
the changes. All 2,833 candidate entries matched their intended bytes
and passed CRC checks. The simulated ZIP SHA-256 was
`06c5fc27d8219a4a8e05d7a2864f9c71bc215e3740b7b7a40adb60f17a8b67be`.
A persisted build, fresh image IDs, package rehearsal, the unskipped
real graph suite and a new separately authored evaluation remain pending.
No deployment, independent operator acceptance or release is claimed.
Use the [Windows commands](card6c.md#run-the-public-gate) before opening
the next evaluation. Preserve the new receipts privately.

## Card 6c review regression

[Reviewed draft](https://github.com/kaiello/NEAT_v2/commit/4a81cd299d61a5ca3c955c65519cc0b750f6aba5)
→ [public fixture and test checkpoint](https://github.com/kaiello/NEAT_v2/commit/e3f48c755196e482416111e4e20c7b1fa6db83e7)
→ [new code freeze](https://github.com/kaiello/NEAT_v2/commit/44074f1a597ebc5495d88499ea46bf5d78399f93).
This is a post-inspection regression. The submitted review consulted a
spent evaluation pack. We did not open or rerun that pack. Its original
30/36 per mode remains the historical result. No post-inspection
rescore is a generalization estimate.

### Independent reproduction on public inputs

The [61 visible cases](../tests/card6c_review.py) include contrasting
requests as well as reproductions. They are project development tests,
not a reconstruction of the reviewer's private harness. The table
records exact seed or clarification choices and abstentions.

| Revision and selector | Support | Clarification | Abstention | Overall |
| --- | ---: | ---: | ---: | ---: |
| Reviewed lexical | 7/22 | 0/7 | 15/32 | 22/61 |
| Reviewed E5 | 7/22 | 0/7 | 14/32 | 21/61 |
| Revised lexical | 22/22 | 7/7 | 32/32 | 61/61 |
| Revised E5 | 22/22 | 7/7 | 32/32 | 61/61 |

A vector could select a single figure on an equal lexical match. The
reader now checks each caption separately and compares lexical ranks
without IDs. It clarifies two or three tied choices of one kind.
Ordinary fusion still applies to unequal lexical ranks. No new cosine
threshold was fitted. Document and direction checks precede ranking.
Commands, possessives and table verbs no longer suffice to prove a
requested property. A field and its qualifiers must occur together.
The new tests also check reversed documents, omitted fields, repeated
labels, split rows, continuation requests and unsupported materials.

The checksum control reproduced the ordering failure with synthetic
inventory records. Verification now checks the manifest lock on the
same bytes it parses, then compares all digest/path pairs with duplicate
counts preserved. Only known error classes may be named on failure.
A custom class name, message or path cannot become the error label.

### Final in-memory checks

The Windows session remained read-only. Python 3.12.7 loaded reviewed
Git objects and candidate source in memory over the clean Card 6b
checkout. We used real public PDF generation, native extraction, OCR
and pinned local E5. The CLI exercised the normal argument parser and
handlers with SQLite in memory and a graph test double using the
projection validator. No real Neo4j server was used for these results.

* All 66 Python sources compiled in memory. 116 targeted tests passed
  (94 selector, safety and model tests plus 22 runner controls). The
  latter include simulated processes, inventory I/O and reservation
  failures. The original 34 wind tunnel cases passed in both modes.
* Both modes passed 475/475 generated cases, 54/54 reviewer probes and
  60/60 safety checks. A development build wrongly treated a separate
  introductory sentence as a modifier. A new public control reproduced
  this on a different fixture. We corrected the sentence boundary and
  reran all four matrices after the last code change.
* The CLI smoke check passed. The query for both V32 variants yielded
  two IDs and three links. Asking for an unlisted lubricant in P8
  yielded no evidence. The two-edition redirect, exact byte, range,
  access, stale-link and revocation assertions passed with the adapters.
* In-memory reader assembly first reproduced the earlier reader checksum,
  then checked 2,833 entries and CRCs. The simulated revised SHA-256 was
  `52ca60afa79e5a3cedf19c3ea1e371217fb428bf4a4cf83a707a15258c4ab421`. No persisted ZIP or image is certified here.

The CLI arguments were `evaluate dev`, `evaluate holdout`, `bench-eval`,
`relay-eval` and `valve-eval`. Strict completion required the expected
evidence set. Counts below include both splits of each public matrix.

| Public regression | Strict support | Clarified | Withheld | Overall | Links checked | Extra links |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Lexical | 56/83 | 14/14 | 38/38 | 108/135 | 115 | 0 |
| Local E5 | 83/83 | 14/14 | 38/38 | 135/135 | 162 | 0 |

### Still required

Use the first [PowerShell block](card6c.md#run-the-public-gate) after
review. Require new image IDs, persisted package checks and at least
231 tests with no skips, including Neo4j and local E5. Preserve earlier
worktrees and all prior reports. Only after that public gate passes
may a separate evaluator author a genuinely new synthetic pack for one
guarded evaluation per mode. Stop for review. No release or deployment
is approved by these checks.

## Card 6c Windows discovery

The public attempt at `2fd4d34715c353f89173023eac6945bdf6c3bec5`
reached `graph_suite` after reader packaging, both image builds and the
packaged handler checks. Its process returned `CalledProcessError`.
The runner at that revision kept child stderr in memory and wrote a
public receipt only on success. The retained output contained just
`reader.zip`. Its SHA-256 was
`52ca60afa79e5a3cedf19c3ea1e371217fb428bf4a4cf83a707a15258c4ab421`.
All 2,833 ZIP entries passed the CRC check and all 11 reader modules
matched the checkout bytes. The original failure list is unavailable.

### Reproduction and fix

On Windows with Python 3.12.7, docling-parse 4.7.1 and ONNX Runtime
1.23.2, discovery put PDF ingestion before the two Card 6c E5 tests.
The original tests passed in a fresh process. After extracting a
three-page synthetic guide, the reusable scorer refused to initialize
after Docling. This reproduced nine subtest errors in `test_review_e5`
and four in `test_wind_e5`. These errors suffice to fail the suite.
Other failures in that attempt remain possible.

[07866c9](https://github.com/kaiello/NEAT_v2/commit/07866c976a3d66a8108e88b6ae4e94fe9ed19b70)
runs each Windows matrix in a fresh interpreter with the same pinned
scorer and original assertions. No application modules, models, graph
checks or retrieval rules changed. A nonzero suite exit now triggers a
private, exclusive diagnostic write. A test with the reproduced stderr
identified both public methods and retained no subtest arguments.

The following public regression can run in the new checkout with the
approved cache. The full gate below remains mandatory.

```powershell
$env:NEAT_RANK_TEST = '1'
$env:NEAT_MODEL_DIR = (Resolve-Path '../models').Path
@'
import unittest
from neat import bench, extract
extract.extract(bench.sample("r1")["guide"][0])
suite = unittest.defaultTestLoader.loadTestsFromNames([
    "tests.test_card6c.Review.test_review_e5",
    "tests.test_card6c.Selection.test_wind_e5",
])
result = unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(0 if result.wasSuccessful() and result.testsRun == 2 and not result.skipped else 1)
'@ | python -B -
if ($LASTEXITCODE) { throw 'Docling-first E5 regression failed' }
```

### Evidence and open gate

The read-only session compiled all 67 tracked Python files and loaded
the revised test and runner sources in memory over the exact failed
checkout. We confirmed Docling was loaded and ONNX absent in the parent.
Both real E5 matrices then passed. Pointing to a nonexistent model
directory made both workers fail. We ran the following 119 targeted
tests with zero errors, failures or skips after extraction.

* Card 6c MatrixIsolation, Review and Selection, both runner control
  suites, context, discovery, facets, fusion, navigation and NLP.
* Visual completeness, language and scope, invariant freeze and safety
  extension, and the local E5 and model directory tests.

Discovery counted 234 methods. The full unskipped suite with real Neo4j,
the new checkout's local builds and public CLI checks are still pending.
Use the [first public block](card6c.md#run-the-public-gate) once in a
fresh worktree. Preserve the earlier attempt. Keep the separate
evaluation closed pending public success. No historical scores changed.

## Card 6d public acceptance

R50–R54 retain every earlier test and measured floor. Use the
[Card 6d procedure](card6d.md). Report candidates recalled, exact paths and
part sets, wrong evidence, clarification and abstention counts, extra links,
verified source reads, denied access, revocation, cold and warm latency,
and provider usage separately. A model suggestion must never count as
a verified hit. Preserve incomplete and failed measurements. Stop at
the public checkpoint before authoring independent questions.

## Card 8A · R61–R67

See the [isolated inventory contract and diagram](card8a.md),
[public-safe development measurements and replay](card8a-acceptance.md),
[mixed OCR comparison](card8a-ocr.md), [catalog mapping](card8a-catalog.md)
and [portable registry](card8a-portable.md). The reader's original-only
source gate, earlier receipts and release status are unchanged.

## Card 16A · R70 and R71 synthetic capacity

See the [bounded experiment and synthetic evidence log](card16-capacity.md#synthetic-evidence-log).
The [migration and evaluation prerequisites](build-plan.md#card-16a--legacy-pilot-and-staged-integration)
remain open.

The [local edition and original delivery results](card16-editions.md#synthetic-linux-results)
cover synthetic versions, grants, authenticated streaming and prior
failure controls. [Adoption](card16-editions.md#remaining-gates) stays open.

The [collection search checks](card16-search.md#synthetic-linux-results)
cover authorized hybrid retrieval, exact readback, state limits, reader
reattachment and grant-preserving rollback. The [earlier failures](card16-search.md#earlier-failures)
and [pilot gates](card16-search.md#pilot-gates) remain separate.

The [local PDF compatibility experiment](card16-local-pages.md#synthetic-measurements)
covers separately approved native page passages, reader agreement,
ordinary extraction permission and unchanged original delivery.

See the [local native span profile and evidence](card16-spans.md#synthetic-checks)
for explicit edition approval, dense manifest bounds, held pages, legacy
witnesses and one-hop discovery. Independent and native review remain open.

The separate [linearized original controls](card16-linear.md#synthetic-checks)
cover bounded forward references, permissions, hidden text and readback.

The [first-page and split-run corrections](card16-linear.md#focused-verification)
record both review failures, live navigation and evidence checks, and the
requirement to regenerate and review earlier opt-in span projections.

## Card 16 · R07, R13, R15, R17 and R71 synthetic integration

The [opt-in collection rehearsal](card16-grounded-collection.md#synthetic-linux-results)
checks competing printed witnesses, explicitly authorized references and
original readback. See the [development findings](card16-grounded-collection.md#development-findings)
and [reproduction commands](card16-grounded-collection.md#reproduction).
Default readers and release gates remain unchanged.

The [pointer and projection follow-up](card16-grounded-collection.md#pointer-and-projection-results)
records both review failures, the projection role check and the shared
endpoint guard in the two local collection routes. Separate approval
remains necessary for any actual release.

The [wrapped reference regression](card16-grounded-collection.md#wrapped-reference-results)
covers the later discovery of parenthesized See instructions, whole-word
checks and exact authorized readback in both local collection bindings.

## Card 16 · R07, R08, R17, R42, R52 and R71 reviewed table lookup

The [collection results](table-collection.md#synthetic-linux-results) cover
cell identity, original readback and withdrawal in both Python modes.
See [earlier failures](table-collection.md#development-findings) and
[reproduction](table-collection.md#reproduction). MatrixAcceptance is pending.

The [combined regression](table-collection.md#combined-regression)
records two pointer instructions that crossed the typed cell boundary.
The [combined results](table-collection.md#combined-results) cover
the correction, mixed original readbacks, authorization and rollback.

At `d628a2e` offline verification passed 53 of 54 controls in each mode
and 22 reader checks. The roadmap test still expected no C17 gates.
R70 requires both existing matrix gates to remain in the board and
in the simulated adoption check. Removing either must fail validation.

## Card 16 · R07, R08, R13, R17 and R71 exact navigation

The [navigation results](card16-grounded-collection.md#exact-navigation-results)
record the initial misses, follow-up findings, exact runtime, synthetic
Search and Source outcomes, targeted regression revisions and remaining
review gates. Catalog and pinned page navigation do not certify an answer.

The [typed text prefix comparison](card16-grounded-collection.md#typed-text-prefix-results)
records seven prior misses, an alias collision, exact navigation and
clarification parity, and the unchanged arithmetic hold.

The [literal ownership check](card16-grounded-collection.md#literal-ownership-results)
records the cross-member failure, authorized pre-ranking veto and
original readbacks through grant and membership changes.

The [polite command comparison](card16-grounded-collection.md#polite-text-navigation-results)
records missed navigation, competing literal failures and exact
readbacks after the correction. Independent successor review is pending.

The [printed ownership comparison](card16-grounded-collection.md#printed-literal-ownership-results)
records the later failure on unrelated routing keys, the shared veto,
authorized exact readbacks and remaining review gates.

The [address punctuation comparison](card16-grounded-collection.md#address-punctuation-results)
records the later plain typed command failure, verified ownership across
both routes, exact readback and outstanding gates.

## Card 16A · Format review disposition

R01–R04, R07–R08, R10, R17 and R70. The [synthetic receipt](card16-format-review.md#synthetic-evidence)
records the missing initial implementation, expanded controls, measured
revision and both Python modes. [Independent review](card16-format-review.md#independent-review)
is pending. No format or source has been admitted by these checks.
