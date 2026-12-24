# Card 14B · R01/R03/R04/R07/R11/R42/R70 local acceptance

Base **e620730c2f6a736bad9572d6d0caf69699f731dd**, tree
**34be92c375b7a097ecede8e4ab3fb96922ed3e51**. Tested implementation
**7992652430598879381de2777c80aa4c109729f5**, tree
**1f14f4edcad4e77cd54d4fcb4770c8b413365510**. The follow-up contains
documentation only. These checks use public, synthetic originals. The
[spec](card14b.md) and test commits precede their behavior changes.

## Earlier outcomes retained

* On b93f619 the SQLite abort of the second completion insert left a
  stranded seal. The existing damaged-release refusal passed.
* Before the footer change, an isolated 17 failed the marker check.
  After the first fix, repetition inside another line still obscured
  its PDF box. The added swatch control reproduced that failure.
* Before the new native gate, an injected vector DDL failure never fired
  during publication. The v1-only loader rejected the v2 native bundle.
  The initial registry test lacked the new view. Earlier v1-only bridge
  checks also rejected the v2 positive. The completed checks below keep
  all original negative cases.
* The first atlas run on 1ab2152 reopened eight links. The exploratory
  broader runs during development passed 104/111 in normal Python
  and 107/114 in optimized Python. Each skipped six graph tests and one
  CLIP test. These counts span revisions. Use the checks below for the
  exact implementation. Historical [PR13](pr13.md)
  and earlier evaluation outcomes remain unchanged.

## Reproduction

