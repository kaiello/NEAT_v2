# NEAT_v2

Find an exact definition, table or figure and open the authorized original PDF
at the verified physical page. The [goal](GOAL.md) links each delivery gate to
a decision. Start with the synthetic pilot.

| Need | Entry point |
| --- | --- |
| Requirements and example questions | [Specification](docs/spec.md) |
| Source identity, OCR, pagination and typed links | [Asset contract](docs/asset-contract.md) |
| Lambda functions and trust boundaries | [Architecture](docs/architecture.md) |
| Work order and stop conditions | [Build plan](docs/build-plan.md) |
| Tests, receipts and limitations | [Acceptance](docs/acceptance.md) |
| Before any cloud changes | [Console checklist](docs/aws-console-checklist.md) |
| Contribution rules | [AGENTS.md](AGENTS.md) |

## Local quickstart

This first checkpoint specifies the target commands. Implementation and
measured outcomes follow in separate commits. Use Python 3.12 and a local
Tesseract 5 installation with English language data. No cloud account is
needed. Run from the repository root in an isolated Python environment.

```sh
python -m pip install -r requirements.txt
python -B -m neat.demo smoke
python -B -m neat.demo query "What is pull angle?"
python -B -m neat.demo query "Show B23(J)"
python -B -m unittest discover -s tests -v
```

Expect two independently verifiable quotes for the redirect and an original
page link for the figure. Ask for `B16` to check that alternatives remain
separate. Use the [evidence log](docs/acceptance.md) to distinguish planned
checks from executed ones. Do not deploy the template or supply account
identifiers until console review and explicit authorization.
