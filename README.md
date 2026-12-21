# NEAT_v2

Ask about the manual in everyday language, look up a specific asset, or
compare the cited passages for several terms. Read the source wording and
open the authorized original PDF at the verified physical page.
The [goal](GOAL.md) links each delivery gate to a decision. Start with the synthetic pilot.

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
Allow downloads from PyPI and Docker Hub. Use a fresh virtual environment.
The CLI starts one loopback-only Neo4j Community instance per command.
Podman removes that instance on exit. Startup and shutdown can each take a minute or more.
No cloud credentials or model service are required.

Run from the root of the local `review/semantic-evidence-v2` checkout.
The expansion is under local review and is absent from public main.

```sh
python -m pip install -r requirements.txt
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

## Optional comparison and complete suite

The following PowerShell sequence adds CPU ranking. The first preparation
fetches public weights from Hugging Face when the verified cache is absent.
The suite uses real Neo4j and E5 and **mocks all hosted requests**.

```powershell
python -m pip install -r requirements-rank.txt
python -B -m neat.rank prepare
python -B -m neat.demo query "Where is the blue pen kept?" --semantic --edition r1 --generation 1
python -B -m neat.demo query "Find latch service and where is the red maintenance warning?" --corpus bench --semantic --edition r1 --generation 1
python -B -m neat.demo bench-eval
python -B -m neat.demo evaluate dev
python -B -m neat.demo evaluate holdout
python -B -m neat.demo compare
$env:NEAT_GRAPH_TEST = '1'
$env:NEAT_RANK_TEST = '1'
python -B -m unittest discover -s tests -v
```

The `--semantic` flag opts into local E5. Run preparation first. There is
no remote fallback. Edition and generation are expected values only.
The original four-probe `compare` command is retained for regression.
The two `evaluate` commands compare the previous retrieval rules, expanded
lexical lookup and lexical plus E5 on a frozen [matrix](tests/semantic_cases.py).
The `bench-eval` command runs both [Lumen groups](tests/bench_cases.py)
through the previous and current selectors, with and without E5. It also
removes redirect traversal and independently checks the PDF links.
Read [the gate and limitations](docs/acceptance.md) before interpreting the scores.
The Lumen holdout recovered complete evidence for 4/10 supported queries.
A duration question returned a related passage that gives no duration.
Treat related excerpts as suggestions for inspection.

## Local Lambda rehearsal

Build from this directory. The ingest build needs Docker Hub, Debian and
PyPI on an empty store. The ZIP builder verifies pinned pure Python wheels.
Use a disposable checkout and the local test tag below.

```sh
podman build --platform linux/amd64 -t localhost/neat-ingest:pilot1 -f Containerfile .
python -B tools/package.py
python -B tools/check_packages.py
```

The [SAM template](template.yaml) is for review. No upload, deployment or
AWS operation is part of this quickstart. See [console gates](docs/aws-console-checklist.md)
and the [test receipt](docs/acceptance.md). Keep new work local until approved.
Project licensing and redistribution are pending rights review.
