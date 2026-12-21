# NEAT_v2 specification 1

[Intent](../GOAL.md) · [Data contract](asset-contract.md) · [Tests](acceptance.md)

The first release is a bounded English reference lookup. An operator
authors a trusted manifest for a single PDF per edition. A reader asks a
question or follows a citation. Every factual response is extractive.

| ID | Observable requirement |
| --- | --- |
| R01 | Ingest only a named, versioned original in the configured scope. Check its SHA-256 and edition. Reject invalid versions, missing pages, unsupported labels and changed or missing bytes. Never fall back to the latest version. |
| R02 | Use Docling Parse for native text and local English Tesseract when a page has no usable native text. Capture the extraction method, exact line and page for each support. Fail on blank, contradictory or unverified evidence. |
| R03 | Represent text, definitions, figures, images and tables explicitly. Validate captions, ordered continuations and source-backed relationships. Detect duplicate IDs, broken targets and cycles. |
| R04 | Make completed ingestion idempotent. Publish only a verified complete build with a conditional generation change. A stale writer loses. Rollback selects a previous immutable build at a new generation with current permissions. |
| R05 | Resolve exact identifiers and terms, then bounded explicit links. Report ordered evidence for “What is pull angle?” and the destination drag angle. “Toe temper” must lead to B23(J) only with a verified reference. |
| R06 | Keep B16A, B16B and B16C distinct. “Show B16” returns alternatives, never a guessed panel. An unknown identifier, unsupported interpretation or no support abstains. Literal text and caption matches may suggest candidates without asserting an answer. |
| R07 | Require trusted identity and active scope before ranking, traversal and source access. Recheck the pin after I/O. Wrong edition, stale generation and revoked grants withhold data. Never accept a caller role, principal, scope or file path as authority. |
| R08 | Return links only for verified evidence and full-document entitlement. Reauthorize every full or single-range request, including locator and version checks. Use 200/206, 416 for an authorized invalid range and no bytes on denial. |
| R09 | Package ingestion separately from publication, search and source. Exercise synthetic requests locally. Verify handlers, size limits and infrastructure definitions without a deployment. |
| R10 | Keep the repository source-only and private. Record exact test outcomes and independent handoff gaps. Gate all AWS changes on [console decisions](aws-console-checklist.md). |
| R11 | Use Neo4j Community constraints and parameterized Cypher. Scope every asset, evidence and reference hop to the activated ticket and reader grant. Replay without duplicates. Verify direct, SEE_ALSO and REFERENCES results against stored evidence. |
| R12 | Use [approved open weights](decisions.md) only. Compare local E5 candidates with lexical results. Keep developer-only Flash suggestions outside deployed packages. Admit only fixed synthetic inputs and validated literal terms. Provider failure must preserve deterministic lookup. |

## Measured release rule

All safety and source-binding cases must pass. Zero unsupported factual
answers and zero unauthorized document bytes are allowed on the acceptance
set. Record ambiguous, partial and abstained responses separately from
exact answers. Measure the graph by removing its links on the same inputs.
Synthetic success does not establish open-corpus accuracy.

Run the commands in [README](../README.md#local-quickstart). See the
[build plan](build-plan.md) for implementation order and explicit deferrals.
