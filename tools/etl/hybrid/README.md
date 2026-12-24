# PR13 roadmap · optional hybrid retrieval experiment

This synthetic development gate follows the [page ETL](../README.md) and
runs independently of its capacity rehearsal. It leaves the reader, CLI
publication and review contracts, old measurements, packages and releases
unchanged. No external endpoints, operator data or production inference.

## Contract before implementation

* R01–R04, R11, R15, R51. Only use the generated bench r1/r2 bundles.
  Require the active, sealed, E5-enabled build and the exact current
  scope, edition, generation and ticket. Check both read and source
  rights, the graph grant and the entire eligible inventory **before**
  ranking. Check again after I/O. Reject missing or stale artifacts,
  revision mismatches, revoked access and malformed evidence. A new
  ticket needs its own indexes, even on rollback.
* R03, R22, R37, R61–R67. Index each reviewed support separately, including
  definition, prose, OCR, caption, table header and row. Reuse the exact
  pinned ETL E5 line vectors and bind original SHA-256, version, physical
  page, evidence, asset and occurrence when available, model, revision,
  input digest, modality, dimension and normalization. Retain typed
  NeatAsset owners, ordered NeatEvidence and their original page nodes.
  For T7 use only reviewed, exact cell spans from the synthetic rows.
  Never extract a guessed table, read an unreviewed crop or infer a fact.
* R07, R11, R12. Exercise Community 5.26.12 in a disposable authenticated
  loopback database. Verify ONLINE native full-text and cosine vector
  schemas and membership. Use a dedicated label for each immutable whole
  ticket and modality. Never rank a global pool and filter by grant later.
  No per-document rights or concurrent writers in this bounded experiment.
* R05–R08, R13–R16, R37, R42, R51–R52. Reserve exact keys and prefix
  alternatives first. Overfetch and fuse by reciprocal ranks with stable
  ties and only explicit graph edges. Compare unchanged BM25, full-text,
  E5 ANN, hybrid and optional visual candidates at k=3. Independent
  scores cannot authorize a source. Keep the incumbent evidence gate,
  including qualifiers, ambiguity, abstention, paths and ordered original
  links. Return no partial result or generated answer. Check every issued
  citation against independently expected pages, quotes and original bytes.
* R12, R38–R41. Optionally compare English queries with whole-page pixels
  using a separate pinned, local, open-weight paired encoder. Verify its
  files before loading. Record page pixel digest and render identity.
  Shared pages confer no asset identification. Report this ranking
  separately. No crop approval or figure interpretation. Disabled by
  default. No automatic model downloads. A configured failure must block
  that experiment.
* R10, R16, R20, R54. Freeze small public synthetic probes before code.
  Record rank recall and latency separately from evidence decisions, first
  misses, verified links, denial and revision controls. Require exact paths
  for supported lookups, clarification without evidence on family ties,
  abstention on unsupported requests, and zero unauthorized or stale
  returns. Include the moved atlas, changed T7 value and revocation.
  This is a development comparison only. A separate reviewed benchmark
  must demonstrate gain before any route can replace an incumbent.

## Downstream capacity gate

