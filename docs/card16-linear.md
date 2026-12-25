# Card 16A · Local linearized PDF admission

## Additional structural gate

R01, R02, R04, R07 and R08. Preserve the [native span profile](card16-spans.md)
and previous [permission and page checks](card16-local-pages.md).
Allow the linearized exception only for a bounded opening linearization
dictionary and exactly two related cross-reference sections. Require
the terminal startxref to name the early section and its sole forward
Prev to name the final section. For classic tables require the interior
zero startxref and EOF between the first trailer and page body. For
streams validate both XRef headers and offsets. Check declared original
length, hint extents, page count, first page, section ends, trailer
boundaries, object identities and distinct in-file offsets. Reject
loops, unsupported hybrids, ambiguity, missing sections, repairs,
truncation and extra payload. Keep the unchanged original and bounded
terminal whitespace policy.

Generate fresh synthetic documents only. Check ordinary no-password
opens, extraction permission, independent native line agreement, both
Standard R2 and R6, and denied, malformed or inconsistent cases. Never
supply reader credentials or convert a source. Hold nonpainting and
unverified OCR layers. Native parser agreement alone cannot establish
visibility. Any future promotion of an OCR layer requires independent
exact raster evidence and its own review. Verify original full and range
readback through authenticated local Search and Source.

## Operator boundary

