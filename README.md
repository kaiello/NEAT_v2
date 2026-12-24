# NEAT_v2

Ask about the manual in everyday language, look up a specific asset, or
compare the cited passages for several terms. Read the source wording and
open the authorized original PDF at the verified physical page.
The [goal](GOAL.md) links each delivery gate to a decision. Start with the synthetic pilot.

**[Card 8A research and diagram](docs/card8a.md)** · Inventory a bounded
window of an original PDF. Review page and region provenance separately
from search. [Run the checks and inspect the results](docs/card8a-acceptance.md)
or [read the portable registry contract](docs/card8a-portable.md).
These tools run locally and leave the reader's page-only contract intact.

**[Card 6b draft](docs/acceptance.md#card-6b-review-results)**. The reader
checks a measurement against one table row and distinguishes the entry's
document from a linked figure's document. Both search modes correctly
withheld all 60 new unsupported requests. These checks used visible
synthetic examples. A fresh evaluation, native graph replay and offline
image checks remain open.
[Rebuild and verify Card 6b](docs/card6b-replay.md) before scoring a sealed pack.

**[Card 6 baseline](docs/acceptance.md#card-6-results)**. Ask for an original
figure, its printed caption or its continuation. The reader checks the
requested details against the authorized edition. For contextual matches
it can combine a local text search with E5. That revision's unseen project
exercise recovered 9 of 13 supported requests, clarified all 3 ambiguous
ones and withheld all 11 unsupported ones in each mode. **Handoff remains open.**

**[Card 5e results](docs/acceptance.md#card-5e-results)** · The lexical
and local E5 selectors each passed all 475 generated checks and 54 visible
regression probes. They describe tested English patterns on synthetic
sources. Independent evaluation remains open. The [offline kit](#private-kit-and-offline-replay)
passed reader and search replay. Ingest still needs the original package archives.

**[Card 5d results](docs/acceptance.md#card-5d)** · Local E5 with redirects
retrieved all required paths on 83/83 supported requests, withheld all 38
unsupported requests and clarified 14/14 ambiguities. All 162 evidence
links reopened. The first project-authored Valve holdout recovered 9/9
supported requests. The other three corpora are regressions. Independent
operator sign-off is still open.

| Need | Entry point |
| --- | --- |
| Requirements and example questions | [Specification](docs/spec.md) |
| Source identity, OCR, pagination and typed links | [Asset contract](docs/asset-contract.md) |
| Lambda functions and trust boundaries | [Architecture](docs/architecture.md) |
| Graph choice, model policy and licenses | [Decisions](docs/decisions.md) |
| Work order and stop conditions | [Build plan](docs/build-plan.md) |
| Tests, receipts and limitations | [Acceptance](docs/acceptance.md) |
| Before any cloud changes | [Console checklist](docs/aws-console-checklist.md) |
| Contribution rules | [AGENTS.md](AGENTS.md) |

## Local quickstart

Use CPython 3.12, running Podman for Linux amd64 and Tesseract 5 on
PATH. Use the [pinned English weights](docs/decisions.md#component-inventory)
in the Windows Tesseract installation's tessdata directory or Debian's
`/usr/share/tesseract-ocr/5/tessdata`. For another location set
`TESSDATA_PREFIX` to the directory containing `eng.traineddata`.
Use a prepared Python environment and the pinned [Neo4j image](neat/local.py)
already present in the local Podman store. The CLI never pulls a missing image.
For offline setup, use approved local wheels and the exact existing E5 files.
Skip both install lines in a prepared environment. Otherwise set
`NEAT_WHEELS` to the absolute path of an approved host wheel directory
in PowerShell before either install.
The CLI starts one loopback-only Neo4j Community instance per command.
Podman removes that instance on exit. Startup and shutdown can each take a minute or more.
No cloud credentials or model service are required.

Run from the root of the Card 6 checkout. Use a local synthetic workspace.

```powershell
python -m pip install --no-index --find-links "$env:NEAT_WHEELS" -r requirements.txt
python -B -m neat.demo smoke
python -B -m neat.demo query "What is pull angle?"
python -B -m neat.demo query "Show B23(J)"
python -B -m unittest discover -s tests -v
```

The smoke check generates fictional editions, promotes each, then rolls back.
Expect B23(J) on viewer pages 3–4, then 4–5, then 3–4. Pull angle resolves
through `SEE_ALSO` to drag angle. Toe temper follows `REFERENCES` to the two
B23(J) captions. `B16` gives three alternatives. `Explain B23(J)` abstains.
Check the evidence array for the printed labels and exact wording.

With the [local E5 files](#natural-language-lookup) prepared, try a request
for both pages of one asset.

```powershell
python -B -m neat.demo query "Please retrieve both original pages of Figure B23(J)." --semantic --edition r1 --generation 1
```

Expect two verbatim captions in order, on physical pages 3 and 4 with
printed labels B-1 and B-2. A correct locator lets a reader inspect the
original. It does not establish what a graphic means.

**Source links are authenticated route examples.** The CLI invokes Search and
reopens every verified link through Source before printing the result.
It supplies a local synthetic identity. It does not run a web server.
The temporary state disappears on exit. A deployed client would need a
fresh authorized request for each link and byte range.

## Natural-language lookup

Exact references take priority. For example, try the following against the
same synthetic first edition. Each command creates its own temporary store.

```sh
python -B -m neat.demo query "Which figure does toe temper point to?"
python -B -m neat.demo query "Compare B16A and B23(J)"
python -B -m neat.demo query "Compare pull angle and drag angle"
```

- `verified` retains the original exact lookup and its ordered path.
- `sources` presents separately backed literal references. Follow
  `hits[].path[].evidence` into the shared `evidence` array. A destination
  reached by two paths appears there once.
- `candidates` indicates possible relevance. Each hit identifies its basis
  and whether it was a lookup or a related passage. The quote and link are
  checked even when relevance is uncertain. No conclusion is generated.
- `ambiguous` offers specific choices, for example B16A, B16B and B16C.
  Repeat the lookup with the intended identifier. `abstained` means the
  system lacks sufficient support. A stale or unauthorized request is
  `withheld`.

## Two-document example

Use `--corpus bench` for the fictional Lumen optical bench guide and
service atlas. Each request uses both r1 originals in one local release.

```sh
python -B -m neat.demo query "latch service" --corpus bench
python -B -m neat.demo query "Compare the inlet and outlet filters." --corpus bench
python -B -m neat.demo query "Find F21B, T7 and I8." --corpus bench
python -B -m neat.demo query "Show the filter." --corpus bench
```

The first request should show a guide entry on page 1 (G-1), then a
`REFERENCES` hop to F21A on atlas pages 1 and 2 (S-1 and S-2).
Read `evidence[].document` alongside the page. Each link opens only its
own pinned original. The comparison presents both definitions, the list
keeps all three table lines and the last request offers two choices
without evidence. Resolve the ambiguity by specifying the inlet or outlet.

## Relay and local routing

Use the same setup with `--corpus relay`. Each run creates three synthetic
r1 documents and a reader with access to all three. The reader checks the
original PDF of each evidence row before printing a returned link.

```sh
python -B -m neat.demo query "Where does the manual's contact wipe entry point in the diagrams?" --corpus relay
python -B -m neat.demo query "lint brush" --corpus relay
python -B -m neat.demo query "How many seconds for cooldown delay?" --corpus relay
python -B -m neat.demo query "How many seconds for hold coil?" --corpus relay
python -B -m neat.demo query "fault lamp" --corpus relay
```

Look for D14A on diagram pages 1–2, the prose reference to D14B on
page 3, “15 seconds” on schedule page 2 and abstention for the unsupported
coil duration. The scanned instruction on diagram page 4 has a native
page marker (printed 9). Its evidence must carry `method: ocr`.

For an operator draft, start with a **new** empty output path. These
PowerShell commands generate only the fictional Relay originals.

```powershell
python -B -c "from neat.relay import sample; from pathlib import Path; p=Path('out/relay-draft'); p.mkdir(parents=True); [(p/(k+'.pdf')).write_bytes(v[0]) for k,v in sample().items()]"
python -B tools/draft_manifest.py --scope relay --edition r1 --doc manual=out/relay-draft/manual.pdf --doc diagrams=out/relay-draft/diagrams.pdf --doc schedule=out/relay-draft/schedule.pdf --out out/relay-draft/draft.json
```

Use `--pdf <path>` instead of the repeated `--doc` arguments for a
single original. Inspect headings, generated text keys, table bounds,
OCR and links. The tool validates a projection using temporary versions.
A draft needs review and replacement source pins before it can be loaded.

## Valve and operator verification

The four-document bundle contains a guide, schematics, parts list and
bulletin. The source document and target can differ. The prose below the
table has its own evidence and explicit reference to V32B.

```powershell
python -B -m neat.demo query "From the guide, where does seat check point in the schematics?" --corpus valve --semantic --edition r1 --generation 1
python -B -m neat.demo query "What is the quantity of gaskets in P8?" --corpus valve
python -B -m neat.demo query "What current for solenoid rating?" --corpus valve
```

Look for both pages of V32A, an abstention for gaskets, and a verbatim
bulletin entry containing 250 mA. The phrase “check 2 a day” supplies no
electrical rating. Compare the issued links to the original pages.

To rehearse Gate 3, start from a **new** ignored folder. This PowerShell
block exports the frozen Valve development cases and synthetic PDFs. It
does not run the held set. Omit the export for an independently authored
[operator pack](docs/asset-contract.md#handoff-pack).

```powershell
python -B -c 'from pathlib import Path
from hashlib import sha256
from neat import core, valve
from tests.valve_cases import DEV
root = Path("out/valve-pack")
root.mkdir()
(root / "pdfs").mkdir()
docs = {}
for slug, (raw, labels, assets) in valve.sample("r1").items():
    (root / "pdfs" / (slug + ".pdf")).write_bytes(raw)
    docs[slug] = dict(source=sha256(raw).hexdigest(), labels=labels, assets=assets)
manifest = dict(schema=2, scope="valve", edition="r1", documents=docs)
cases = [dict(question=q, mode=m, expected=k) for q, m, k in DEV]
(root / "manifest.json").write_bytes(core.canonical(manifest))
(root / "cases.json").write_bytes(core.canonical(cases))'
if ($LASTEXITCODE) { throw 'Export failed' }
python -B tools/verify_handoff.py --pack out/valve-pack --semantic
```

For your own synthetic corpus, draft a manifest into a separate working
directory as shown above. Check its labels, quotes, types, links and table
rows manually. Put the reviewed manifest and a separately authored
`cases.json` alongside `pdfs/` in the pack. The CLI checks every digest
before replacing the draft's source versions. It writes no outputs into
the pack. Omit `--semantic` for a lexical-only check.

Expect a JSON summary and exit 0 only if **every required positive** and
all supplied ambiguity, abstention, source, range and revocation checks
pass. A false result with `complete < support` needs retrieval review even
when `extra_links` is zero. `verification_failed` means a hard validation
or operational failure. Check layout, pins, quoted parts, tools and local
services privately. The command suppresses document text and diagnostics.
Record the reviewed revision, input hashes, command and result. The
project's own pack cannot certify independent operator acceptance.

### Read the handoff report

```powershell
python -B tools/verify_handoff.py --pack out/valve-pack --models out/models
python -B -m tests.invariants
```

The first command uses the exported example above. Replace `out/valve-pack`
with a reviewed synthetic pack. Use either `--models DIR` or its default-path
alias `--semantic`. Omit both for lexical verification. Clarification
choices are **unordered** under R30. Keep distinct, exact spellings.
For a failure, use `stage` and `failed_cases` to find the one-based case
number in the private input. A completed run can have `stage=done` and
`passed=false`. Check both exit code and verdict. Compare `lane`,
`revision.commit`, `revision.dirty`, `inputs` and `model` across runs.
An empty `model` means the verified encoder pair was never initialized.
The second command measures the five generated families using fresh
local projections. The opt-in suite below also checks every tenth case
through real graph-backed search and PDF readback.

## Optional comparison and complete suite

The following PowerShell sequence uses the pinned CPU model.
It requires both local files in the dedicated `out/models` directory.
Check [the encoder pins](neat/rank.py) before running the suite.
The suite uses real Neo4j and E5 and **mocks all hosted requests**.

```powershell
python -m pip install --no-index --find-links "$env:NEAT_WHEELS" -r requirements-rank.txt
python -B -m neat.demo query "Where is the blue pen kept?" --semantic --edition r1 --generation 1
python -B -m neat.demo query "Find latch service and where is the red maintenance warning?" --corpus bench --semantic --edition r1 --generation 1
python -B -m neat.demo bench-eval
python -B -m neat.demo relay-eval
python -B -m neat.demo valve-eval
python -B -m neat.demo evaluate dev
python -B -m neat.demo evaluate holdout
python -B -m neat.demo compare
$env:NEAT_GRAPH_TEST = '1'
$env:NEAT_RANK_TEST = '1'
python -B -m unittest discover -s tests -v
```

The `--semantic` flag opts into local E5. Verify the files are present first. There is
no remote fallback. Edition and generation are expected values only.
The original four-probe `compare` command is retained for regression.
All paired runs compare the earlier selectors with patched v3 lexical, local E5
and E5 with redirects disabled. They verify every returned link. Use
[the receipt](docs/acceptance.md) to interpret negative controls, misses
and clarifications. A zero exit means the measurement finished with its
integrity checks intact. Inspect the counts before judging answerability.

## Local Lambda rehearsal

Use disposable local image tags and the [recorded inputs](docs/acceptance.md#local-artifact-checks).
The commands assign both `pilot1` tags and replace `out/reader.zip`. The search build reads
an approved Linux amd64 CPython 3.12 wheel directory mounted at build time.
The offline ingest build requires cached dependency layers. A cold rebuild
would also need the base image, Debian packages and Python wheels.
The optional offline reader path verifies a specific prior ZIP and lockfile,
discards v2 application files and packages the current reader with the
verified dependency files. Without that input, the original ZIP builder
requires access to PyPI. No cache, weight or executable is distributed
through this repository. The named model context must contain only
`tokenizer.json` and `model.onnx` matching the [E5 pins](neat/rank.py).
Keep the resulting image private because it contains the weights.

```powershell
$env:NEAT_READER_BASE = (Resolve-Path out/review-6801984/out/reader.zip).Path
$wheels = (Resolve-Path out/wheels5c).Path
$models = (Resolve-Path out/models).Path
podman build --pull=never --network=none --platform linux/amd64 --target ingest -t localhost/neat-ingest:pilot1 -f Containerfile .
podman build --pull=never --network=none --platform linux/amd64 --volume "${wheels}:/opt/wheels:ro" --build-context "models=${models}" --target search -t localhost/neat-search:pilot1 -f Containerfile .
python -B tools/package.py
python -B tools/check_packages.py
```

Expect a ZIP import and denial check, four ingestion retry checks and an
authorized E5 lookup inside the search container. Each image check uses
a read-only root and no network. Search verifies the two mode-0444 files
and uses **no runtime model mount**. A missing image fails the check.

The [original template](template.yaml) keeps lexical search in the reader
ZIP. The [optional template](template-semantic.yaml) selects the semantic
image. Neither has been deployed. See the [console gates](docs/aws-console-checklist.md)
before any cloud work. Licensing and distribution remain subject to review.

## Private kit and offline replay

Use a clean checkout at the revision in the [receipt](docs/acceptance.md#card-5e-results).
Complete the [local packaging checks](#local-lambda-rehearsal) first.
Keep both images, generated PDFs, wheels, ZIPs, model files and kits in
private local storage. Never push or upload this kit. The exact-revision
export refuses to overwrite an existing kit.

```powershell
$rev = git rev-parse HEAD
python -B tools/export_kit.py
if ($LASTEXITCODE) { throw 'export failed' }
Get-FileHash "out/handoff-kit/$rev/SHA256SUMS" -Algorithm SHA256
python -B tools/cold_replay.py --kit "out/handoff-kit/$rev"
```

Keep the reported inventory digest separately. Check it before replay.
The kit includes two OCI archives, reader ZIP and pinned dependency ZIP,
the local search wheel set, the E5 pair, examples and operator instructions.
The operator needs the matching local Git checkout, approved host tools,
Podman and the pinned Linux amd64 Python base. Neo4j must also be local
for handoff verification. Replay verifies checksums and OCI configuration
IDs, clones locally without hardlinks, rebuilds the ZIP and uses new
temporary image tags. Search uses the named models context during build.
No runtime mount supplies the model.

**Missing ingest inputs cause exit 1.** With the current caches, only the
reader and search portions can be checked from scratch. Do not substitute
an image built from a cached dependency layer. For complete offline replay
a trusted maintainer must first provide a separate verified bundle under
`out/ingest-cache/`. It needs original matching Bookworm packages under
`debs/`, Linux amd64 CPython 3.12 wheels under `wheels/` and a
`SHA256SUMS` listing every package with lowercase SHA-256, two spaces and
the relative path using forward slashes. Include all transitive dependencies.
Before exporting in a fresh workspace, verify distribution signatures,
licenses and wheel pins independently. Pass the separately approved
inventory digest as `--ingest-lock SHA256` to **both** commands. This
optional path remains unverified. An incomplete kit stays incomplete.
A full pass requires both rebuilt images and the package tests. Matching
image IDs alone cannot satisfy the gate.
