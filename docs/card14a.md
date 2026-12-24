# Card 14A · indexed evidence delivery

## R71 contract

Exercise [R05–R08 and R11](spec.md) and [R13–R14](spec.md#semantic-retrieval)
through Search and Source. The feature is a local, trusted runtime option.
Keep the current reader and the [synthetic PR13 measurements](pr13.md)
as comparators. No request may select a different index or entitlement.
Card 14B owns registry changes.

1. Pin the complete active cohort, build, edition, generation, subject
   and both grants before each native lane's first top-k. Use PR13's
   per-ticket full-text and E5 indexes with graph voting off. Recheck
   after I/O. No global top-k followed by permission filtering.
2. Pass ranked keys into selection. Reserve literal names and complete
   ID families first. Never repair a missing identifier. Bound expensive
   work after discovery to eight owners and 96 windows. Scan all eligible
   owners for competing witnesses independently of scores. A missing
   required nominee, incomplete family or over-budget witness set cannot
   produce a unique answer. Exercise more than 96 authorized windows.
3. Require typed, ordered witnesses for every request and printed edge.
   Keep units, property, quantity, direction, page and document roles
   attached. Require a table header and matching row on the same page.
   A percentage cannot prove a count. A reversed caption cannot prove
   a relation. Support only bounded English wording and exact quotes.
   No interpretation, invented qualifiers or inferred table values.
4. Return verified exact lookup or witnessed sources, ordered as asked.
   Mark related suggestions separately if emitted. Distinguish required
   support from optional context. Clarify two or three proven alternatives
   without links. Abstain on larger branches, incomplete requests or
   unsupported detail. Preserve printed redirect before destination.
   A See Also link alone never proves its target.
5. Reopen from a fresh authorized projection. Bind immutable version,
   digest, document, physical page, line, label, method, asset and
   occurrence. Check full and range bytes independently through Source.
   Withhold stale or unauthorized links. Keep existing reader caps.
   Qualified input requires a separately trusted manifest verifier and
   versioned original reader. Never substitute a generated answer or PDF.

## Public engineering gate

Freeze public examples and independent expected source positions before
implementation. Run the same ordinary synthetic questions through the
incumbent and opt-in Search. Report qualified examples separately when
there is no incumbent adapter. Score ordered seeds, routes, disposition,
typed original evidence, missing and surplus links separately. Related
results earn no support credit. Reopen every returned link against the
expected original. Require all named positive cases, clarifications and
abstentions correct, zero unsupported or surplus links and 100% original
and range matches on the candidate. Require no loss of correct baseline
cases. Show a removed indexed nomination changes a supported decision.
Require stale pin, revoked and absent grant checks, plus real local
Community 5.26.12 and pinned E5. Report failures as measured.

This is a development gate. Preserve the [Card 6d miss](research-index.md#card-6d-results).
Independent unseen NLQ, licensed corpus validation, registry reliability,
deployment and owner adoption remain separate.

## Local use

Prepare the [offline ETL dependencies and pins](../tools/etl/hybrid/README.md#offline-reproduction).
Use the verified E5 pair in `NEAT_MODEL_DIR`. The Linux examples use
the verified Community archive in `NEAT_NEO4J_ARCHIVE`. Omit
`--standalone` for the existing local Podman launcher. The command
initializes E5 before the driver. No credentials, API or input files
are supplied by the question.

```sh
python -B -m tools.indexed --standalone --reopen \
  --question "How many foam pads are listed in T7?" \
  --question "Show T7 lens caps 2%" --question "Which drawing has a latch?"
python -B -m tools.indexed --standalone --qualified --reopen \
  --question "Where does detent point?" --question "switch" \
  --question "Which passage mentions the amber light before startup?"
```

Each invocation creates an isolated synthetic session. Repeat
`--question` to reuse it. Each output line contains the Search response.
`--reopen` fetches every returned link through Source before teardown
and prints the byte count and SHA-256. The links need the active session.
The command neither serves a persistent URL nor writes out a document.

## How selection works

Only trusted Python configuration can set `Runtime.indexed` on the
[handlers](../neat/handlers.py). The [reader](../tools/indexed/reader.py)
uses [Native.nominate](../tools/etl/hybrid/native.py) to combine full-text
and E5 scores with the existing reciprocal ranks. Search runs without
the comparison baseline, graph votes or image model. The driver checks
the entire active ticket and graph projection before ranking.
The [selector](../tools/indexed/selection.py) accepts keys only from the
first eight nominations. A second pass checks other authorized owners
for competing matches. Missing alternatives veto an apparent singleton.
The 96-window limit covers the union of owners on delivered routes.
The independent check and graph validation still scale with the full
inventory. A larger inventory does not gain a latency guarantee.

An exact key uses `verified`. A supported natural-language lookup uses
`sources` with ordered hits. A printed redirect must precede its destination.
An opening caption can accompany the matched continuation as `context`.
The response identifies the original page, never a generated explanation.
Ambiguity carries two or three keys without evidence. A partial request,
unsupported attribute or missing witness abstains. English navigation
supports a small set of directional and wording equivalents. Query
similarity alone cannot supply a property, measurement or cell.

* **Bundle.** Use an already activated, sealed E5 build with the existing
  [ETL stage](../tools/etl/hybrid/bench.py) and `Reader(Bundle(engine, rt))`.
  Retain the existing locator, path and original-byte checks. The example
  table supports reviewed integer item counts. Percentages and conversions
  are outside this grammar. The example image has a typed passage and
  page. Its caption has no geometric occurrence in the asset catalog.
* **Qualified.** Use [qualified.load](../tools/etl/hybrid/qualified.py)
  and the [adapter](../tools/indexed/normalized.py) in a trusted process.
  The authority supplies `current(subject)`, a fixed manifest digest,
  `read()`, `verify(doc)` and `original(subject, ref)`. The last must
  independently authorize the exact version and return the observed
  reference and original bytes. Build the engine, wrap
  `Reader(Adapter(engine, digest, read, verify, original))`, then inject
  it into a runtime for the same scope. The adapter checks the manifest
  again, verifies the printed graph and compares the observed version,
  digest and exact evidence locator on every reopen. The upstream
  verifier must establish the [anchor contract](../tools/etl/hybrid/README.md#original-source-contract).
  Qualified tables support literal asset navigation. The v1 manifest
  lacks reviewed cell annotations, so scalar requests abstain.

The [qualified fixture](../tools/indexed/sample.py) uses a separate PDF
parser, 27 pages, 105 segments, two distinct captions on the same page,
a single redirect and a two-target See Also branch. The last passage
comes after 100 unrelated entries. The mock authority covers one active
whole-document cohort. A real registry must supply the active grant,
trusted anchor validation, immutable version reader and delivery channel.
No registry migration, fine-grained grant partition, concurrent publisher
or large-document delivery service is implemented here.

## Reproduction and scoring

```sh
python -B -S -m unittest discover -s tools/indexed -t .
python -B -S -O -m unittest discover -s tools/indexed -t .
python -B -m tools.indexed.check --standalone
```

The [public cases](../tools/indexed/cases.py) bind expected dispositions,
ordered seeds, routes and original lines to individual questions.
[Prior graders](../tools/evaluate6d.py) could credit related nominations,
pair reordered cases with positional truth or combine surplus evidence
with another counter. The [Card 14A scorer](../tools/indexed/grading.py)
keeps prior measurements intact. It compares case-bound expectations,
counts optional context at most once and reports surplus and missing
links separately. The [handler check](../tools/indexed/check.py)
reconstructs IDs and page URLs and compares full PDF bytes and a range
against the original for every link. The public line map is independent
of the projection. Ordered route checks distinguish missing evidence
from a correctly located but merely related suggestion.

## Public results

Measured code `3b18c1d4614a770d07b790d9bd131e73c858c61e`, tree
`2bb39af0ee529f8e56eee055ddcddb666d273038`, on Linux x86-64 with CPython
3.12.14, local Neo4j Community 5.26.12, driver 6.0.3, ONNX Runtime 1.23.2
and the existing pinned E5 pair. Both native indexes reached ONLINE.
The development gate passed. No independent or production acceptance
follows from visible questions.

| Reader | All correct | Support | Clarify | Abstain | Related returns | Context links | Surplus links | Full and range pairs | Median Search ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Default v3 | 19/29 | 6/13 | 1/2 | 12/14 | 8 | 5 | 5 | 31 | 12.32 |
| v3 with E5 | 19/29 | 6/13 | 1/2 | 12/14 | 8 | 5 | 5 | 31 | 21.81 |
| PR13 evidence-first selector | 21/29 | 6/13 | 2/2 | 13/14 | 3 | 4 | 3 | 24 | 2.65 |
| Indexed | 29/29 | 13/13 | 2/2 | 14/14 | 0 | 1 | 0 | 22 | 63.68 |

The 29 cases were fixed before implementation. Both v3 runs missed
cases 5–7, 10–13, 15, 16 and 20. The evidence-first selector missed
5–7, 10–13 and 16. Case 16 asks about a percentage on a table with
counts. Case 20 reverses the caption relationship. Correct bytes alone
do not establish that a returned passage supports a request.

Two separate indexed checks passed. The normalized book scored 9/9
(four supports, one clarification, four abstentions, five link pairs).
Three additional document-role controls passed (one cross-document
route, two refusals, three link pairs). These controls followed the
initial rehearsal. All 30 indexed citations across the three checks
reopened as full originals and exact ranges, including one context
link. All 13 distinct bundle links were denied after revocation.
Wrong pins and insufficient grants were withheld on both fixtures.

Search timings include handler and graph validation, exclude staging
and separate Source fetches and reflect a single fixed-order local run.
The indexed route was slower. These tests compare complete policies,
so they cannot isolate the incremental effect of E5. The earlier
interrupted review, initial Windows failure and [prior acceptance
boundaries](pr13.md#candidate-review) stay on their own revisions.

## R71 independent review correction

The independent review of `7e0535c` reproduced the earlier counts but
returned **NO-GO** for the complete R71 contract. The visible cases missed
destination-type errors, dropped page obligations, a plural caption
mismatch and incomplete coordinated navigation. The earlier score remains
a measurement of that revision. Keep the default reader unchanged.

Freeze the following paired controls before correcting the opt-in reader.

* Bind an origin type to the named entry and a requested destination
  type to the final asset on a verified printed path. Require a true
  redirect for a redirect request. Keep a See Also suggestion separate.
* Return every caption page of the identified object in source order for
  all pages. Require exactly two distinct caption pages for both pages.
  A continuation needs a printed continuation on a later page. For
  continuation-only requests the opener is context. Singular and plural
  captions exclude ordinary prose. Rows cannot count as captions.
* Interpret a leading type on a list of bare IDs as shared. An explicit
  type on a later member governs that member. Check each request in order,
  abstaining on any mismatch. Clarify a bare family only when its complete
  set of two or three members is eligible, nominated and authorized.
* Require independent public truth for disposition, ordered support and
  optional context, asset occurrence, source revision, locator, cell and
  typed edge. Count absent links separately from absent rows. Swapping
  same-page occurrences or reclassifying sources as verified must fail.

Require the earlier 29, three and nine indexed checks to remain correct.
Report additional paired questions separately. Require all revised public
expectations and every full and range read to pass, with no missing or
surplus links. Include dependency-free indexed controls in CI. A fresh
independent review is still needed before any sealed evaluation.

### Public correction measurements

The paired cases were frozen at `af61ae7`. With the unchanged reader and
earlier scorer, the new bundle cases scored 16/31 and the new qualified
cases 4/8. Those rehearsal counts predate the stricter grading rules.

Measured code `a67d7cbdf8656bbe8674dff9aeefda336dd78260`, tree
`561e0a24d153f0d25f84b2d113c4e6946a8b6c7e`. The local Linux run used the
same pinned E5 and Community versions as above. Normal and optimized
Python each passed 45 offline indexed controls and 13 related handler,
import and retrieval controls. The engineering workflow includes the
offline indexed controls in both modes.

| Indexed group | Correct | Support | Clarify | Abstain | Full and range pairs | Median Search ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original bundle | 29/29 | 13 | 2 | 14 | 22 | 77.67 |
| Document roles | 3/3 | 1 | 0 | 2 | 3 | 62.49 |
| Original qualified | 9/9 | 4 | 1 | 4 | 5 | 178.31 |
| Review bundle | 31/31 | 15 | 1 | 15 | 36 | 66.13 |
| Review qualified | 8/8 | 3 | 0 | 5 | 5 | 228.00 |

All 71 citations reopened, including three context rows. There were
zero missing rows, missing links, surplus rows or related returns.
All 16 distinct bundle links failed closed after revocation. The scorer
now checks the expected release, printed path roles, context position
and exact occurrence per line, even when two figures share a page.
Each reviewed count also requires the exact printed row and cell pair.

On the same strict contract, v3 scored 25/31 on the new bundle cases
(11.91 ms median). On the original 29, v3 and v3 with E5 each scored
18/29 and evidence-first scored 20/29. Each lost one grading point for
case 2, “Open table T7”. They returned the correct table as `verified`.
This contract reserves `verified` for literal key lookups and expects
`sources` for that typed request. The earlier scores and readers are
unchanged. These are single-run development timings.

The opt-in grammar checks destination types on the authorized terminal
asset. Legacy bundles retain the graph labels of printed See routes.
Qualified manifests require an explicit redirect, never a See Also
suggestion. A complete shared definition family may clarify. A shared
type applies to later bare names and IDs. Page requests require a single
visual object with a printed opener and strictly later continuations.
Combining a page request with a list or a redirect, or qualifying a
continuation with additional descriptive detail, remains unsupported.
The public checks do not close independent review, unseen NLQ or the
Card 14B registry gate.

### R71 final support guards

A fresh independent review reproduced all 80 cases on `4e72e30` and
found two additional incorrect support classes. Freeze the new pairs
separately before changing selection. Keep the default reader unchanged.

* Decline a coordinated request with descriptive detail. An independently
  named second object cannot inherit support from the first. Continue to
  accept plain ordered typed names and IDs.
* A content condition applies to each requested caption or page. Preserve
  only the matching lines as support and keep the opening caption as
  context when a later page alone matches. Require two witnessed pages
  for a filtered pair. Preserve explicit whole-object navigation.
* Require all previous cases and the new group, including full and range
  reads. Check the user-facing CLI and the independent source truth in
  normal and optimized Python. Preserve the independent review boundary.

The 19 new cases were frozen at `ad3d70b37fb349fe1f5f9f553842e99944f959ab`.
The unchanged CLI passed 10/19. Cases 1, 3, 5 and 6 lost a shared
qualifier. Cases 10–14 overstated which pages proved the detail.

At `d483f7f1c84706bb5d497092ff0a5bdb03f95300` (tree
`7540445cdbe74b84c9163c0d75a3dfb6a4498e54`), only the opt-in selector
changes reader behavior. Plain typed lists retain order. Coordinated
detail abstains, including where the intended scope might be inferable.
For a descriptive plural request, each supporting caption must contain
the ordered witness. An explicit request for all or both pages of a
named object can include other continuations. With a descriptive name,
that exception requires the full normalized opening title and the matching type.
The earlier limits on combined page requests still apply.

The normal Linux handler and CLI runs used the same local Community
5.26.12 and E5 pins. The new group passed 19/19, with eight supported
requests and 11 abstentions. All 19 citations reopened through the CLI
and through the handler's full and range checks, including four opening
captions correctly labeled as context. All earlier 80 indexed cases
and their 71 citation pairs passed unchanged. Both Python modes passed
47 indexed and 13 related offline controls. The earlier independent
findings remain on their measured revisions. The
[combined review](card14.md#independent-review-boundaries) records the
subsequent independent checks.

### R71 synthetic rendition portability

Keep the independent Windows **NO-GO** at `4e72e30`. Its 80 dispositions,
routes and orders and 71 source reads passed, but strict identity credit
was 52/80. Linux and Windows matched on every input except `caption_box`
for all eight public occurrences. In `original-asset-v2` that field
contains the exact union of PDFium glyph bounds. Unembedded Helvetica
permits different system substitutions. The qualified manifest also
includes its two occurrence IDs, so a changed box can change the entire
qualified build. The later Linux GO at `f548824` remains Linux evidence.

Use a single synthetic rendition, `r71-builtin-v1`, for the two disposable
indexed commands. Preserve every PDF, exact box, source pin, v2 occurrence,
build, locator, question and scoring rule. Neither the live reader nor
the shared ETL, registry or private import adapter selects this profile.
Never recompute the expected answer from the extraction under test.

* In a dedicated fresh process before opening PDFs, remove the system
  font mapper using the [PDFium 6462 API](https://pdfium.googlesource.com/pdfium/+/refs/heads/chromium/6462/public/fpdf_sysfontinfo.h).
  The [implementation](https://pdfium.googlesource.com/pdfium/+/refs/heads/chromium/6462/fpdfsdk/fpdf_sysfontinfo.cpp)
  takes the mapper's system interface away, selecting
  [internal substitution](https://pdfium.googlesource.com/pdfium/+/refs/heads/chromium/6462/core/fxge/cfx_fontmapper.cpp).
  This setting lasts for the process. Include the parent doing publication
  replay, both spawned ingest workers and the separate qualified parser.
* Before accepting fixture work, check pypdfium2 4.30.0, PDFium
  126.0.6462.0 and a separate, in-memory Helvetica calibration page.
  Pin the built-in Chrom Sans OTF font digest and the exact glyph metrics
  of an unrelated calibration line. Stop on unknown versions, late
  initialization or mismatches. Never install or distribute fonts.
* Require the unmodified 99 public checks, 90 original/range pairs,
  revocation and ordinary CLI readback. Compare the eight exact v2 IDs
  to the existing independent truth. Report Windows separately after
  an independent native run. Keep prior release-specific extraction
  identities immutable. No portability claim for arbitrary PDFs.

#### Calibration and Linux receipt

Run `python -B -m tools.indexed.check --standalone` as a fresh process
on the verified Linux archive. The ordinary local launcher omits
`--standalone`. Repeat with `-O` and run the two Search CLI examples
above. The [synthetic launcher](../tools/indexed/__main__.py) installs
the [profile](../tools/indexed/rendition.py) before starting the graph.
Its spawned workers repeat the check. Importing the reader or running
the shared ETL does not install the profile. Do not use the disposable
launcher inside a long-lived PDF application. PDFium initialization
before calibration is an error.

For an isolated preflight in a separate interpreter, run

```sh
python -B -c "from tools.indexed import rendition as r; observed=r._probe(); print(observed); r.verify(observed)"
```

The Linux calibration yielded an unembedded 15,025-byte Chrom Sans OTF
face with SHA-256 `a02339e95d20db14cbdfc1c6baf359cd36a091d5434925c3a4040f60e1a1af9e`.
The canonical list of all 25 character boxes for the separate calibration
line hashed to `3841f25fae9d7d5ed27ebf4246e7a1121dafa14c0aefb0d984214a8d14a3859f`.
Only hashes and the calibration text are retained.

At `81c9a550dea45781ce1090cf1f7365dd466748ab`, tree
`fb2ef11d4a4932a5efc7e0c9e394868c1f8ff569`, the normal local Linux
handler run retained all 99 public results and 90 full/range citation
pairs. All non-timing fields agreed with the earlier Linux report.
Five separate CLI requests reopened 13 originals across all eight
caption occurrences. The eight complete identity inputs, including
the caption boxes, and the qualified manifest digest matched the
`4e72e30` Linux fingerprints exactly. Both Python modes passed 53 indexed
and 13 related controls. The earlier Windows failure remains recorded
on its original revision. See the [combined Windows verification](card14.md#combined-windows-review)
for the calibrated replay.
