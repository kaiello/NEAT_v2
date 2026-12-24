# Engineering traceability

[Board](board.md) · [Roadmap](build-plan.md) · [Research](research-index.md) · [Tests](test-index.md) · [Handoff](../WORKFLOW.md)

## R68 · PR #11 contract

From the Card 8 feature parent after PR #10, let a new engineer trace a
requirement to its code, checks, recorded outcome and remaining gates.
Keep this index independent of the reader's document and evidence graph.
Do not change the reader, test discovery, runtime packages or historical
measurements. Preserve the failed independent retrieval gate even when a
later engineering check passes.

* Use one versioned [TOML manifest](engineering.toml) and a Python 3.12
  standard-library [validator](../tools/engineering.py) with local Git.
  Reject duplicate IDs, wrong types, unknown fields, missing links,
  unreachable records, dependency cycles, invalid file and revision
  references, inconsistent gates and stale generated output.
* A goal owns requirement ranges. Cards reference requirements,
  components reference cards, tests reference components and results
  reference tests and releases. Experiments and decisions cite results.
  Require a full chain for built work. Proposals and deferrals describe
  intent only. List representative checks by requirement group and use
  the linked contracts and test index for individual cases.
* Generate the Markdown board and a deterministic dry-run view from the
  same records. Describe the next human review and list dependencies and
  blockers. Never launch work, infer authorization or mark a release ready.
* Before review, run the [positive and negative controls](../tests/engineering_checks.py)
  in normal and optimized Python, check local documentation links and
  prove byte-stable regeneration. Run a cheap offline subset of unchanged
  tests on every pull request and push. Leave broader acceptance separate.