Linux x86-64, Python 3.12.14, SQLite 3.53.1, OpenJDK 21.0.13, Neo4j
Community 5.26.12 and driver 6.0.3, Tesseract 5.5.0. Python environment
from requirements.txt and requirements-rank.txt included Docling Parse
4.7.1, docling-core 2.51.1, pypdfium2 4.30.0, Pillow 11.3.0, ReportLab
4.4.9, NumPy 2.2.6, ONNX Runtime 1.23.2 and tokenizers 0.21.4.
Pre-stage the repository's SHA-checked Neo4j Unix archive and E5 files
as in the [offline setup](../tools/etl/hybrid/README.md#offline-reproduction).
Set NEAT_NEO4J_ARCHIVE and NEAT_MODEL_DIR to those local inputs. The
E5 revision was ffb93f3bd4047442299a41ebb6fa998a38507c52.

~~~sh
export NEAT_RANK_TEST=1 OMP_THREAD_LIMIT=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false AWS_EC2_METADATA_DISABLED=true
python -I -B -S tools/verify.py --offline --expect 7992652430598879381de2777c80aa4c109729f5
python -I -B -S tools/etl/check.py
python -I -B -O -S tools/etl/check.py
set -- tools.etl.test_registry tools.etl.test_embeddings tools.etl.test_pipeline \
  tools.etl.test_cli tools.etl.test_skills tools.etl.test_capacity.Fixture \
  tools.etl.test_capacity.Windows tools.etl.hybrid.test_atlas tools.etl.hybrid.test_import \
  tools.etl.hybrid.test_search tools.etl.hybrid.test_standalone tools.etl.hybrid.test_visual \
  tools.etl.hybrid.test_r70 tools.etl.hybrid.test_mixed tools.etl.test_runtime \
  tools.etl.test_completion tools.etl.test_folio tools.etl.test_view \
  tools.etl.hybrid.test_bundle tools.etl.hybrid.test_activation tests.test_bundle \
  tests.test_extract tests.card8a_layout tests.test_store
python -B -m unittest -v "$@"
python -B -O -m unittest -v tools.etl.test_completion tools.etl.test_folio \
  tools.etl.test_view tools.etl.hybrid.test_bundle tools.etl.hybrid.test_activation
python -B -m tools.etl.hybrid --standalone
python -B -m tools.etl.hybrid --standalone --qualified
python -B -m tools.etl.hybrid --standalone --mixed
python -B -m tools.etl.hybrid --standalone --atlas
~~~

Run the older graph tests with the same authenticated, disposable server.
Only the launcher changes. All graph operations use the real driver.

~~~sh
NEAT_GRAPH_TEST=1 python -B -c 'import logging, unittest
from contextlib import nullcontext
from neat import connection
from tools.etl.hybrid.standalone import sandbox
logging.getLogger("neo4j").setLevel(logging.ERROR)
with sandbox() as graph:
    connection.local_graph = lambda: nullcontext(graph)
    tests = unittest.defaultTestLoader.loadTestsFromNames(["tests.test_bundle_access", "tests.test_graph"])
    result = unittest.TextTestRunner(verbosity=2).run(tests)
    raise SystemExit(0 if result.wasSuccessful() and not result.skipped else 1)'
~~~

A separate smoke check launches 32 identical SQLite completions on eight
threads. Each returned successfully. A conflicting completion failed and
left both lookups unchanged. This exercises completion concurrency only.

~~~sh
python -B -c 'from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from tools.etl.pipeline import Objects
from neat.core import require
with TemporaryDirectory() as folder, ThreadPoolExecutor(8) as pool:
    store = Objects(folder)
    seal = store.put("etl/round/release.json", b"synthetic")
    other = store.put("etl/round/release.json", b"different")
    build = "1"*64
    for task in [pool.submit(store.complete, "round", build, seal) for _ in range(32)]:
        task.result()
    require(store.read("SEAL#round") == store.read("REGISTRY#" + build) == dict(generation=1, ref=seal))
    try:
        store.complete("round", build, other)
    except ValueError:
        require(store.read("SEAL#round") == store.read("REGISTRY#" + build) == dict(generation=1, ref=seal))
    else:
        raise ValueError("unexpected conflict acceptance")
    print("32 identical completions converged. Conflicting completion refused.")'
~~~

## Results

* The offline verifier passed the board check, 54/54 controls per mode
  and 22/22 reader checks. The standard-library ETL controls passed 31
  of 34 per mode, skipping the three optional model checks in isolation.
* The normal suite passed 107 of 108. Only the optional CLIP model
  check was skipped. A separate clean patch replay passed
  all 15 new 14B controls in optimized Python. The separate
  legacy authorization and graph tests passed 13/13 without skips.
* The native failure test exercises the driver's vector DDL call,
  delays the head write until membership succeeds and injects a
  replacement verification failure. Retry, rollback to a fresh ticket,
  read-only reopening, source-only revocation and total revocation passed.
  Synthetic T7 rows retain different evidence IDs and share their header
  and occurrence. The unnumbered Spares table has no invented cells.
* The default hybrid CLI reported 11 supports, two clarifications,
  eight abstentions and 18 original reads per edition. Both tickets
  had 17 indexed passages. Stale links and revocation checks passed.
  Both lexical lanes missed probes 6 and 17. E5 missed 6. Hybrid
  missed 6 in r1 and both 6 and 17 in r2. The table reports top-three
  recall separately from evidence delivery.

| Edition | BM25 | Full-text | E5 | Hybrid |
| --- | --- | --- | --- | --- |
| r1 | 14/16 | 14/16 | 15/16 | 15/16 |
| r2 | 14/16 | 14/16 | 15/16 | 14/16 |

* The v1 CLI passed all four routes with two physical occurrences
  on one page and three anchored edges. The mixed run kept 36 older
  full-text hits and 32 stronger older vectors indexed. Both raw lanes
  returned the current target only. The native v2 test uses two real
  synthetic PDFs and verifies a cross-document redirect, a two-way
  ambiguity, one populated table, and a second object on that page.
* The v1 capacity CLI verified both ONLINE indexes and 1,691 passages
  on 1,662 assets over 190 pages. Eight original reads and three
  abstentions passed. Top-three recall on exact keys was 6/6 for BM25,
  full-text and hybrid, 5/6 for E5. Every lane found 2/2 tile probes.

The Linux archive tests exclude Windows, CLIP inference, deployed
packages, a new independent evaluation, production infrastructure and
licensed content. No hosted model, cloud operation or CI run. These
checks do not authorize deployment or generalize to a new corpus.
