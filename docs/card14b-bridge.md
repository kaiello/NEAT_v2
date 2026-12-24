# Card 14B · normalized evidence contract

R01–R03, R11, R17, R42, R51 and R70. Preserve the existing
[qualified/v1 import](../tools/etl/hybrid/README.md#qualified-import-boundary)
and reader limits. The local `qualified/v2` adapter handles a bounded
bundle. Both versions use canonical JSON and the independent SHA-256
pin. The build is `core.identify(schema, digest)`. Generation and grants
belong to the release ticket. A successful import grants no access.

* Supply `schema`, `scope`, `edition`, `documents` and `links`. Each of
  one to four document slugs maps to `source`, `pages` and `assets`.
  Each original has its own edition-qualified key, version and digest.
  Retain the v1 field limits. Bound the whole bundle to 16 MiB, 192
  pages, 2,048 assets, 4,096 parts and 4,096 links.
* Each asset has one key, kind and ordered list of parts. Reject
  collisions across documents after NFC normalization and case folding.
  Locations are unique by document, physical page and line. Preserve
  the printed label or null independently of the physical page.
* Each v1 part gains a `role` and `region`. Text and definition passages
  use `passage` with null occurrence and region. Figures, images and
  tables start with a `caption`. Each `continuation` starts on a later
  page. Each caption or continuation owns a distinct occurrence.
  A table `row` must immediately follow the caption or preceding row on
  the same page and share that occurrence. Retain each row's own evidence
  ID and exact quote. The reader chooses which rows support a request.
* Only a caption or continuation can carry a reviewed region. Supply
  null by default or a positive-area `[left, top, right, bottom]` rectangle
  in the displayed page's normalized unit square. The trusted verifier
  must confirm the exact original, label, part, region approval, link
  anchors and completeness before import. Geometry alone cannot establish
  approval. No crop, interpretation or inferred cells follow.
* Use the existing typed links across the bundle. Resolve literal See
  redirects only. Preserve every anchored reference. Two or three
  distinct targets need clarification and more than three require
  abstention. Do not select a target by rank.

[Development controls](../tools/etl/hybrid/test_bundle.py) exercise a
populated table, a second object on its page, a continuation, two
originals, branching, a redirect and invalid witnesses.