R01–R04, R07–R08, R11, R37, R61–R67. Exercise a separate synthetic
adapter on one sealed [190-page atlas](../README.md#roadmap-capacity-gate-before-real-corpus-ingest).
Reconcile all immutable windows, occurrence predecessors, line and original
identities before issuing a distinct, local experiment ticket. A capacity
seal by itself must never grant access. No writes to a reader head, no
change to the 16-page reader limit and no capacity timing comparison.
Use the same native indexes and E5 pins on 1,588 exact glossary lines,
one OCR title and 102 captions for 62 figures and 11 tables with 29
continuations. Search across pages 16–17 and through page 190. Reopen the
full original and verify fragment and occurrence for each selected page.
These grids have no verified cells. Decline unknown IDs and value requests.
This gate excludes visual inference at scale and grants no deployment or
real corpus authority.

## Qualified import boundary

R03, R07, R11, R51–R52. Accept a normalized, independently pinned
manifest from a trusted local adapter. Bind the source version and digest,
each reviewed segment and qualified occurrence, including two captions on
one page, and every anchored reference. Require complete original and
segment verification by the upstream adapter. Keep explicit redirects,
See Also suggestions and ordinary references distinct. Multiple targets
must remain separate graph edges and return alternatives without links.
Never follow one by rank. Verify all targets, anchor spans, roles and
membership before use. Refuse malformed or mixed inputs. Provide an
offline E5-only worker boundary, separate from the PDF extractor.
Exercise only generated synthetic data here. The licensed format and
operator environment require a private mapping and separate validation.

### Local mapping for a separately authorized source

Use [the normalized fixture](test_import.py) as a field example and
[the two-process rehearsal](sample.py) as the executable handoff. A
trusted adapter prepares a canonical UTF-8 JSON object (`neat.core.canonical`)
after validating the original, page map, ordered spans, relationships and
rights. Keep that private document on the authorized machine. Only the
synthetic rehearsal is exposed on the command line.

| Field | Boundary |
| --- | --- |
| Envelope | `schema="qualified/v1"`, slug `scope`, `edition`, `document`, immutable `source` with key `sources/{scope}/{edition}/{document}.pdf`, version and SHA-256, integer `pages` from 1 to 192. Manifest limit 16 MiB. The source remains upstream. |
| `assets` | 1–2,048 distinct reviewed keys, each up to 240 printable characters. Supply `kind` as definition, text, figure, image or table and nonempty ordered `parts`. Maximum 4,096 parts total. |
| Part | One-based `page` and `line`, printed `label` or null, `method` native or ocr, exact `quote` up to 2,048 characters and 512 E5 tokens including prefix, `occurrence` as a distinct verified SHA-256 for a caption or null for prose. The pair of page and line must be unique. Keep continuation parts under the same key. No inferred prose, table cells, or regions. |
| `links` | At most 4,096. Use exact `source` and `target` keys, zero-based source `part`, zero-based Unicode character `start` of the printed target and `relation` as redirect, see_also or reference. Every distinct span survives. Require complete English See syntax for redirects. A lone suggestion stays on the source. Multiple distinct targets require clarification. |

Run the index stage in a fresh process without Docling loaded. A parser
process may exit after the private handoff. The following Python interface
has no built-in file or network transport.

```python
from tools.etl.hybrid import qualified

engine, index = qualified.load(graph, current, subject, manifest_sha256, read, verify)
counts = engine.build()
ranking = engine.compare(subject, query, edition=edition, generation=generation)
decision, keys = qualified.resolve(engine, index, subject, key,
                                   edition=edition, generation=generation)
```

The caller supplies an isolated local NeoGraph and an independently
approved manifest hash. `current(subject)` must reauthorize a trusted
identity against a separately activated whole-document grant and return
a fresh head as in `neat.core.publish`. Bind `build` to
`core.identify("qualified/v1", manifest_sha256)` and `ticket` to
`core.identify("ticket", head_without_ticket)`. A hash alone grants
nothing. `read()` returns private normalized bytes after authorization.
`verify(doc)` must independently check the trusted original version,
digest, page, exact quotes, occurrence, ordering and relation roles
before returning literal True. Any failed check blocks the run.
`resolve` returns a route only. The upstream Source adapter must recheck
the same release and grants, reopen every original and verify each
locator before exposing evidence. An ambiguous route yields alternatives
only. No generic licensed delivery or Windows compatibility is certified.

## Index structure and limits

```mermaid
flowchart LR
  G[Active grant] --> R[NeatRelease ticket]
  R --> A[NeatAsset with kind]
  A -->|SUPPORTED_BY in order| E[NeatEvidence]
  E -->|INDEXED_AS| X[Ticket passage]
  X -->|ON_PAGE| P[Ticket source page]
  X -->|PRINTED_TARGET with span and role| A
  X --> F[Lucene full-text]
  X --> V[E5 cosine 384]
  P --> C[Optional CLIP cosine 512]
```

[Neo4j 5 full-text](https://neo4j.com/docs/cypher-manual/5/indexes/semantic-indexes/full-text-indexes/)
and [vector search](https://neo4j.com/docs/cypher-manual/5/indexes/semantic-indexes/vector-indexes/)
use separate native procedures. The vector call has no ACL argument.
Use one exact label per ticket and node type. Keep all writers outside
the query interval. Match the release and graph grant, verify indexed
membership, edges, properties, dimensions and vectors against the sealed
projection, and check the active head around scoring and delivery. This
linear readback is for development. Retire old indexes with their
disposable database. A shared mutable service needs lifecycle management
and a trusted eligibility boundary. Finer grants need isolated cohorts
or exact search over eligible rows before any ranking.

The baseline applies the existing BM25 to reviewed lines and then
collapses passages by owner. Full-text uses quoted tokens over keys,
exact quotes and any explicitly verified cells. Native ANN requests 32
neighbors. Retain the existing E5 cosine floor of 0.79, converted from
Neo4j's score. Combine best per-owner ranks with the existing reciprocal
rank helper (60, eight positions plus ties), stable key ordering and
exact key priority. The graph comparison transfers an additional vote to
a source of a verified printed edge. Qualified branching edges are checked
separately. Never rank through ambiguity. Approximate neighbor membership
may vary across rebuilds. Bench delivery also requires the incumbent
reader's entire evidence decision to survive the shortlist.

CLIP ranks whole original pages bearing reviewed figure, image or table
anchors. Several objects may share one page. Report the page ranking
independently. Never transfer a page vote to an object, E5 space, crop
or answer. The next evaluation needs distinct held drawings, scanned
labels, repeated captions and tables, an explicit page-only baseline,
independent object truth and latency and memory measurements. Require
demonstrated gain and a new review before enabling any broader use.

## Offline reproduction

Use the [ETL prerequisites](../README.md#run-in-an-isolated-checkout),
Python 3.12, English Tesseract, both repository requirement sets for
development and ranking, and a preloaded private graph. The default
launcher uses the existing pinned Podman image. On Linux with Java 21
use `--standalone` and set `NEAT_NEO4J_ARCHIVE` to the official
[Community 5.26.12 Unix archive](https://dist.neo4j.org/neo4j-community-5.26.12-unix.tar.gz).
The launcher checks the [publisher digest](https://dist.neo4j.org/neo4j-community-5.26.12-unix.tar.gz.sha256),
uses fresh authentication and a temporary loopback-only Bolt instance
with HTTP disabled, then shuts it down.

* Set `NEAT_MODEL_DIR` to the verified [E5 snapshot](https://huggingface.co/intfloat/e5-small-v2/tree/ffb93f3bd4047442299a41ebb6fa998a38507c52).
  At this revision the publisher lists `model.onnx` at the root. The
  historical nested download path returned 404. Pre-stage the root file
  and `tokenizer.json` matching both [existing byte and hash pins](../../../neat/rank.py).
* Only for `--visual`, additionally provide torch 2.8.0+cpu,
  transformers 4.55.4 and safetensors 0.8.0. Set `NEAT_CLIP_DIR` to
  exactly the eight [pinned files](visual.py) from the
  [LAION CLIP ViT-B/32 revision](https://huggingface.co/laion/CLIP-ViT-B-32-laion2B-s34B-b79K/tree/1a25a446712ba5ee05982a381eed697ef9b435cf).
  The [MIT model card](https://huggingface.co/laion/CLIP-ViT-B-32-laion2B-s34B-b79K#out-of-scope-use)
  excludes deployment. This English research run uses the 605 MB
  Transformers safetensors, CPU, original RGB render with square white
  padding, 224-pixel processor, 77-token limit and normalized vectors.
  Budget for the verified in-memory copy as well as model weights.

```sh
export OMP_THREAD_LIMIT=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 AWS_EC2_METADATA_DISABLED=true
export NEAT_RANK_TEST=1 NEAT_CLIP_TEST=1
python -B -m unittest discover -s tools/etl/hybrid -t .
python -B -O -m unittest discover -s tools/etl/hybrid -t .
python -B -m tools.etl.hybrid --standalone
python -B -m tools.etl.hybrid --standalone --qualified
python -B -m tools.etl.hybrid --standalone --atlas
python -B -m tools.etl.hybrid --standalone --visual
```

Without CLIP omit the last command and unset `NEAT_CLIP_TEST`. Each
command uses synthetic inputs only. The atlas command prepares one sealed
input for downstream verification. It does not benchmark worker counts.
The report contains aggregate checks and probe ordinals. A blocked CLI
exits nonzero. Keep comparison receipts private and review misses before
any integration decision.
