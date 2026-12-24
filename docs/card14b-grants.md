# Card 14B · R04 R07 R08 R11 R15 · Changes to grants

An ordinary grant update through the existing index handler creates a new
ticket even when the build stays fixed. With the local ETL store, restrict
this operation to the verified active release. A new build or rollback
requires explicit release approval. Preserve the existing event and single
conditional head write. All graph paths, native E5 schemas, projected rows,
membership and eligibility must pass before that write, including when
there are no source grants. Only the new ticket may use the new grants.
Never repair active indexes from a read path.

Exercise the actual handler on synthetic data and a disposable Neo4j server.
A failed readiness check leaves the old ticket usable. A successful retry
removes a limited user while retaining a reader. The reader must be able to
search the verified new index and reopen the original. Removed users,
old engines and stale links must fail. Include a second update replacing
the former source reader and verify the replacement reader's access.
Keep existing no-source, full revocation, rollback and interrupted index
tests. The ordinary graph double and lexical-only releases remain usable.

## Focused verification · local synthetic inputs

The previous acceptance record and measurements in
[card14b-acceptance.md](card14b-acceptance.md) stand as recorded.
On `c2764370000c7519bfadc257ee0bd969e7162611` the concurrent read test
failed. The [snapshot change](card14b-snapshot.md) is
`a3d5a438b5e6f6495ca91ecb382275749ff279ed`. With only that fix, both
new grant tests failed. A bare initial activation succeeded without release
approval, and the real grant update bypassed the injected eligibility failure.

The following checks target code `4915e4c7c27ee674e043925fcc8ebfb83a04ede2`,
tree `d8b77c4d718536b9af90799131744817fccd4b2e`. They use Python 3.12.14,
SQLite 3.53.1, Java 21.0.13, Neo4j Community 5.26.12, driver 6.0.3,
ONNX Runtime 1.23.2, tokenizers 0.21.4, Docling Core 2.51.1, ReportLab
4.4.9, pypdfium2 4.30.0 and local intfloat/e5-small-v2 revision
`ffb93f3bd4047442299a41ebb6fa998a38507c52`. Use the existing pinned
model and standalone archive environment. Repeat every command with
`python -B -O` for optimized mode.

~~~sh
python -B -m unittest -v \
  tools.etl.test_completion \
  tools.etl.test_pipeline.Slice.test_grants_require_the_current_approved_release \
  tools.etl.test_pipeline.Slice.test_graph_failure_rollback_and_revocation \
  tools.etl.test_pipeline.Slice.test_duplicate_worker_racing_failure \
  tools.etl.test_pipeline.Slice.test_completed_retry_validates_without_writing \
  tools.etl.test_pipeline.Slice.test_inconsistent_predecessor_stops_before_writes \
  tools.etl.test_view
NEAT_RANK_TEST=1 python -B -m unittest -v tools.etl.hybrid.test_activation
NEAT_GRAPH_TEST=1 python -B -c 'import logging, unittest
from tests import test_pilot
from tools.etl.hybrid.standalone import sandbox
logging.getLogger("neo4j").setLevel(logging.ERROR)
test_pilot.local_graph = sandbox
suite = unittest.defaultTestLoader.loadTestsFromNames("tests.test_pilot.SearchRuntime.test_index_and_source_never_initialize_search tests.test_pilot.Reader.test_rollback_does_not_restore_access tests.test_pilot.Reader.test_mid_read_withdrawal".split())
result = unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(0 if result.wasSuccessful() and not result.skipped else 1)'
~~~

The last command supplies the authenticated disposable Neo4j launcher
to the existing pilot tests. An initial run without the opt-in skipped
the two graph tests per mode. The rerun requires zero skips.
Docling reported its existing annotations deprecation warning.

| Focused checks | Normal | Optimized |
| --- | ---: | ---: |
| Completion, local lifecycle, registry | 11/11 | 11/11 |
| Real standalone Neo4j and local E5 activation suite | 4/4 | 4/4 |
| Pilot handler and graph controls | 3/3 | 3/3 |

No final skips or failures. The injected native eligibility failure
left the existing head, old engine and original link usable. Retry
verified the candidate before one head CAS. Generation 2 retained the
reader and removed the limited user. Generation 3 replaced the reader.
Both new tickets had ONLINE full-text and vector indexes. The retained
and replacement reader each reopened the exact atlas bytes. The active
engine never wrote indexes. Stale engines, stale links and removed users
failed closed. A failed path check also blocked the graph double.

This is a local E5 readiness check. Direct grant events carry no optional
visual encoder and prepare the text lanes only. The separate CLIP
experiment, full benchmark, CI, production and hosted services were not
run. The gate applies to the local ETL Objects store. Other stores retain
their existing graph preparation path. Applications must bind a fresh
read-only engine to the new ticket after each successful activation.
No 14A code, generated originals, indexes, test logs or models are in
this increment.
