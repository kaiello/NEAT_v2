# Human handoff · PR #11

Copy this template into a review request and replace its values for a
new task. Confirm the base and scope with the owner first. The
[board](docs/board.md) and `python -B -S tools/engineering.py --ready`
describe work for a human. Neither grants permission nor starts a job.

| Field | This handoff |
| --- | --- |
| Objective | [R68](docs/engineering.md) makes the feature branch navigable and its local checks reproducible. |
| Exact base | `research/card8-governed-aliases` at `b5054bd1aa4180a45b952754b887fcd7cbc74909`, tree `74239793538760dd8dfa2d2c44b1a3a0e80e5164`. Target this feature parent only. |
| Dependencies | Merged PR #10 and [v7 engineering review](docs/card8a-paper.md#independent-engineering-review-and-final-native-replay). Read [AGENTS](AGENTS.md). Use a clean worktree with full history, Git and Python 3.12. |
| Allowed root and CI files | `README.md`, `WORKFLOW.md`, `.gitignore`, `.github/workflows/engineering.yml` |
| Allowed files in docs | `architecture.md`, `build-plan.md`, `engineering.md`, `engineering.toml`, `board.md`, `research-index.md`, `test-index.md` |
| Allowed code | `tools/engineering.py`, `tests/engineering_checks.py` |
| Acceptance | Run the [local CI commands](docs/engineering.md#local-checks). Review the whole diff, scope, provenance and blocked states. Regenerating the board must leave a clean tree. |
| Return | Provide base, tested head, tree, file list, exact commands, exit codes, counts, omitted checks and remaining blockers. Keep source-only patches separate from outputs. |
| Review | Owner coordinates publication, hosted CI and fresh independent review of the exact head. Only the authorized maintainer may merge after the checks pass. |

**Stop** on base drift, overlapping work, an out-of-scope edit, changed
historical evidence, failed checks or missing authorization. Report the
blocker to the reviewer. Keep spent evaluations closed. No credentials,
client inputs, generated runtime artifacts, automatic assignment, branch
updates, merging, deployment or paid calls. A later card needs its own scope.
