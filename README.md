# NEAT_v2

Find an exact definition, table or figure and open the authorized original PDF
at the verified physical page. The [goal](GOAL.md) links each delivery gate to
a decision. Start with the synthetic pilot.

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

```sh
git clone https://github.com/kaiello/NEAT_v2.git
cd NEAT_v2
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

## Optional comparison and complete suite

The following PowerShell sequence adds CPU ranking. The first preparation
fetches public weights from Hugging Face when the verified cache is absent.
The suite uses real Neo4j and E5 and **mocks all hosted requests**.

```powershell
python -m pip install -r requirements-rank.txt
python -B -m neat.rank prepare
python -B -m neat.demo compare
$env:NEAT_GRAPH_TEST = '1'
$env:NEAT_RANK_TEST = '1'
python -B -m unittest discover -s tests -v
```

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
and the [test receipt](docs/acceptance.md). Keep this repository private.
Project licensing and redistribution are pending rights review.
