# Engineering board

Generated from [engineering.toml](engineering.toml). [Rules](engineering.md) · [Test index](test-index.md) · [Research](research-index.md)

Implemented means present in the feature branch. Checked applies only to the listed evidence. No state authorizes a release.

## Dry run

Human review only. No actions or approvals.

No Lambda candidate or release designated.

- Hold Adopt14 (proposed) · [Owner decision on wider indexed use](../docs/card14.md)
- Hold C16 (NLQ, deferred) · [Card 16A - Freeze migration criteria after baseline](../docs/build-plan.md#card-16a--legacy-pilot-and-staged-integration)
- Hold C16B (LegacyMigration, deferred) · [Card 16B - Fresh independent cross-document NLQ acceptance](../docs/build-plan.md#card-16b--cross-document-evaluation-and-measured-improvements)
- Hold C17 (C16B, C9, LegacyMigration, LegacyParity, MatrixAcceptance, Review16, deferred) · [Card 17 - Lambda implementation and console review](../docs/build-plan.md#card-17--lambda-packages-and-console-review)
- Hold C9 (C16, NLQ, Review16, deferred) · [Owner and cloud approval for Lambda implementation](../docs/build-plan.md#card-17--lambda-packages-and-console-review)
- Hold Corpus (Adopt14, PR13, deferred) · [Card 15 - Validate one original and edition](../docs/build-plan.md#card-15--corpus-and-independent-evaluation)
- Hold FormatUse16 (IndependentFormat16, LegacyScope, deferred) · [Card 16A - Owner decision on operational format review](../docs/card16-format-review.md#operator-boundary)
- Hold LegacyMap (proposed) · [Accept crosswalk - read-only legacy inventory and mapping active](../docs/build-plan.md#legacy-inventory-and-crosswalk)
- Hold LegacyMigration (LegacyPilot, deferred) · [Card 16A - Ingest and verify every distinct approved original](../docs/build-plan.md#card-16a--legacy-pilot-and-staged-integration)
- Hold LegacyParity (LegacyMigration, deferred) · [Card 16B - Source-validated known legacy NLQ parity](../docs/build-plan.md#card-16b--cross-document-evaluation-and-measured-improvements)
- Hold LegacyPilot (C16, LegacyMap, LegacyScope, deferred) · [Card 16A - One-document migration pilot](../docs/build-plan.md#card-16a--legacy-pilot-and-staged-integration)
- Hold LegacyScope (proposed) · [Owner approval of legacy source scope](../docs/build-plan.md#card-16a--legacy-pilot-and-staged-integration)
- Hold NLQ (Corpus, deferred) · [Card 15 - Frozen independent blind baseline](../docs/build-plan.md#card-15--corpus-and-independent-evaluation)
- Hold PR13 (proposed) · [Owner decision on PR13 adoption](../docs/build-plan.md#r70-ingest-roadmap)
- Hold Review16 (C16B, LegacyMigration, LegacyParity, deferred) · [Card 16B - Independent review of full corpus and both NLQ results](../docs/build-plan.md#card-16b--cross-document-evaluation-and-measured-improvements)

## Kanban

| Stage | Card | Requirements | Needs | Results |
| --- | --- | --- | --- | --- |
| proposed | [Adopt14 · Owner decision on wider indexed use](../docs/card14.md) | [R71](../docs/card14.md) | C14, NativeReview14, Review14, Synthetic14 | — |
| proposed | [LegacyMap · Accept crosswalk - read-only legacy inventory and mapping active](../docs/build-plan.md#legacy-inventory-and-crosswalk) | [R70](../docs/build-plan.md#r70-ingest-roadmap), [R71](../docs/card14.md) | — | — |
| proposed | [LegacyScope · Owner approval of legacy source scope](../docs/build-plan.md#card-16a--legacy-pilot-and-staged-integration) | [R70](../docs/build-plan.md#r70-ingest-roadmap) | — | — |
| proposed | [PR13 · Owner decision on PR13 adoption](../docs/build-plan.md#r70-ingest-roadmap) | [R70](../docs/build-plan.md#r70-ingest-roadmap) | CorrectedCloud, PR12 | — |
| deferred | [C16 · Card 16A - Freeze migration criteria after baseline](../docs/build-plan.md#card-16a--legacy-pilot-and-staged-integration) | [R70](../docs/build-plan.md#r70-ingest-roadmap), [R71](../docs/card14.md) | NLQ | — |
| deferred | [C16B · Card 16B - Fresh independent cross-document NLQ acceptance](../docs/build-plan.md#card-16b--cross-document-evaluation-and-measured-improvements) | [R17-R20](../docs/spec.md#second-corpus), [R70](../docs/build-plan.md#r70-ingest-roadmap), [R71](../docs/card14.md) | LegacyMigration | — |
| deferred | [C17 · Card 17 - Lambda implementation and console review](../docs/build-plan.md#card-17--lambda-packages-and-console-review) | [R01-R12](../docs/spec.md), [R70](../docs/build-plan.md#r70-ingest-roadmap), [R71](../docs/card14.md) | C16B, C9, LegacyMigration, LegacyParity, MatrixAcceptance, MatrixSynthetic, Review16 | — |
| deferred | [C9 · Owner and cloud approval for Lambda implementation](../docs/build-plan.md#card-17--lambda-packages-and-console-review) | [R01-R12](../docs/spec.md), [R70](../docs/build-plan.md#r70-ingest-roadmap), [R71](../docs/card14.md) | C16, C8A, NLQ, Review16 | — |
| deferred | [Corpus · Card 15 - Validate one original and edition](../docs/build-plan.md#card-15--corpus-and-independent-evaluation) | [R70](../docs/build-plan.md#r70-ingest-roadmap), [R71](../docs/card14.md) | Adopt14, PR13 | — |
| deferred | [FormatUse16 · Card 16A - Owner decision on operational format review](../docs/card16-format-review.md#operator-boundary) | [R01-R12](../docs/spec.md), [R17-R20](../docs/spec.md#second-corpus), [R70](../docs/build-plan.md#r70-ingest-roadmap) | Format16, IndependentFormat16, LegacyScope, SyntheticFormat16 | — |
| deferred | [LegacyMigration · Card 16A - Ingest and verify every distinct approved original](../docs/build-plan.md#card-16a--legacy-pilot-and-staged-integration) | [R17-R20](../docs/spec.md#second-corpus), [R70](../docs/build-plan.md#r70-ingest-roadmap), [R71](../docs/card14.md) | LegacyPilot | — |
| deferred | [LegacyParity · Card 16B - Source-validated known legacy NLQ parity](../docs/build-plan.md#card-16b--cross-document-evaluation-and-measured-improvements) | [R17-R20](../docs/spec.md#second-corpus), [R70](../docs/build-plan.md#r70-ingest-roadmap), [R71](../docs/card14.md) | LegacyMigration | — |
| deferred | [LegacyPilot · Card 16A - One-document migration pilot](../docs/build-plan.md#card-16a--legacy-pilot-and-staged-integration) | [R70](../docs/build-plan.md#r70-ingest-roadmap), [R71](../docs/card14.md) | C16, LegacyMap, LegacyScope | — |
| deferred | [NLQ · Card 15 - Frozen independent blind baseline](../docs/build-plan.md#card-15--corpus-and-independent-evaluation) | [R70](../docs/build-plan.md#r70-ingest-roadmap), [R71](../docs/card14.md) | Corpus | — |
| deferred | [Review16 · Card 16B - Independent review of full corpus and both NLQ results](../docs/build-plan.md#card-16b--cross-document-evaluation-and-measured-improvements) | [R17-R20](../docs/spec.md#second-corpus), [R70](../docs/build-plan.md#r70-ingest-roadmap), [R71](../docs/card14.md) | C16B, LegacyMigration, LegacyParity | — |
| implemented | [C0-5 · Local pilot](../docs/build-plan.md) | [R01-R12](../docs/spec.md) | — | [PilotChecks (pass)](../docs/acceptance.md#commands-and-outcomes) |
| implemented | [C14 · Integrated synthetic retrieval](../docs/card14.md) | [R71](../docs/card14.md) | C14A, C14B, ReaderChecks14, ReaderReview14, RegistryChecks14, RegistryReview14 | [Independent14 (pass)](../docs/card14.md#synthetic-engineering-decision), [JoinedReplay14 (pass)](../docs/card14.md), [JoinedWindows14 (pass)](../docs/card14.md#combined-windows-review), [LinuxFocus14 (pass)](../docs/card14.md#combined-linux-review) |
| implemented | [C5A · Local semantic search](../docs/spec.md#semantic-retrieval) | [R13-R16](../docs/spec.md#semantic-retrieval) | C0-5 | [StagecraftChecks (pass)](../docs/acceptance.md#reproduction-and-scope) |
| implemented | [C5B · Cross-document evidence](../docs/spec.md#second-corpus) | [R17-R20](../docs/spec.md#second-corpus) | C5A | [Lumen (missed)](../docs/acceptance.md#frozen-inputs-and-method) |
| implemented | [C5C · Inventory routing](../docs/build-plan.md#card-5c-sequence) | [R21-R24](../docs/spec.md#local-language-routing) | C5B | [RelayHeld (missed)](../docs/acceptance.md#complete-support-at-k3) |
| implemented | [C5D · Operator verification](../docs/build-plan.md#card-5d-sequence) | [R25-R28](../docs/spec.md#local-handoff) | C5C | [Valve (pass)](../docs/acceptance.md#card-5d) |
| implemented | [C5E · Paraphrase regression](../docs/build-plan.md#card-5e) | [R29-R32](../docs/spec.md#paraphrase-safety-and-handoff-replay) | C5D | [Generated (pass)](../docs/acceptance.md#card-5e-results) |
| implemented | [C6 · Context and original pages](../docs/build-plan.md#card-6) | [R33-R41](../docs/spec.md#card-6-contextual-evidence) | C5E | [OriginalPages (missed)](../docs/acceptance.md#original-page-results) |
| implemented | [C6B · Table and document constraints](../docs/card6b-replay.md) | [R42-R45](../docs/spec.md#card-6b-safety-and-navigation) | C6 | [Separate6B (missed)](../docs/card6c.md) |
| implemented | [C6C · Evidence selection](../docs/card6c.md) | [R46-R49](../docs/spec.md#card-6c-evidence-selection) | C6B | [Blind6C (missed)](../docs/research-index.md#independent-retrieval) |
| implemented | [C6D · Default v3 route](../docs/card6d.md) | [R50-R54](../docs/spec.md#card-6d-planned-evidence-retrieval) | C6C | [Blind6D (missed)](../docs/research-index.md#card-6d-results), [Public6D (pass)](../docs/research-index.md#card-6d-results) |
| implemented | [PR11 · Engineering index](../WORKFLOW.md) | [R68](../docs/engineering.md) | C8A, V7 | [Local11 (pass)](../docs/engineering.md#r68-local-replay), [Review11 (pass)](../docs/engineering.md#pr-11-merge) |
| implemented | [PR12 · Cloud verification](../docs/cloud.md) | [R69](../docs/cloud.md#r69-contract) | Engineering, PR11 | [CI12 (pass)](../docs/cloud.md#cloud-a), [CloudA (error)](../docs/cloud.md#cloud-a), [CorrectedA (pass)](../docs/cloud.md#clean-cloud-runs), [CorrectedB (pass)](../docs/cloud.md#clean-cloud-runs), [CorrectedCI (pass)](../docs/cloud.md#independent-review-and-ci), [CorrectedPDF (pass)](../docs/cloud.md#windows-parity), [CorrectedReview (pass)](../docs/cloud.md#independent-review-and-ci), [PDF12 (error)](../docs/cloud.md#focused-checks), [Prep12 (pass)](../docs/cloud.md#preparation-receipt), [Review12 (missed)](../docs/cloud.md#cloud-a), [Timing12 (pass)](../docs/cloud.md#focused-checks) |
| experimental | [C14A · Indexed Search and Source](../docs/card14a.md) | [R71](../docs/card14.md) | IntegrationReview, PR13Lab | [Correction14A (pass)](../docs/card14a.md#public-correction-measurements), [Guard14 (pass)](../docs/card14a.md#r71-final-support-guards), [InitialMerge14 (missed)](../docs/card14.md#initial-joined-result), [InitialReview14A (missed)](../docs/card14a.md#r71-independent-review-correction), [JoinedRendition14 (pass)](../docs/card14.md#calibrated-synthetic-replay), [NativeMiss14 (missed)](../docs/card14.md#independent-review-boundaries), [Public14A (pass)](../docs/card14a.md#public-results), [ReaderIndependent14 (pass)](../docs/card14.md#independent-review-boundaries), [ReaderMiss14 (missed)](../docs/card14.md#independent-review-boundaries) |
| experimental | [C14B · Verified release and original registry](../docs/card14b.md) | [R70](../docs/build-plan.md#r70-ingest-roadmap), [R71](../docs/card14.md) | IntegrationReview, PR13Lab | [Activation14B (pass)](../docs/card14b-grants.md), [Ownership14B (pass)](../docs/card14b-grants.md), [RegistryIndependent14 (pass)](../docs/card14.md#independent-review-boundaries) |
| experimental | [C7A · Printed route recall](../docs/card7a.md) | [R50-R54](../docs/spec.md#card-6d-planned-evidence-retrieval) | C6D | [RouteRecall (missed)](../docs/card7a-acceptance.md) |
| experimental | [C7B · Opt-in witness checks](../docs/card7b.md) | [R55-R57](../docs/card7b.md) | C7A | [Proof (pass)](../docs/card7b-acceptance.md#observations) |
| experimental | [C8 · Reviewed aliases](../docs/card8.md) | [R58-R60](../docs/card8.md) | C7B | [Ablation (pass)](../docs/card8-acceptance.md#native-windows-completion) |
| experimental | [C8A · Original pixels and registry](../docs/card8a.md) | [R61-R66](../docs/card8a.md), [R67](../docs/card8a-portable.md#r67--registry-checks) | C8 | [AssetChecks (pass)](../docs/card8a-paper.md#linux-replay), [LinuxDiscovery (error)](../docs/card8a-paper.md#independent-engineering-review-and-final-native-replay), [NativeChecks (pass)](../docs/card8a-paper.md#independent-engineering-review-and-final-native-replay), [RegistryChecks (pass)](../docs/card8a-paper.md#linux-replay) |
| experimental | [Capacity16 · Card 16A - Bounded synthetic capacity](../docs/card16-capacity.md) | [R70](../docs/build-plan.md#r70-ingest-roadmap), [R71](../docs/card14.md) | C14, Synthetic14 | [VolumeLinux (pass)](../docs/card16-capacity.md#synthetic-evidence-log), [VolumeMiss (missed)](../docs/card16-capacity.md#prior-gaps-retained) |
| experimental | [Editions16 · Card 16A - Local edition access and binary delivery](../docs/card16-editions.md) | [R01-R12](../docs/spec.md), [R17-R20](../docs/spec.md#second-corpus), [R70](../docs/build-plan.md#r70-ingest-roadmap), [R71](../docs/card14.md) | Capacity16, SyntheticVolume16 | [EditionControls (pass)](../docs/card16-editions.md#synthetic-linux-results), [EditionLinux (pass)](../docs/card16-editions.md#synthetic-linux-results), [EditionMiss (missed)](../docs/card16-editions.md#earlier-results), [LifecycleControls (pass)](../docs/card16-search.md#synthetic-linux-results), [StreamLinux (pass)](../docs/card16-editions.md#synthetic-linux-results), [VersionControls (pass)](../docs/card16-search.md#synthetic-linux-results) |
| experimental | [Format16 · Card 16A - Rehearse format disposition with mock receipts](../docs/card16-format-review.md) | [R01-R12](../docs/spec.md), [R17-R20](../docs/spec.md#second-corpus), [R70](../docs/build-plan.md#r70-ingest-roadmap) | C0-5 | [FormatPeer16 (pending)](../docs/card16-format-review.md#independent-review), [FormatReplay16 (pass)](../docs/card16-format-review.md#synthetic-evidence) |
| experimental | [MatrixXY · Reviewed table intersections on synthetic originals](../docs/table-xy.md) | [R01-R12](../docs/spec.md), [R42-R45](../docs/spec.md#card-6b-safety-and-navigation), [R71](../docs/card14.md) | C14, Search16 | [AxisCorrection (pass)](../docs/table-xy.md#corrected-selection-evidence), [AxisFirst (missed)](../docs/table-xy.md#reproduced-selection-failures), [MatrixCollectionFirst (missed)](../docs/table-collection.md#development-findings), [MatrixCollectionLocal (pass)](../docs/table-collection.md#synthetic-linux-results), [MatrixCombinedLocal (pass)](../docs/table-collection.md#combined-results), [MatrixCombinedMiss (missed)](../docs/table-collection.md#combined-regression), [MatrixIndependent (pending)](../docs/table-xy.md#acceptance-still-pending), [MatrixLocal (pass)](../docs/table-xy.md#synthetic-results) |
| experimental | [PR13Lab · Synthetic parallel ingest and native retrieval](../docs/pr13.md) | [R70](../docs/build-plan.md#r70-ingest-roadmap) | C8A, CorrectedCloud | [CorrectedCLI (pass)](../docs/pr13.md#candidate-review), [EditionSwitch (pass)](../docs/pr13.md#integration-checks), [FusionChecks (pass)](../docs/pr13.md#integration-checks), [InitialWindows (error)](../docs/pr13.md#r70-native-compatibility-correction), [NormalizedLoad (pass)](../docs/pr13.md#integration-checks), [OperatorChecks (pass)](../docs/pr13.md#integration-checks), [Order13 (pass)](../docs/pr13.md#transition-replay), [PageControls (pass)](../docs/pr13.md#integration-checks), [Review13 (pass)](../docs/pr13.md#candidate-review), [SkillChecks (pass)](../docs/pr13.md#integration-checks), [WindowControls (pass)](../docs/pr13.md#integration-checks) |
| experimental | [Search16 · Card 16A - Authorized local collection search](../docs/card16-search.md) | [R01-R12](../docs/spec.md), [R13-R16](../docs/spec.md#semantic-retrieval), [R17-R20](../docs/spec.md#second-corpus), [R70](../docs/build-plan.md#r70-ingest-roadmap), [R71](../docs/card14.md) | Editions16, SyntheticEditions16 | [CollectionControls (pass)](../docs/card16-search.md#synthetic-linux-results), [CollectionLinux (pass)](../docs/card16-search.md#synthetic-linux-results), [CollectionMiss (missed)](../docs/card16-search.md#earlier-failures) |

## Release gates

- [AxisBaseline](../docs/table-xy.md#reproduced-selection-failures) · **blocked** · AxisFirst
- [Cloud](../docs/cloud.md#cloud-a) · **blocked** · CI12, CloudA, PDF12, Prep12, Review12, Timing12
- [CorrectedCloud](../docs/cloud.md#corrected-engineering-acceptance) · **checked** · CorrectedA, CorrectedB, CorrectedCI, CorrectedPDF, CorrectedReview
- [CorrectionReview14](../docs/card14.md#independent-review-boundaries) · **blocked** · NativeMiss14, ReaderMiss14
- [Engineering](../docs/engineering.md#pr-11-merge) · **checked** · Local11, Review11
- [Handoff](../docs/research-index.md#independent-retrieval) · **blocked** · Blind6C, Blind6D
- [IndependentFormat16](../docs/card16-format-review.md#independent-review) · **pending** · FormatPeer16
- [IndexChecks](../docs/pr13.md#integration-checks) · **checked** · EditionSwitch, FusionChecks, NormalizedLoad
- [IngestChecks](../docs/pr13.md#integration-checks) · **checked** · OperatorChecks, PageControls, SkillChecks, WindowControls
- [InitialEditions16](../docs/card16-editions.md#earlier-results) · **blocked** · EditionMiss
- [InitialNative](../docs/pr13.md#r70-native-compatibility-correction) · **blocked** · InitialWindows
- [InitialReader14](../docs/card14a.md#r71-independent-review-correction) · **blocked** · InitialReview14A, Public14A
- [InitialSearch16](../docs/card16-search.md#earlier-failures) · **blocked** · CollectionMiss
- [InitialVolume16](../docs/card16-capacity.md#prior-gaps-retained) · **blocked** · VolumeMiss
- [IntegrationReview](../docs/pr13.md#candidate-review) · **checked** · Order13, Review13
- [Linux](../docs/card8a-paper.md#linux-replay) · **blocked** · LinuxDiscovery
- [Local](../docs/research-index.md#development-checkpoints) · **checked** · Ablation, Generated, PilotChecks, Proof, Public6D, StagecraftChecks, Valve
- [MatrixAcceptance](../docs/table-xy.md#acceptance-still-pending) · **pending** · MatrixIndependent
- [MatrixCollectionAttempt](../docs/table-collection.md#development-findings) · **blocked** · MatrixCollectionFirst
- [MatrixCombinedAttempt](../docs/table-collection.md#combined-regression) · **blocked** · MatrixCombinedMiss
- [MatrixSynthetic](../docs/table-xy.md#synthetic-results) · **checked** · AxisCorrection, MatrixCollectionLocal, MatrixCombinedLocal, MatrixLocal
- [NativeCorrection](../docs/pr13.md#candidate-review) · **checked** · CorrectedCLI
- [NativeReview14](../docs/card14.md#combined-windows-review) · **checked** · JoinedWindows14
- [Project](../docs/acceptance.md) · **blocked** · Lumen, OriginalPages, RelayHeld, RouteRecall, Separate6B
- [ReaderChecks14](../docs/card14a.md#public-correction-measurements) · **checked** · Correction14A, Guard14
- [ReaderReview14](../docs/card14.md#independent-review-boundaries) · **checked** · ReaderIndependent14
- [RegistryChecks14](../docs/card14b-grants.md) · **checked** · Activation14B, Ownership14B
- [RegistryReview14](../docs/card14.md#independent-review-boundaries) · **checked** · RegistryIndependent14
- [Review14](../docs/card14.md#combined-linux-review) · **checked** · Independent14, LinuxFocus14
- [Synthetic14](../docs/card14.md) · **checked** · JoinedRendition14, JoinedReplay14
- [SyntheticEditions16](../docs/card16-editions.md#synthetic-linux-results) · **checked** · EditionControls, EditionLinux, StreamLinux
- [SyntheticFormat16](../docs/card16-format-review.md#synthetic-evidence) · **checked** · FormatReplay16
- [SyntheticSearch16](../docs/card16-search.md#synthetic-linux-results) · **checked** · CollectionControls, CollectionLinux, LifecycleControls, VersionControls
- [SyntheticVolume16](../docs/card16-capacity.md#synthetic-evidence-log) · **checked** · VolumeLinux
- [Unadapted14](../docs/card14.md#initial-joined-result) · **blocked** · InitialMerge14
- [V7](../docs/card8a-paper.md#independent-engineering-review-and-final-native-replay) · **checked** · AssetChecks, NativeChecks, RegistryChecks

## Experiments and decisions

| Record | Status | Source | Check | Evidence |
| --- | --- | --- | --- | --- |
| [AliasReview](../docs/card8.md) | experimental | [Aliases](../neat/semantic.py) | [Pottery](../tools/evaluate8.py) | [Ablation (95b3d2c)](../docs/card8-acceptance.md#native-windows-completion) |
| [BoundedVolume](../docs/card16-capacity.md) | experimental | [VolumeStage](../tools/etl/volumes.py) | [VolumeSmoke](../tools/etl/volume_smoke.py) | [VolumeLinux (1dd2c27)](../docs/card16-capacity.md#synthetic-evidence-log) |
| [IndexedDelivery](../docs/card14.md) | experimental | [IndexedIntegration](../tools/indexed/integration.py) | [JoinedChecks14](../tools/indexed/test_integration.py) | [JoinedReplay14 (71e6b56)](../docs/card14.md) |
| [LocalCollectionSearch](../docs/card16-search.md) | experimental | [CollectionSearch](../tools/etl/collection_search.py) | [CollectionSmoke](../tools/etl/collection_smoke.py) | [CollectionLinux (ef3e75e)](../docs/card16-search.md#synthetic-linux-results) |
| [LocalEditionAccess](../docs/card16-editions.md) | experimental | [EditionReader](../tools/etl/edition_reader.py) | [EditionSmoke](../tools/etl/edition_smoke.py) | [EditionLinux (8405cae)](../docs/card16-editions.md#synthetic-linux-results) |
| [PageWorkers](../tools/etl/README.md) | experimental | [PageIngest](../tools/etl/pipeline.py) | [Shards](../tools/etl/test_pipeline.py) | [PageControls (c24c69a)](../docs/pr13.md#integration-checks) |
| [PixelReview](../docs/card8a.md) | experimental | [Regions](../tools/assets8a/preview.py) | [Paper](../tests/card8a_paper.py) | [NativeChecks (df796f4)](../docs/card8a-paper.md#independent-engineering-review-and-final-native-replay) |
| [PrintedRoutes](../docs/card7a.md) | experimental | [Expansion](../tools/select7a.py) | [Greenhouse](../tools/evaluate7a.py) | [RouteRecall (62505dd)](../docs/card7a-acceptance.md) |
| [ReceiptRouting](../docs/card16-format-review.md) | experimental | [FormatDisposition](../tools/etl/disposition.py) | [FormatChecks](../tools/etl/test_disposition.py) | [FormatReplay16 (aa10d57)](../docs/card16-format-review.md#synthetic-evidence) |
| [ScopedIndexes](../tools/etl/hybrid/README.md) | experimental | [NativeSearch](../tools/etl/hybrid/native.py) | [Coexisting](../tools/etl/hybrid/mixed.py) | [EditionSwitch (c24c69a)](../docs/pr13.md#integration-checks) |
| [WitnessSelection](../docs/card7b.md) | experimental | [OptIn](../neat/query.py) | [Museum](../tools/evaluate7b.py) | [Proof (785fc14)](../docs/card7b-acceptance.md#observations) |
| [FrozenRaster](../docs/cloud.md#synthetic-scan-decision) | experimental | [Originals](../neat/fixtures.py) | [Digests](../tests/pdf_checks.py) | [CorrectedPDF (bc9bfed)](../docs/cloud.md#windows-parity) |
| [GraphOptIn](../docs/pr13.md#reviewed-inputs) | experimental | [NativeSearch](../tools/etl/hybrid/native.py) | [RankControls](../tools/etl/hybrid/test_r70.py) | [FusionChecks (c24c69a)](../docs/pr13.md#integration-checks) |
| [HoldAdoption](../docs/pr13.md#candidate-review) | deferred | [PageIngest](../tools/etl/pipeline.py) | [Shards](../tools/etl/test_pipeline.py) | [Review13 (f05c0ec)](../docs/pr13.md#candidate-review) |
| [HoldAdoption14](../docs/card14.md) | deferred | [IndexedIntegration](../tools/indexed/integration.py) | [JoinedChecks14](../tools/indexed/test_integration.py) | [Independent14 (d7b53b2)](../docs/card14.md#synthetic-engineering-decision) |
| [HoldFormatUse](../docs/card16-format-review.md#operator-boundary) | deferred | [FormatDisposition](../tools/etl/disposition.py) | [FormatChecks](../tools/etl/test_disposition.py) | [FormatPeer16 (pending)](../docs/card16-format-review.md#independent-review) |
| [HoldHandoff](../docs/research-index.md#card-6d-results) | deferred | [Witness](../neat/evidence.py) | [Gate6D](../tools/check_card6d.py) | [Blind6D (c6c59cd)](../docs/research-index.md#card-6d-results) |
| [KeepDefault](../docs/card7b-acceptance.md) | implemented | [OptIn](../neat/query.py) | [Museum](../tools/evaluate7b.py) | [Proof (785fc14)](../docs/card7b-acceptance.md#observations) |
| [RepositoryTools](../docs/engineering.md#tooling-decision) | implemented | [Trace](../tools/engineering.py) | [Index](../tests/engineering_checks.py) | [Review11 (aaa32d2)](../docs/engineering.md#pr-11-merge) |
| [RequireReview](../docs/card8a-paper.md) | experimental | [Regions](../tools/assets8a/preview.py) | [Paper](../tests/card8a_paper.py) | [NativeChecks (df796f4)](../docs/card8a-paper.md#independent-engineering-review-and-final-native-replay) |
| [SyntheticUse14](../docs/card14.md#synthetic-engineering-decision) | implemented | [IndexedIntegration](../tools/indexed/integration.py) | [JoinedChecks14](../tools/indexed/test_integration.py) | [JoinedWindows14 (e9390b2)](../docs/card14.md#combined-windows-review) |
