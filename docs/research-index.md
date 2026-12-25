# Research and acceptance

[Engineering guide](engineering.md) · [Board](board.md) · [Test index](test-index.md) · [Release gates](../GOAL.md#gates)

**Independent retrieval acceptance remains open.** PR #10 merged into the
Card 8 feature branch at `b5054bd`. Its [v7 engineering review](card8a-paper.md#independent-engineering-review-and-final-native-replay)
cleared a bounded, opt-in experiment. The default reader still returns
authorized original pages. Client readiness and deployment remain unproven.

## Independent retrieval

A reopen checks a returned citation against its original. A complete
response also needs every requested part on the correct route.
Keep spent evaluations closed. The table preserves aggregate history
from [Card 6b](card6c.md) and the sibling PR #6 research index at
`3ebd6d02e2c6bd18580a2dc986ae0a02404cea32`. Counts apply to each
listed mode individually. Revocation passed in both modes at each gate.

| Frozen candidate | Public suite | Separate evaluation | Complete | Clarified | Withheld | Extra links | Reopens |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| [6b](card6b-replay.md) `3fce0f6` | 205/205 | Project set, lexical and E5 | 15/18 | 3/5 | 12/13 | 6 | 41 |
| [6c](card6c.md) `168275d` | 234/234 | Independent, lexical | 11/24 | 0/3 | 5/6 | 8 | 34 |
| 6c, same revision | 234/234 | Independent, E5 | 11/24 | 0/3 | 4/6 | 10 | 36 |
| [6d](card6d.md) `c6c59cd` | 294/294 | Independent, lexical and E5 | 12/21 | 3/6 | 8/9 | 1 | 23 |

### Card 6d results

At `c6c59cd9625159cec491b80b9c715cda3aaa6935` both modes passed
36/36 visible loom cases. The first independent transfer failed structural
preflight and its 35 cases were never scored. Only the replacement 36
contribute to the last row. Both modes **failed** the [handoff criteria](card6d.md#independent-checkpoint).
Matching totals cannot identify a common cause.

## Development checkpoints

Follow each receipt for the tested revision, first misses and constraints.
The sets below use different questions. Previously inspected cases count
as regressions.

| Question | Experiment and evidence |
| --- | --- |
| How did the pilot verify source access? | [R01–R12](acceptance.md#commands-and-outcomes) cover extraction, graph traversal, grants, rollback and packaging. |
| Did ranking find complete paths? | The original E5 holdouts recovered [8/9 Stagecraft](acceptance.md#first-result), [4/10 Lumen](acceptance.md#frozen-inputs-and-method) and [7/9 Relay](acceptance.md#complete-support-at-k3). [Valve](acceptance.md#card-5d) added 9/9. |
| Did results transfer to new wording? | [5e](acceptance.md#card-5e-results) passed 475 generated checks in both modes. The [separate 30 questions](acceptance.md#original-page-results) scored 12/30 lexical and 11/30 E5 on first use. [6b](acceptance.md#card-6b-review-results) and [6c](acceptance.md#card-6c-development-results) added visible safety controls. |
| Does printed expansion help? | [7A greenhouse](card7a-acceptance.md) improved recall at three from 6/8 to 8/8 ranked requests. Direct and expanded selectors both completed 6/9 including the exact bypass. |
| Can the opt-in reader prove a route? | [7B museum](card7b-acceptance.md#observations) improved from 7/8 to 8/8 complete after a framing fix, with 1/1 clarification and 7/7 abstentions per mode. |
| What did alias review change? | [8 pottery](card8-acceptance.md) held recall at 6/6. Approved aliases raised completion from 0/6 to 6/6. [Native replay](card8-acceptance.md#native-windows-completion) preserved source and revocation checks. |

## Asset inventory

[Card 8A](card8a.md) separates discovery, reviewed locations and delivery.
The [original rehearsal](card8a-acceptance.md#keep-the-misses-visible)
scored only two NASA anchor pages. Its public results remain historical.
Follow the repairs for [v4](card8a-review.md), [v5](card8a-rereview.md),
[v6](card8a-support.md) and [v7](card8a-paper.md). The final synthetic
benchmark retained 18/18 eligible crops and four expected page fallbacks.
A separate mixed-border control lost one real continuation and two crops.

[Mixed OCR](card8a-ocr.md) recovered a third phrase on a separate
derivative. [Catalog export](card8a-catalog.md) used a fake transport.
[Registry promotion](card8a-portable.md) used simulated object versions.

## Separate experiments

[Format16](card16-format-review.md#synthetic-evidence) checks only
metadata and review history after preflight. [Operational use](card16-format-review.md#operator-boundary)
remains deferred. Its synthetic result supplies no corpus coverage.

The sibling index also records isolated development work outside this
checkout. On the PR #4 base, the early 47-case selector improved complete
support from 15/25 to 22/25. A narrow ontology draft reached 13/13.
TinyCLIP recalled 21/24 at three but returned 11/24 guarded links against
12/24 for captions. Six version-change scenarios passed with a real graph.
The Lambda image and Rattle bootstrap had blockers. The A2UI prototype
used an in-memory graph.

On the Card 6d base, a separate alias adapter still
returned six extra links per mode and failed three governance controls.
Those probes remain unmeasured on the integrated Card 8 reader.
