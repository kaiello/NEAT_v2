# Working agreement

Read [GOAL.md](GOAL.md), the [spec](docs/spec.md) and the [acceptance matrix](docs/acceptance.md).
Use the relevant requirement ID in change notes. Update the contract and
independent synthetic fixtures or tests **before** changing behavior. Keep
known failures visible. Never weaken an assertion, remove a negative case or
rewrite a historical score to obtain a pass.

Use Python 3.12, typed JSON boundaries and small single-purpose functions.
Use explicit exceptions for validation that must also hold under optimization.
Keep cloud SDK initialization out of imports. Exercise the actual CLI and
handler paths with local stores. Record exact commands, revision, dependency
versions, counts, failures and unexecuted gates in the acceptance log. Link
a CI run only when one actually ran.

Use synthetic, self-authored fixtures. Keep generated documents, inputs,
outputs, models, access material, account details, private source code and
machine paths out of Git and logs. Stage by explicit path. Review staged
bytes, all outgoing commits, destination and private visibility before push.
Do not import Git history, object alternates or source-tree assets.

Stop at [console verification](docs/aws-console-checklist.md). No cloud
resource changes, uploads, deployment, IAM edits, hosted inference or paid
service calls without separate authorization. Do not change machine-wide
settings or weaken process, authentication or storage protections.