No new runtime package is needed. Continue using the separately enabled
[local page workflow](card16-local-pages.md#operator-contract). The
[structural validator](../tools/etl/local_linear.py) uses the installed
strict pypdf dictionary reader and bounded file coordinates. The opening
dictionary must end inside the first 1,024 bytes. Validate one contiguous
classic subsection or XRef stream per half, at most 500,000 objects,
generation-zero live entries, direct structural numbers and in-file
addresses. Require one or two nonoverlapping hint extents and a primary
hint stream. Check the physical first page against the declared object.
Keep the existing 64 MiB original, 1,024-page and 1,024-byte padding
limits. No payload or authentication limits change.

This is a deliberately limited structural profile. Incrementally updated
linearization, hybrid references, extra subsections, unrecognized layouts,
nonstandard padding and ambiguous offsets stay out. The check does not
validate every hint-table semantic or sanitize PDF content. The strict
ordinary readers must still agree and the exact version must remain
pinned. The host must confirm visible text on the original. A page with a
detected nonpainting layer has no authorized native passage. Silent OCR
promotion, raster inference and interpretation of figures remain excluded.

## Synthetic checks

At `097c5c77`, the three generated classic cases were rejected before
the policy checks. Stream variants opened. The first successor at
`1fb6304` passed six groups. Two additional tests reproduced a
damaged stream declaration falling through as an ordinary file and an
impossible declared first-page boundary reaching extraction. The next
revision refuses both and verifies the primary hint object.

Tested runtime `d787a81c3be12f5f3a7172f137861fdca6de5cff`,
tree `39051897e5c291e52ef7912a1342ed456dd179f0`. Use the same
[offline environment](card16-spans.md#synthetic-checks), including
Python 3.12.14, pypdf 6.21.4, pypdfium2 4.30.0, Docling Parse 4.7.1
and cryptography 50.0.0. Set `NEAT_LINEAR_FIXTURE_PYTHON` to the absolute
path of a trusted test interpreter with pikepdf 9.5.2 and libqpdf 12.2.0.
The [test writer](../tools/etl/linear_fixture.py) runs in an isolated
process, accepts no source document and starts from new blank pages.
Repeat with `-O` after `-B`.

~~~sh
python -B -c 'from tools.etl import embeddings; embeddings.initialize(); import unittest; unittest.main(module=None)' -v tools.etl.test_linear tools.etl.test_local_pages tools.etl.test_local_r6 tools.etl.test_local_spans.Spans
python -B -m tools.etl.linear_smoke
python -B -S tools/engineering.py --check
~~~

Each Linux mode passed 39/39 controls. All six combinations of classic
and stream layouts with plain, ordinary permitted Standard R2 and R6
opened with exact native lines and padding. Eight restricted or
password-required variants stopped before Docling. Independent count,
permission, corrupted chain, hint, duplicate address, appended data,
invisible layer and truncation controls passed. A separately generated
plain two-page Ghostscript 10.05.1 FastWebView file also passed local
structure, count and policy checks in both modes.

The [live Neo4j/E5 exercise](../tools/etl/linear_smoke.py) used two
new permitted classic originals, Standard R2 and R6, each with 369 bytes
of padding. Per mode, two pinned asks verified the correct second physical
page, quote, source version and digest. Both full files and both 400-byte
suffixes matched exactly. Both unauthorized opens were denied. The same
key without edition pins remained ambiguous. pypdf emitted its nonzero
first subsection warning. The opening table starts at a nonzero object
by design. The structural and independent reader checks still ran.
Neo4j reported absent optional edge types.

Independent review, native parity, actual source compatibility, visible
page review, corpus coverage and evaluation gates remain open. No private
original or held material was used. No production or Lambda work ran.

## First-page boundary and fragment corrections

R01, R02, R07 and R08. Independent review of `112794c3` found two
blocking errors. The initial end-of-section test accepted an earlier
object terminator or included a later page object. Ordinary prose split
into fragments could also yield support even though a split printed
definition abstained. The previous synthetic results remain visible.

* Compute the complete first-page section from both validated cross-
  reference sections, independent of the declared `/E`. Exclude the
  structural dictionary, cross-reference streams and hint objects.
  Accept a position from immediately after the last first-section
  object's terminator through the following PDF whitespace. Do not
  cross a hint, a later object or the main cross-reference boundary.
  Preserve the independent parser, permission, original and identity
  requirements. Exercise classic and stream layouts, early and late
  offsets, and ordinary permitted Standard R2 and R6 fixtures.
* Every split native run is navigation-only, including ordinary prose
  and a run split within a single line. Keep its fragments and original
  coordinates available for explicit, authorized navigation. Reject
  fragment support and citations through the live question path. Verify
  that an unsplit witness still supports a pinned lookup.
* Keep the independently approved legacy receipt and exact digest
  comparison. Never reapprove a changed ID or infer visible text from
  parser agreement. Inspect the actual rendered page and explicitly
  hold white-on-white, hidden, clipped or uncertain passages.

### Focused verification

Runtime `0ad85962fc15f1f1b3b03f7498032a8cbc96e3ed`, tree
`6101e122d50762f86df4558d747dc5b62e6f80b3`. Use the synthetic setup
above, including its isolated writer. Repeat with `-O` after `-B`.

~~~sh
python -B -c 'from tools.etl import embeddings; embeddings.initialize(); import unittest; unittest.main(module=None)' -v tools.etl.test_linear tools.etl.test_local_spans.Spans tools.etl.test_local_pages tools.etl.test_local_r6 tools.etl.test_legacy_spans
python -B -m tools.etl.split_smoke
python -B -m tools.etl.linear_smoke
~~~

Both Linux modes passed 47/47 checks. Staging the same synthetic bytes
and page reviews on `112794c3` accepted all eight positions. The corrected
stager agreed with libqpdf on eight of eight. Classic offsets 961 and
962 passed, while 824 and 1139 failed. Stream offsets 1040 and 1041
passed, while 902 and 1218 failed. A Ghostscript fixture with a trailing
hint admitted 1418 and 1419 and rejected 1560 beyond the hint.

The [live split check](../tools/etl/split_smoke.py) reproduced false
support for both ordinary fragments on `112794c3`. Each corrected run
verified all 68 line identities, four navigation results, five abstentions
without citations and one unsplit answer with evidence. Five full and
five range reads matched the original and a denied range returned no
bytes. The linearized smoke repeated both permitted R2 and R6 readback
pairs, one ambiguous request and two denied opens.

The opt-in projection policy is now `outer-strip-join-space/v2`. A v1
seal may encode the old support decision. Regenerate from the unchanged
original, review and approve a new projection and stage a fresh release.
Do not relabel a seal. Retain independent legacy receipt and digest
checks and the mandatory visual holds above. The bounded final-object
parser rejects layouts requiring unsupported indirect lookups.
Independent review and native parity for this correction remain open.
These synthetic checks establish neither corpus coverage nor pilot approval.
