# Card 6d implementation plan

Freeze the [spec](../docs/spec.md#card-6d-planned-evidence-retrieval)
and independent public expectations before modifying retrieval.
The dependency order is corpus, plan, passage recall, facet decision,
real path verification and public freeze. The offline proposal parser
can run in parallel with the fixture work. Compare only a single shared
candidate snapshot for each public question. Main risks are authorization
drift, dropped ties, cross-row joins, overlong evidence and SDK retries.
Check those with negative tests before the live comparison. Keep the
public candidate separate from every historical release and blind input.
