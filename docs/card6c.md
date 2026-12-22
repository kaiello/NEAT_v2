# Card 6c evidence review

Start from [the pinned Card 6b verifier](https://github.com/kaiello/NEAT_v2/commit/3fce0f61b45cfa31fa447ad7701623474a0d5d53).
Its public gate passed 205 tests, including real graph and package checks.
On the separately authored project pack each mode completed 15/18 supports,
clarified 3/5 and abstained 12/13 for 30/36 overall. Each reopened 41 links
with six extras and checked revocation. Equal totals do not identify shared
failures or their cause. Preserve that first result and leave the reservation
and inputs closed.

## Development contract

Freeze [wind tunnel examples](../tests/card6c_cases.py) first. They are
synthetic development data. Run both modes on the same inventory and check
the exact seed set or clarification choices. Never infer hop correctness
from a selector test. Exercise a separate real Valve redirect through
both editions, source reopening and withdrawal of access. Keep the existing
model, OCR, graph schema and retrieval-only contract.

## Review gate

Require [R46–R49](spec.md#card-6c-evidence-selection), including the frozen
public tests, before interpreting a new result. After freezing the candidate
and passing the public checks, ask a separate evaluator to author and seal
a different 3–4 PDF synthetic bundle with 30–36 questions covering all three
modes of response. No sharing private questions, originals or expected keys.
Use a single guarded invocation, once per retrieval mode. Require at least
90% complete E5 support and in both modes all clarifications, all negative
abstentions, zero extra links, real reopens and verified revocation.
Handoff still requires every expectation in both modes. Do not tune on the
new pack or retry a started run. Stop for review even if it passes.

## Before changes

Ran the public example inventory directly through the pinned selector.
Lexical completed 9/12 supports and E5 11/12. Each clarified 1/5 and
withheld 10/17. Both selected multiple records for four single-target
requests, accepted missing qualifiers and returned sources for unsupported
attributes. An explicit two-ID request with "both" failed before retrieval.
These observations precede any graph call. They justify testing shared
English routing and eligibility before considering another encoder.
