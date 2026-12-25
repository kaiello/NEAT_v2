# Card 16A · Local PDF page evidence

## Scope and checks

R01–R04, R07–R08, R11 and R70–R71. This isolated trusted-host
experiment extends [collection delivery](card16-search.md). Preserve
the approved raw bytes, observed key, version, length, SHA-256, page
order, sealed member, grant and original-delivery checks. Leave the
portable inventory, ordinary extractors, payload budgets, selection and
production paths unchanged. No silent conversion or automatic fallback.

* Require explicit host opt-in and a reviewed `page_proof` inside a local
  `qualified/v3` document. Pin the classification, padding count, full
  transcript and quarantine count in the approved manifest. A failure
  must prevent preparation and activation of the candidate.
* Accept only an original PDF header, a valid structural cross-reference
  and a terminal EOF followed by at most 1,024 bytes of PDF whitespace
  including NUL after the optional EOF line ending. Reject extra
  payloads, conflicting markers, repaired
  tables, incorrect declared lengths, changed versions and parser
  disagreement. Never trim, rewrite or replace an original.
* Require ordinary no-password opening. Allow plain PDFs and confirmed
  Standard handlers with effective user extraction permission. Reject
  required passwords, denied or ambiguous rights and unknown handlers.
  Never pass credentials to a reader or attempt recovery. Independent
  operator approval of access and use remains mandatory.
* Verify physical counts and exact, unique native passages with PDFium
  and Docling. Bind the one-based page and line, zero-based viewer index,
  printed label if established, literal text and original version. Only
  text and definition passages qualify. Never generate a region,
  occurrence, figure claim or table value. Account for all pages and
  quarantine captions, conflicts, duplicates and pages without usable
  native evidence. No OCR substitution. A requested quarantined anchor
  or member with no verified evidence cannot pass.
* Use synthetic originals for permission, padding, structure, locator
  and grant controls. Exercise local indexed collection delivery and
  original full/range readback in both Python modes. Load pinned E5
  before mixed parser imports. No system-wide renderer or runtime change.
  Keep the separate evaluation, full migration and cloud gates open.

### Review constraints

A selected definition must carry its printed key. A text passage needs
its exact printed heading or a neutral physical page and line key.
Reconcile explicit labels with isolated footer numbers. Exclude pages
with nonpainting native text and require independent visible-page review
for other rendering ambiguities. Recheck the original's structural and
permission classification on every build replay, including attachment.
