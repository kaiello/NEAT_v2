# Card 14B · R04 concurrent completion reads

A retry must observe the run seal, build registry, active head and
predecessor in one SQLite snapshot. A concurrent commit may appear before
or after that observation. It must never create a false missing or
inconsistent artifact error. The same rule applies to the final readback.
Keep the existing state decoder, immutable object checks and publication
gate. Reject a partial pair or a disappeared completion for a known
active or previous build. Never repair it.

The synthetic [completion checks](../tools/etl/test_completion.py) pause
the CLI immediately before finalization. A second connection commits the
prepared pair as a retry reads the seal. Assembly and the next CLI retry
must return the same seal without activating a head. No timing sleeps,
private inputs or external services are required.

## Focused verification

On base `c2764370000c7519bfadc257ee0bd969e7162611` the new interleaving
test raised `ValueError` in the separate registry read. With the snapshot
change all five completion tests passed in each mode on CPython 3.12.14
and SQLite 3.53.1. The three related worker, retry and rollback checks
passed in normal mode. These checks use synthetic PDFs and local SQLite.

```sh
python -B -m unittest -v tools.etl.test_completion
python -B -O -m unittest -v tools.etl.test_completion
python -B -m unittest -v tools.etl.test_pipeline.Slice.test_duplicate_worker_racing_failure \
    tools.etl.test_pipeline.Slice.test_completed_retry_validates_without_writing \
    tools.etl.test_pipeline.Slice.test_inconsistent_predecessor_stops_before_writes
```
