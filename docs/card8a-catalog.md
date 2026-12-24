# Card 8A · R65 document catalog export

The [offline adapter](../tools/assets8a/catalog.py) projects **one PDF version**
from an already verified `assets8a/v1` manifest. The reader retains authority
over the manifest and original bytes. This experiment has no network client,
service credentials, upload, catalog provisioning or live interoperability claim.

## OpenMetadata mapping

Target the OpenMetadata 2.0.0 [CreateFileRequest][request] subset for a
[PDF File][file] in a Drive Service. The service and team identifiers here
are fictional fixtures. A future integration would have to resolve them
against a real deployment and register the five string [custom properties][custom].

| Request field | Local source |
| --- | --- |
| `service`, `fileType` | Fixed `neat-local`, `PDF` |
| `name` | `doc-` plus a domain-separated digest of scope, edition, document and immutable version |
| `checksum`, `fileVersion` | Original PDF SHA-256 and exact version. The schema limits `sourceHash` to 32 characters. |
| `owners` | One team [entity reference][ref] with the trusted operator's UUID |
| `extension` | `neatScope`, `neatEdition`, `neatDocument`, `neatProfile`, `neatManifestSha256` |

The lineage runs from the versioned original through the extraction profile
to the SHA-256 of `neat.core.canonical(manifest)`. This digest is an opaque
pointer. Resolving it requires a separate current grant and verification of
the retrieved bytes. Keep the lineage on this one record. OpenMetadata's
[AddLineageRequest][lineage] requires an [edge between entity references][edge].
We have no second registered endpoint. Never create entities for pages,
assets or relationships, or export quotes, paths, locations, signed links,
credentials, source bytes or arbitrary manifest metadata.

## Local contract

* `project(manifest, owner, permitted)` returns a typed JSON request or
  `None`. Check `permitted(scope)` before hashing the manifest and again
  before returning. Only literal `True` permits access. Supply a trusted
  callback bound to the current reader and publication. Owner metadata
  grants no rights.
* Accept repository slugs, a canonical nonzero team UUID, lowercase SHA-256
  and a 1–128 character ASCII version beginning with a letter or digit
  and containing only letters, digits, dots, underscores, plus or minus.
  Reject `null` and mutable `latest` placeholders. The upstream projector
  verifies page, asset, relation and original content. The catalog checks
  the envelope and builds a fresh field allowlist.
* `FakeCatalog.upsert(manifest, owner, permitted)` stages only the projected
  bytes and rechecks access before committing. An identical replay returns
  the same request with no new write. Different bytes at the same identity
  raise `ValueError` without replacing the first record. Changed versions
  get distinct identities. `FakeCatalog.get(scope, name, permitted)` rechecks
  access before and after lookup and returns an independent copy. Missing
  and denied reads both return `None`. The in-memory fake is single-process.
* The CLI can use the fake's `writes` counter to report aggregate progress.
  Withhold the request itself from logs. Run the [controls](../tests/card8a_catalog.py)
  with `python -B -m unittest tests.card8a_catalog` and repeat with `-O`.

[request]: https://raw.githubusercontent.com/open-metadata/OpenMetadata/2.0.0-release/openmetadata-spec/src/main/resources/json/schema/api/data/createFile.json
[file]: https://raw.githubusercontent.com/open-metadata/OpenMetadata/2.0.0-release/openmetadata-spec/src/main/resources/json/schema/entity/data/file.json
[ref]: https://raw.githubusercontent.com/open-metadata/OpenMetadata/2.0.0-release/openmetadata-spec/src/main/resources/json/schema/type/entityReference.json
[lineage]: https://raw.githubusercontent.com/open-metadata/OpenMetadata/2.0.0-release/openmetadata-spec/src/main/resources/json/schema/api/lineage/addLineage.json
[edge]: https://raw.githubusercontent.com/open-metadata/OpenMetadata/2.0.0-release/openmetadata-spec/src/main/resources/json/schema/type/entityLineage.json
[custom]: https://docs.open-metadata.org/v2.1.x/how-to-guides/guide-for-data-users/custom
