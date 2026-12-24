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
