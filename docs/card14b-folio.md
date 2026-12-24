# Card 14B · R01, R02, R08 and R17 printed folios

A schema 2 ETL bundle may carry an isolated outer numeric footer. Preserve
the exact native lines, their order and all offsets. The reader opens the
original at the physical page. For example, printed folio 17 can occur on
viewer page 1. Never insert a synthetic page marker or cite a footer as
evidence.

The trusted adapter copies a footer witness only from the checked inventory
when there is no explicit page marker. Inventory uses the PDF's unrotated
visible frame and checks isolation on the bottom baseline. Review and
publication replay extraction against the pinned original. The optional
internal page field `footer` records the one-based line, line box, visible
frame and rotation. Coordinates use the inventory's bottom-left PDF user
space. When the number also occurs inside another line, require one
exact footer line and one matching box in the outer footer area. The
reader checks that the unique line equals the declared label
(1–5 ASCII digits), its box lies in the bottom tenth and outer fifth of
the unrotated frame, and other content remains. Fail closed on ambiguity,
missing geometry, a conflicting marker, OCR or a body number. The old
explicit marker, unlabeled page and schema 1 rules stay intact. No new
manifest, request or response fields, PDF dependencies or size limits.

Run `python -B -m unittest tools.etl.test_folio` to exercise synthetic
bundle ingestion, review, publication, Search and full and range Source
reads plus unsupported labels and malformed witnesses.
