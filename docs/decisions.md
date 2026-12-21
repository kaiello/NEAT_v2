# Decisions and component provenance

[Requirements](spec.md) · [Architecture](architecture.md) · [Test evidence](acceptance.md) · [Console gates](aws-console-checklist.md)

## ADR 1 · Keep evidence authoritative

Use separate Lambda packages for extraction and reading. Native PDF text
and English OCR produce source-bound records. Exact identifiers and explicit
links take priority. Show the verified caption or quote and original page.
Withhold ambiguous support and never generate a figure interpretation.

Use a separately operated [Neo4j Community](https://neo4j.com/open-source-project/)
server (GPLv3) for typed traversal. The [local launcher](../neat/local.py)
pins its disposable image. A pilot requires a reviewed private endpoint.
We chose Community because it provides a native labeled property graph
under GPLv3 with parameterized Cypher over Bolt. Core paths use no plugins.
[Memgraph Community](https://github.com/memgraph/memgraph/blob/master/LICENSE)
uses a business source license. [Apache AGE](https://age.apache.org/) is a
permissively licensed alternative that would need a separate adapter and
deployment review. Do not assume a managed PostgreSQL service supports it.
The state store owns the active generation and grants. Check every graph
hop against that scope and build, then verify the selected evidence against
the completed artifact. Reauthorize every source request, including ranges.
See [design provenance](architecture.md#design-provenance) for prior patterns.

## ADR 2 · Limit model authority

- **Local ranking only.** [E5-small-v2](https://huggingface.co/intfloat/e5-small-v2)
  (MIT), revision `ffb93f3bd4047442299a41ebb6fa998a38507c52`, scores eligible
  candidates on the developer CPU. [Encoder pins](../neat/rank.py) cover the
  tokenizer and ONNX model. Use 384 dimensions and the `query: ` and
  `passage: ` prefixes. A score cannot authorize access or establish support.
- **Developer routing experiment only.** Disable hosted inference in Lambda
  and GovCloud. Allow only the two fixed fictional questions on the developer
  machine, at most **three requests total for this task including retries**,
  96 generated tokens per request and a 15-second timeout. Use only
  `deepseek-flash` at `https://api.deepseek.com/chat/completions`. Send no
  document data, user authorization context, runtime identifiers, URLs or
  tools. Accept only a lookup with a complete literal term or an abstention. Reject errors and unexpected output
  without switching models. This budget does not renew on restart.
- The [14 December 2026 announcement](https://api-docs.deepseek.com/news/news261214/)
  and [API guide](https://api-docs.deepseek.com/) document the alias for
  [DeepSeek-V4.1-Flash-1214](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214).
  The published repository and weights are MIT. The [checkpoint metadata](https://huggingface.co/api/models/deepseek-ai/DeepSeek-V4.1-Flash-1214)
  reported `1589ebaad349c28fa53ee02584ff0b48c1728522`. This identifies the
  weight repository only. The hosted alias can change and service terms
  apply separately. Recheck [upstream changes](https://api-docs.deepseek.com/updates/)
  before any future approval. A private OpenAI-compatible endpoint serving
  open weights requires separate approval.

## Component inventory

| Installation boundary | Pinned packages and upstream licenses |
| --- | --- |
| [Ingest](../requirements-ingest.txt) | [awslambdaric](https://pypi.org/project/awslambdaric/4.2.3/) 4.2.3 and boto3 1.42.1 (Apache-2.0). [docling-core](https://pypi.org/project/docling-core/2.51.1/) 2.51.1 and [docling-parse](https://pypi.org/project/docling-parse/4.7.1/) 4.7.1 (MIT). [Pillow](https://pypi.org/project/Pillow/11.3.0/) 11.3.0 (MIT-CMU). [pypdfium2](https://pypi.org/project/pypdfium2/4.30.0/) 4.30.0 (Apache-2.0 OR BSD-3-Clause) AND LicenseRef-PdfiumThirdParty. |
| [Reader wheels](../requirements-reader.txt) | [neo4j driver](https://pypi.org/project/neo4j/6.0.3/) 6.0.3 (Apache-2.0 AND Python-2.0). boto3 1.42.1, botocore 1.42.9 and s3transfer 0.16.0 (Apache-2.0). jmespath 1.0.1, pytz 2026.6, six 1.17.0 and urllib3 2.8.1 (MIT). [python-dateutil](https://pypi.org/project/python-dateutil/2.9.0.post0/) 2.9.0.post0 (BSD-3-Clause with Apache-2.0 option for later contributions). |
| [Synthetic development](../requirements.txt) | Selected ingest and reader packages plus [ReportLab](https://pypi.org/project/reportlab/4.4.9/) 4.4.9 (BSD) and [PyYAML](https://pypi.org/project/PyYAML/6.0.3/) 6.0.3 (MIT) for fixture generation and offline template checks. |
| [Optional host ranking](../requirements-rank.txt) | [NumPy](https://pypi.org/project/numpy/2.2.6/) 2.2.6 (BSD-3-Clause), [ONNX Runtime](https://pypi.org/project/onnxruntime/1.23.2/) 1.23.2 (MIT), [tokenizers](https://pypi.org/project/tokenizers/0.21.4/) 0.21.4 (Apache-2.0). |

The [ingest image](../Containerfile) uses CPython 3.12 on Debian Bookworm
amd64, [Tesseract](https://github.com/tesseract-ocr/tesseract) 5.3.0-2 and
[English data](https://packages.debian.org/bookworm/tesseract-ocr-eng)
`1:4.1.0-2` ([tessdata_fast](https://metadata.ftp-master.debian.org/changelogs/main/t/tesseract-lang/tesseract-lang_4.1.0-2_copyright),
Apache-2.0 for both engine and data). The measured SHA-256 of
[`eng.traineddata`](https://packages.debian.org/bookworm/all/tesseract-ocr-eng/filelist)
was `7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2`.

Before redistribution, inventory the actual transitive packages, OS and
native libraries, retain licenses and notices, and review source obligations
for any bundled GPL components. This list covers the named inputs only.
Upstream licenses grant no rights to team documents.

The upstream repository is public. This review branch stays local. Apache-2.0 is a proposal for newly
authored code pending rights clearance and owner approval. No project
license is granted here.

## ADR 3 · Inventory routing and local packaging

Use [pure Python inventory matching](../neat/nlp.py) over the active
projection. Document qualifiers, asset types and exclusions narrow the pool.
The trusted request identity controls access. Require every part of a compound lookup to
resolve. The semantic lane credits a word overlap by 0.025 only at
cosine 0.79 or higher. A score of 0.80 and a lead of 0.03 over a different
terminal asset are required for semantic fallback. Two aliases sharing
one destination must not suppress one another. A supported number is a
necessary check on an attribute request. The check alone cannot prove
the number describes exactly what the question asks.

Verify E5 once per scorer. Cache at most 16 passage batches of eight.
The cache contains no policy decisions or graph results. Initialize the
reusable scorer before Docling on Windows to avoid a native DLL ordering
conflict. One-shot ranking retains its separate-process fallback. The
same approved model and English OCR data are used. No second encoder,
hosted model, PDF rewriting or generative graph extraction is needed.

The [search target](../Containerfile) uses the [six existing packages](../requirements-search.txt)
listed in the component inventory above. It loads approved weights from a
read-only directory for local rehearsal. Keep the dependency source
separate from the build context. The optional [semantic template](../template-semantic.yaml)
keeps the graph and storage boundaries of the original. It specifies the
model directory. Delivery is still an open decision. Review the weight delivery,
private identity, latency and memory budget before any pilot. Lambda
remains the only application compute target.

## ADR 4 · R25–R28 handoff and packaging

This decision updates ADR 3 for Card 5d. Keep the same CPU encoder and
the same 0.79 semantic floor for lexical credit, 0.80 score threshold
and 0.03 lead over another terminal asset. Credit up to two matches at
0.025 each. A uniquely named specific head noun printed in the quote
can supply a second anchor. Keep every eligible competitor. A printed
multiword table title may distinguish a kit from the bare component
family. Match counts against the requested row and interpret electrical
symbols with their original case. These are bounded English heuristics.

Separate transport from runtime. The [search build](../Containerfile)
copies only the pinned tokenizer and model from a named context and
checks both digests as its unprivileged user. Keep the resulting image
private and treat it as containing model weights. The original template
still uses the lexical ZIP. Search checks claims and payload before
opening E5. If a configured model cannot initialize, return 503 to a
valid caller. Source and Index have no dependency on local E5 availability.
An already initialized scorer retains the approved bytes for its lifetime.

Use [external cases](asset-contract.md#handoff-pack) as a strict
conformance test. Benchmark targets measure aggregate coverage. An
operator's required cases each have to succeed. The check treats the
operator manifest and questions as trusted synthetic truth and assumes
a private directory that stays unchanged while reading. Re-extraction
uses the same pinned local tools on the original bytes. A human must
still review the transcription. No new model, license or cloud service
is approved by this decision.

## ADR 5 · Separate paraphrase safety, pack acceptance and offline reproducibility

[R29–R32](spec.md#paraphrase-safety-and-handoff-replay) retain the
inventory-based selector. Require each named count subject on a numbered
line of the selected path. Require a measured value of the requested
dimension for a unit question. Distinguish document roles before ranking.
Temporal wording can locate an entry in the active edition. That does
not certify that the manual is up to date. Retrieval never computes a
total, converts units or interprets an illustration.

A capitalized “Image” or “Table” can start a counted stock row. The drafter
keeps numbered rows including periods after quantities and units. The
projection accepts a caption noun followed by lowercase item words and
an integer in a contiguous table row. Headers and continuations remain
separate. Review prose with numbers, column layouts and unusual units
manually. These heuristics do not infer page layout.

Measure five fixed families against numbered rows, typed links and the
original quotes. Report the full inventory separately from the graph
sample. Keep case-level failures in operator receipts as one-based indices
with bounded modes and statuses. Choice order is presentation only, which
supersedes the older ordered-choice wording in the
[transport description](asset-contract.md#handoff-pack). Duplicate choices
are invalid. Validation must include **all** required positives.

Separate application packaging with cached layers from rebuilding with
local archives. The private kit binds a clean revision to exact reader
sources, image configuration IDs, archives and pinned inputs. Compare the
checksum inventory digest with a trusted separate record. A checksum made
by an unknown sender supplies no trust in executable packages. The
operator must separately approve any Debian and ingest wheel inventory.
A fresh local clone and two functional no-cache builds are required for
R32. Image ID equality is informational because build metadata can differ.
No additional model, release, distribution right or cloud action follows
from this decision.

## ADR 6 - Separate relevance from evidence identity

[The Turbopuffer article](https://turbopuffer.com/blog/rip-vector-database)
describes making its vector index secondary to stable records. For this
pilot, one immutable asset key within a verified edition remains the
identity. Language routing uses the permitted inventory as a gazetteer.
A literal mention can qualify a caption, a table row, or another passage.
We do not add graph edges from similarity.

The [hybrid guide](https://turbopuffer.com/docs/hybrid) describes combining
full-text and vector rankings. Contextual requests use local BM25
(k1 1.2, b 0.75) and optional E5 cosine scores. Each channel contributes
up to eight ranks including ties at the boundary. Add reciprocal votes
1 / (60 + rank). Only positive text matches and cosine scores at least
0.79 enter these lists. A tied lead abstains. The first-stage input is
bounded to at most 128 assets, so exact local scoring avoids approximation
error and a service dependency. Older exact, redirect, comparison and
general discovery paths retain their own policies. Results in E5 mode
can still use an exact or lexical route.

Measure candidate quality against source-only labels. Never promote a
method solely for gaining matches on a reviewed corpus. Preserve mismatches
for adjudication. A production scale case would need separate cost,
latency, filtered recall and entitlement tests before choosing an ANN
service. This experiment adds no remote index, network path or new model.
Native extraction succeeded on all eight reviewed pages. Keep the
per-page OCR fallback and immutable originals. A wholesale OCR rewrite
would invalidate the source-byte pins and would not address these misses.

## ADR 7 - Validate navigation against the original asset

Keep retrieval and source validation separate. Interpret commands and
output fields only in the request for an eligible asset. Preserve
descriptive words for comparison with the printed caption. Apply the
same checks on redirects, comparisons, exclusions and table lookups.
If a requested part is unsupported, withhold the response. The precise
meaning of an image remains outside the contract.

This revision changes only the local reader rules. The earlier missed
requests occurred after native text extraction. No new OCR layer,
language model, embedding index, graph relationship or cloud service
is required. Continue to measure missed support separately from wrong
sources and denied reads. Keep first-run results even when the same
pack becomes visible regression material.

## ADR 8 - Verify table rows and document roles before returning evidence

Apply the same row checks to ranked and literal table matches. A header
may identify the property, but its title cannot supply a missing value.
A requested numbered label must occur as a phrase. Keep the original
case of electrical units. A qualitative superlative needs the actual
printed comparison and supporting concepts in a definition.

A document named beside an entry identifies its source. The document
after a redirect verb identifies its destination. Resolve these roles
before discarding structural words. Admit a polite clause only when a
single target remains and the requested continuation exists. Keep
disputed labels and any later decision in separate score reports.
See [Card 6b evidence and limitations](acceptance.md#card-6b-review-results).
