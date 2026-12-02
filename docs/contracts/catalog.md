# Contract catalog: ChancaDEM

Phase 2 of contract-first parallel delivery (ADR-0080; rule 11 sections 11 to 20 in CAOS_MANAGE). One row per
boundary and per model slot. Each schema file is the single source of its contract: the Python producers and
consumers validate against it in their tests, and the TypeScript types are generated from it
(`frontend/src/lib/contract.gen.ts`, from `docs/contracts/api.openapi.json`, whose components reference the schema
files). A change to a contract bumps its row's version and updates both sides in one pull request.

Checks: `python scripts/check_contracts.py docs/contracts/catalog.md --repo-root .` (every field, every path) and
`python scripts/check_skeleton.py docs/contracts/catalog.md` (exit 2 lists the rows still served by a provider;
allowed while a product is being built, never at a release). The readiness document
(`data/derived/readiness.json`) is computed from this file; editing the catalog makes it stale until
`python data-pipeline/run.py readiness` runs again (`scripts/check_readiness.py` fails meanwhile).

Versions and history: a contract's version moves with its schema, by semver (a removed or renamed field, a narrowed
type or a new required field is major; a new optional field is minor; a description or example change is patch), and
every version has a row in the History section below, whose `kind` is the semver step from the contract's previous row
(the first row is `initial`). `docs/contracts/versions.lock.json` holds each schema's version and digest (line endings
normalised to LF); `python scripts/check_contract_versions.py` fails when a schema changed under the same version, when
a version went down, when the lock is not current with the catalog, or when a row has no History entry for its current
version. After a deliberate bump and its History row, run `python scripts/check_contract_versions.py --update` and
commit the lock with the schema and both sides in one pull request.

The lock alone is trusted by that offline check, so a schema change with the lock edited by hand passes it. CI therefore
also runs `python scripts/check_contract_versions.py --base <ref>` (the push's `before` SHA, or `origin/develop`, on a
checkout with `fetch-depth: 0`; a ref it cannot resolve fails, it never passes silently). Against the schemas and the
catalog at that ref it fails when a schema changed and its version is not above the ref's, when the version goes down,
when a change that is breaking by the mechanical floor did not take a major step, and when a contract that had a schema
at the ref has none now without a `major` History row that records the removal. A contract with no row at the ref is a
first release. The mechanical floor is a minimal JSON Schema diff: a removed property, definition or enum value, a
property newly required, a changed const, a narrowed type, an added or tightened bound, pattern or format,
`additionalProperties` turned false or constrained, an added constraint on `items`, `not` or `$ref`, a removed `anyOf` or
`oneOf` alternative, an added `allOf` member, and for the OpenAPI file a removed path, operation, response or component.
It is the floor and not the judgement: a reviewer still decides the semantic breaks it cannot see (a changed meaning, a
unit, a default value), and a pull request that changes a contract states its step in the review.

The `documents` column (template 0.09.000) says which committed files a row's schema governs, so that
`scripts/check_documents.py` names no document and a product takes it verbatim. A cell is `-` (a contract with no committed
document, for example one only exchanged at run time) or one or more globs relative to the repository root, separated by `, `:
Python `pathlib` glob semantics (`*` within one path segment, `**` for any depth, so use it only where a depth varies); a glob
starting with `!` excludes what the row's other globs match (`data/derived/manifests/*.json, !data/derived/manifests/index.json`);
on a row whose schema file is the OpenAPI document each glob is written `path#ComponentName` and the files validate against
that component. The globs under `data/` and `models/` apply twice, at the repository root and in the provider tree
`docs/contracts/fixtures/`. The row's `example` cell is validated too when it is a file under `docs/contracts/examples/`. The
guard fails on a file two rows govern, on a JSON file under `data/derived` or `models` that no row covers (it would pass
unvalidated), and on a path outside the repository; `check_contracts.py` checks the cells. A glob that matches nothing is not an
error (`check_artifacts.py` and `check_readiness.py` judge absence), except that a row whose missing-data behavior begins
`missing:` and whose cell is one fixed path (the index) reports that path when it is absent.

## Contracts

| id | version | owner | schema file | example | documents | producer test | consumer test | missing-data behavior | provider | model io | swap test | status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| params-record | 1.0.1 | data-pipeline/pipeline/io/contract.py | docs/contracts/schemas/params-record.schema.json | docs/contracts/examples/params-record.json | - | tests/contracts/test_params_record.py::test_accepted_records_match_the_schema | tests/contracts/test_params_record.py::test_adversarial_schema_valid_records_are_accepted, tests/test_contract.py | partial: a rejected row is dropped with its reason and the bake goes on with the accepted rows; readiness lists the rejected case ids. missing: no source table; readiness says missing and the bake uses the registry's cases | fixture:docs/contracts/fixtures/data/examples/params.csv | - | tests/contracts/test_params_record.py::test_swap_fixture_and_example_sources | real |
| hp500-survey | 1.0.1 | data-pipeline/pipeline/hp500/surveys.py | docs/contracts/schemas/hp500-survey.schema.json | docs/contracts/examples/hp500-survey.json | - | tests/contracts/test_hp500.py::test_survey_table_validates | tests/contracts/test_hp500.py::test_adversarial_survey_rows_are_rejected_with_reasons | missing: data/examples/hp500-surveys.csv is absent; readiness says missing, the bake skips the ten real cases and the two HP500 documents, the selector lists no real survey and the survey views on Experiments and Benchmark say not available yet with the reason. partial: a rejected row is dropped with its reason, its case is not baked and readiness lists the survey number | fixture:docs/contracts/fixtures/data/examples/hp500-surveys.csv | - | tests/contracts/test_hp500.py::test_swap_fixture_and_published_tables | real |
| case-index | 2.0.0 | data-pipeline/pipeline/core/manifest.py | docs/contracts/schemas/case-index.schema.json | docs/contracts/fixtures/data/derived/manifests/index.json | data/derived/manifests/index.json | tests/contracts/test_documents.py::test_index_validates | frontend/src/lib/contract.test.ts | missing: the site build stops at copy-data (no site without an inventory), the API answers 503 missing, readiness says missing. stale: engine_version older than VERSION; readiness says stale with both versions and the views show it | fixture:docs/contracts/fixtures/data/derived/manifests/index.json | - | frontend/src/lib/contract.test.ts, tests/contracts/test_documents.py::test_fixture_tree_validates | real |
| case-manifest | 1.1.1 | data-pipeline/pipeline/core/manifest.py | docs/contracts/schemas/case-manifest.schema.json | docs/contracts/fixtures/data/derived/manifests/FX01.json | data/derived/manifests/*.json, !data/derived/manifests/index.json | tests/contracts/test_documents.py::test_manifests_validate | frontend/src/lib/contract.test.ts | partial: a manifest the index lists is absent; readiness lists its path, the case selector marks the case not available yet and the other cases work, the API answers 404 for it. stale: as case-index | fixture:docs/contracts/fixtures/data/derived/manifests/FX01.json | - | frontend/src/lib/contract.test.ts, tests/contracts/test_documents.py::test_fixture_tree_validates | real |
| trace | 1.0.3 | data-pipeline/pipeline/core/trace.py | docs/contracts/schemas/trace.schema.json | docs/contracts/fixtures/data/derived/FX01/trace.json | data/derived/*/trace.json | tests/contracts/test_documents.py::test_traces_validate | frontend/src/lib/contract.test.ts, frontend/src/engine/crusher.parity.test.ts | partial: an artifact a manifest names is absent; readiness lists its path and that case's replay views show not available yet with the reason (the live lane still runs from the manifest's params), the API answers 404 for it. stale: as case-index | fixture:docs/contracts/fixtures/data/derived/FX01/trace.json | - | frontend/src/lib/contract.test.ts, tests/contracts/test_documents.py::test_fixture_tree_validates | real |
| hp500-backbone | 1.0.1 | data-pipeline/pipeline/hp500/backbone.py | docs/contracts/schemas/hp500-backbone.schema.json | docs/contracts/fixtures/data/derived/hp500/backbone.json | data/derived/hp500/backbone.json | tests/contracts/test_hp500_validation.py::test_backbone_validates | frontend/src/lib/contract.test.ts | missing: the document is absent (no survey table, or the bake skipped it); readiness says missing and the survey views on Experiments and Benchmark say not available yet with the reason; the ten real cases still replay their own manifests. stale: engine_version older than VERSION; readiness says stale | fixture:docs/contracts/fixtures/data/derived/hp500/backbone.json | - | tests/contracts/test_documents.py::test_fixture_tree_validates | real |
| hp500-loo | 1.2.2 | data-pipeline/pipeline/hp500/loo.py | docs/contracts/schemas/hp500-loo.schema.json | docs/contracts/fixtures/data/derived/hp500/loo.json | data/derived/hp500/loo.json | tests/contracts/test_hp500_validation.py::test_loo_validates | frontend/src/lib/contract.test.ts | missing: the document is absent; readiness says missing, the real-survey gauges show the measured values without a predictive band and say why, and the Benchmark validation views say not available yet with the reason. stale: as hp500-backbone | fixture:docs/contracts/fixtures/data/derived/hp500/loo.json | - | tests/contracts/test_documents.py::test_fixture_tree_validates | real |
| hp500-crusherbayes | 1.0.1 | data-pipeline/pipeline/hp500/crusherbayes.py | docs/contracts/schemas/hp500-crusherbayes.schema.json | docs/contracts/fixtures/data/derived/hp500/crusherbayes.json | data/derived/hp500/crusherbayes.json | tests/contracts/test_hp500_crusherbayes.py::test_crusherbayes_validates | tests/contracts/test_hp500_crusherbayes.py::test_the_consumer_reads_the_committed_document | missing: the document is absent (no survey table, or the bake skipped it); readiness says missing and the validation views that would show CrusherBayes say not available yet with the reason, never a number from an older bake; every other document and view is unaffected. stale: engine_version older than VERSION; readiness says stale | fixture:docs/contracts/fixtures/data/derived/hp500/crusherbayes.json | - | tests/contracts/test_documents.py::test_fixture_tree_validates | real |
| hp500-comparison | 1.0.1 | data-pipeline/pipeline/hp500/comparison.py | docs/contracts/schemas/hp500-comparison.schema.json | docs/contracts/fixtures/data/derived/hp500/comparison.json | data/derived/hp500/comparison.json | tests/contracts/test_hp500_comparison.py::test_comparison_validates | frontend/src/lib/contract.test.ts, frontend/src/views/compare.test.tsx | missing: the document is absent (no LOO document, or the bake skipped it); readiness says missing, the comparison's delta callout and the story's certainty sentence say not available yet with the reason, never a number from an older bake, and the rest of the comparison view works from hp500-loo. partial input: with hp500-crusherbayes absent the document carries the CrusherCal methods only and says so in crusherbayes.note. stale: engine_version older than VERSION; readiness says stale | fixture:docs/contracts/fixtures/data/derived/hp500/comparison.json | - | tests/contracts/test_documents.py::test_fixture_tree_validates | real |
| surrogate-model | 1.0.1 | data-pipeline/pipeline/stages/train.py | docs/contracts/schemas/surrogate-model.schema.json | docs/contracts/examples/surrogate-model.json | data/derived/models/surrogate.json, data/derived/models/surrogate.onnx, data/derived/models/surrogate.int8.onnx | tests/contracts/test_models.py::test_surrogate_bundle_validates | tests/contracts/test_models.py::test_onnx_graphs_match_their_contract, frontend/src/lib/ort.test.ts | training: the contract or a graph is absent, fails its schema or its sha256; readiness says training with provenance baseline, the what-if view answers with the engine itself (labelled: the baseline answers) and the Benchmark labels the metrics with the model that answered | baseline:data-pipeline/pipeline/model/crusher/engine.py | in: x float32 [1, 11]: the machine one-hot in machine_order (cone-sec, cone-tert, jaw, cone-short-head, gyratory), then css_mm, throw_mm, speed_rpm, feed_x63_mm, feed_m, ore_axb standardised by in_mean and in_std; out: y float32 [1, 10]: p80_mm, p50_mm, p20_mm, pass_1, pass_4, pass_8, pass_16, pass_32, throughput_tph, power_kw, standardised, then 10 to the power where out_log; trained on an LHS sweep of the engine inside the bounds its training block records (training.input_ranges, per machine and input); it answers only an operating point that is not calibrated and lies inside those ranges, otherwise the engine answers, labelled calibrated_case or outside_training_range; monotone in css_mm for P80 (model-metrics) | tests/contracts/test_models.py::test_adversarial_swap_engine_baseline_and_surrogate | real |
| anomaly-model | 1.0.1 | data-pipeline/pipeline/stages/train.py | docs/contracts/schemas/anomaly-model.schema.json | docs/contracts/examples/anomaly-model.json | data/derived/models/psd-ae.json, data/derived/models/psd-ae.onnx | tests/contracts/test_models.py::test_anomaly_bundle_validates | tests/contracts/test_models.py::test_onnx_graphs_match_their_contract, frontend/src/lib/ort.test.ts | training: the contract or the graph is absent, fails its schema or its sha256; readiness says training with provenance baseline and the anomaly view answers with the envelope gate (labelled: the baseline answers) | baseline:data-pipeline/pipeline/model/crusher/envelope.py | in: x float32 [1, 14]: the features of feature_order from an engine result, standardised by mean and std; out: xr float32 [1, 14], the reconstruction; score = mean squared error over the 14 values, anomalous above threshold_p99; scores only an operating point that is not calibrated and lies inside training.input_ranges, otherwise the envelope gate answers, labelled calibrated_case or outside_training_range | tests/contracts/test_models.py::test_adversarial_swap_envelope_baseline_and_autoencoder | real |
| model-metrics | 1.0.1 | data-pipeline/pipeline/stages/evaluate.py | docs/contracts/schemas/model-metrics.schema.json | docs/contracts/fixtures/data/derived/model-metrics.json | data/derived/model-metrics.json | tests/contracts/test_models.py::test_metrics_validate | frontend/src/lib/contract.test.ts | missing: the document is absent; readiness says missing and the Benchmark model views say not available yet with the reason, never a number from an older bake. stale: engine_version older than VERSION; readiness says stale | fixture:docs/contracts/fixtures/data/derived/model-metrics.json | - | tests/contracts/test_documents.py::test_fixture_tree_validates | real |
| dem-run | 2.0.0 | data-pipeline/pipeline/stages/dem.py | docs/contracts/schemas/dem-run.schema.json | docs/contracts/fixtures/data/derived/dem/jaw-lab.json | data/derived/dem/jaw-lab.json | tests/contracts/test_dem_run.py::test_dem_run_validates | frontend/src/lib/contract.test.ts | partial: the document's `state` is `partial` (a run of either case did not complete: the package's overlap error after its ladder, a stall, the stroke limit); readiness counts the runs over the six of the two cases at the three points and names the incomplete ones `<package settings>/<point id>`, the document records each such run as the package left it with no window statistic and every verdict that needs one `not compared` (basis `run_incomplete`). stale: engine_version older than VERSION; readiness says stale. missing: the document is absent (the particle simulation was not baked in this build); readiness says missing and the particle view says not available yet with the reason, never a number from an older bake; every other document and view is unaffected | fixture:docs/contracts/fixtures/data/derived/dem/jaw-lab.json | - | tests/contracts/test_documents.py::test_fixture_tree_validates | real |
| readiness | 1.0.1 | data-pipeline/pipeline/core/readiness.py | docs/contracts/schemas/readiness.schema.json | docs/contracts/fixtures/data/derived/readiness.json | data/derived/readiness.json | tests/contracts/test_readiness.py::test_committed_readiness_is_current | frontend/src/readiness/readiness.test.ts | missing: the site build stops at copy-data; if the document cannot be loaded at run time the views keep working and each says readiness unknown; the API answers 503 missing | fixture:docs/contracts/fixtures/data/derived/readiness.json | - | frontend/src/readiness/readiness.test.ts | real |
| api | 1.0.1 | app/ | docs/contracts/api.openapi.json | docs/contracts/examples/api-unavailable.json | docs/contracts/examples/api-unavailable.json#UnavailableBody | tests/contracts/test_api.py::test_responses_match_the_openapi_document | frontend/src/lib/api.contract.test.ts | missing: a document the route serves is absent, the API answers 503 with state missing and the reason (never an empty body); an unknown case or artifact is 404. The static readiness says missing for this row while the API lane is dormant; /api/readiness says available | fixture:docs/contracts/fixtures/data/derived | - | tests/contracts/test_api.py::test_swap_fixture_tree_and_bake | real |

## Missing-data states

One vocabulary for every row (ADR-0080 decision 3). `data-pipeline/pipeline/core/readiness.py` computes each row's
state from this catalog and the repository; the frontend and the API show it. Rules, applied in this order, first
match wins:

| Row kind | Condition | state | provenance | reason en | reason es |
|---|---|---|---|---|---|
| any | the catalog `status` is `active` | `provider` | the provider kind | Served by its provider ({provider}); the real producer is not built yet. | Lo sirve su proveedor ({provider}); el productor real aún no está construido. |
| case-index, case-manifest, trace | `data/derived/manifests/index.json` is absent | `missing` | null | The pipeline has not baked this build. | El pipeline no ha generado esta versión. |
| case-manifest | a manifest the index lists is absent | `partial` | `real` | {n} of {total} manifests are absent. | Faltan {n} de {total} manifiestos. |
| trace | an artifact a present manifest names is absent | `partial` | `real` | {n} of {total} artifacts are absent. | Faltan {n} de {total} artefactos. |
| case-index, case-manifest, trace | the index `engine_version` differs from `VERSION` | `stale` | `real` | Baked by {engine_version}; the product is {version}. | Generado por {engine_version}; el producto es {version}. |
| params-record | `data/examples/params.csv` is absent | `missing` | null | No source table; the bake uses the registry's cases. | No hay tabla de origen; la generación usa los casos del registro. |
| params-record | contract 1 rejects some rows | `partial` | `real` | {n} of {total} rows rejected by contract 1. | {n} de {total} filas rechazadas por el contrato 1. |
| hp500-survey | `data/examples/hp500-surveys.csv` is absent | `missing` | null | No survey table; the real HP500 cases are not baked. | No hay tabla de mediciones; los casos reales HP500 no se generan. |
| hp500-survey | the survey contract rejects some rows | `partial` | `real` | {n} of {total} surveys rejected by the survey contract. | {n} de {total} mediciones rechazadas por el contrato de mediciones. |
| hp500-backbone, hp500-loo, hp500-crusherbayes, hp500-comparison | the document is absent | `missing` | null | The HP500 validation was not baked in this build. | La validación HP500 no se generó en esta versión. |
| dem-run | the document `data/derived/dem/jaw-lab.json` is absent | `missing` | null | The particle simulation was not baked in this build. | La simulación de partículas no se generó en esta versión. |
| hp500-backbone, hp500-loo, hp500-crusherbayes, hp500-comparison, model-metrics, dem-run | the document's `engine_version` differs from `VERSION` | `stale` | `real` | Baked by {engine_version}; the product is {version}. | Generado por {engine_version}; el producto es {version}. |
| dem-run | the document's `state` is `partial` (a run of either case did not complete) | `partial` | `real` | {n} of {total} particle runs (two cases at three points) did not complete. | Hay {n} de {total} corridas de partículas (dos casos en tres puntos) sin completar. |
| surrogate-model | `data/derived/models/surrogate.json` or a graph it names is absent, fails its schema or its sha256 | `training` | `baseline` | No released surrogate; the engine itself answers. | No hay un sustituto publicado; responde el propio motor. |
| anomaly-model | `data/derived/models/psd-ae.json` or its graph is absent, fails its schema or its sha256 | `training` | `baseline` | No released autoencoder; the envelope gate answers. | No hay un autocodificador publicado; responde la compuerta de envolvente. |
| model-metrics | the document is absent | `missing` | null | The models were not evaluated in this build. | Los modelos no se evaluaron en esta versión. |
| api | always, in the static document | `missing` | null | The API lane is dormant; the site reads the committed documents. | La API está inactiva; el sitio lee los documentos versionados. |
| any | otherwise | `available` | `real` | null | null |

The `status` column holds `real` or `active` only, in lower case; any other value fails the readiness computation (and so
`scripts/check_readiness.py`), because a status the rules do not know would be published as real. `{provider}` is
the row's provider cell (`kind:path`); `{n}`, `{total}`, `{engine_version}` and `{version}` are
filled from the repository. `missing` is a list of strings, non-empty exactly when the state is `partial`: the
absent paths relative to `data/derived/` (manifests, artifacts), the rejected case ids (params-record) or the rejected
survey numbers (hp500-survey) or the incomplete runs (dem-run, each `<package settings>/<point id>`, for example `single_particle/31.5-26.5`), sorted.
`/api/readiness` returns the committed document with the `api` row set to status `real`, state `available`, provenance `real`, reason
null. What each surface does:

| state | the frontend shows | the API answers |
|---|---|---|
| `available` | the result | 200 |
| `partial` | the result for what exists; each absent case or artifact says not available yet | 200 for what exists, 404 for the absent paths |
| `stale` | the result and a note with the version that baked it | 200 |
| `provider` | the result and a note naming the provider kind | 200 |
| `training` | the result and a note naming the model that answered (the engine or the envelope gate, the slot's baseline) | 200 |
| `missing` | an explicit not available yet with the reason, never an empty chart | 503 with `{"detail": {"state": "missing", "reason": {...}}}` |

A `partial` bake builds: `frontend/scripts/copy-data.mjs` and `scripts/check_artifacts.py` accept an absent
manifest or artifact only when the readiness document lists it in the `missing` of a `partial` row (and the
readiness is current, `scripts/check_readiness.py`); any other absent file stops them.

## Providers

- `docs/contracts/fixtures/data/derived/`: a provider tree in the layout of `data/derived/`: two cases, `FX01` (a synthetic
  secondary cone at the operating point of case S01) and `FX02` (a real case at HP500 survey 1), their manifests and traces,
  the index, the four HP500 documents, the particle document with its three replay files, the model contracts with their graphs, the model
  metrics and a readiness document that
  says `provider` for every row but `api`, which is dormant and so `missing`. The frontend builds on it with
  `CAOS_DATA_ROOT=docs/contracts/fixtures/data/derived` (a walking skeleton before any bake), the API serves it with
  `DATA_DIR=docs/contracts/fixtures/data/derived`, and the contract tests run against it and against `data/derived/` with the
  same assertions (the swap tests). Its numbers come from the canonical engine (`pipeline.model.crusher`), so they are
  correct for their points; it is still scaffolding, labelled as a provider on every surface.
- `docs/contracts/fixtures/data/examples/params.csv` and `hp500-surveys.csv`: two-row source tables for contract 1 and the
  survey contract.
- `data-pipeline/pipeline/model/crusher/engine.py`: the surrogate slot's baseline, the engine itself, which answers every
  query exactly at its own cost.
- `data-pipeline/pipeline/model/crusher/envelope.py`: the anomaly slot's baseline, the envelope gate, a rule check on the
  physical and calibrated envelope.

A provider is scaffolding: labelled on every surface by the readiness document, never counted as done for the unit
that owes the real producer.

## History

One row per version of every contract, newest last within a contract. `kind` is initial, major, minor or patch, per
the rules above. The contracts of ChancaDEM start at 1.0.0 on its re-instantiation on template 0.11.002 (release
0.10.000); the shapes the product shipped before (`chancadem.manifest/v2` and the trace of 0.06.000, the scaler files) are
not reconstructed.

| contract | version | date | change | kind |
|---|---|---|---|---|
| params-record | 1.0.0 | 2026-10-26 | the crusher operating point: machine, closed-side setting, throw, speed, Rosin-Rammler feed, ore A times b and work index, with the bounds of contract 1 | initial |
| params-record | 1.0.1 | 2026-11-11 | a description with its unit on every field of the schema, down to the leaves, so the technical report's appendix lists each field's meaning and unit; no field, type, bound or requirement changed | patch |
| hp500-survey | 1.0.0 | 2026-10-26 | one measured HP500 survey (Table A1 of Rocha et al. 2024): f80, closed-side setting, feed rate, power | initial |
| hp500-survey | 1.0.1 | 2026-11-11 | a description with its unit on every field of the schema, down to the leaves, so the technical report's appendix lists each field's meaning and unit; no field, type, bound or requirement changed | patch |
| case-index | 1.0.0 | 2026-10-26 | the index of cases with bilingual titles, categories, the real or synthetic flag, the default case and the further files the site serves (`chancadem.index/v1`) | initial |
| case-index | 1.0.1 | 2026-11-11 | a description with its unit on every field of the schema, down to the leaves, so the technical report's appendix lists each field's meaning and unit; no field, type, bound or requirement changed | patch |
| case-index | 2.0.0 | 2026-11-24 | the `files` pattern admits `.bin` beside `.json` and `.onnx`, so the index can list the replay files of the particle simulation (`dem/jaw-lab-<point>.frames.bin`) that the site copies. No path accepted before is refused, but a document may now name a path that a consumer validating against 1.0 refuses, and a changed pattern is a breaking change by the floor of `scripts/check_contract_versions.py`: a major step (the step was first recorded as minor on the release branch and corrected before the release) | major |
| case-manifest | 1.0.0 | 2026-10-26 | the per-case manifest with the operating point, the measured survey of a real case, the measured lane gate, metrics, expected ranges and the case context (`chancadem.manifest/v1`) | initial |
| case-manifest | 1.1.0 | 2026-10-27 | two flag codes in the `flags` enum, `css_below_vendor_minimum` and `reduction_ratio_above_typical`: sourced warnings (never invalid) for a setting below the vendor minimum and a reduction ratio above the typical ceiling of one stage | minor |
| case-manifest | 1.1.1 | 2026-11-11 | a description with its unit on every field of the schema, down to the leaves, so the technical report's appendix lists each field's meaning and unit; no field, type, bound or requirement changed | patch |
| trace | 1.0.0 | 2026-10-26 | the per-case replay: the gradations on the sieve grid, the classification curve, the result scalars, the speed and setting sweeps (`chancadem.trace/v1`) | initial |
| trace | 1.0.1 | 2026-11-06 | the description of `appearance_t10` states it as the fraction of the progeny passing one tenth of the parent size, in [0, 0.44], not a percent; no field, type or bound changed | patch |
| trace | 1.0.2 | 2026-11-11 | a description with its unit on every field of the schema, down to the leaves, so the technical report's appendix lists each field's meaning and unit; no field, type, bound or requirement changed | patch |
| trace | 1.0.3 | 2026-11-14 | the description of `summary.regime` names the values the engine assigns (choke, pass-through, invalid) and says that the enum's trickle is never assigned; no field, type, bound, enum value or requirement changed | patch |
| hp500-backbone | 1.0.0 | 2026-10-26 | the calibrated engine on each HP500 survey (`chancadem.hp500.backbone/v1`) | initial |
| hp500-backbone | 1.0.1 | 2026-11-11 | a description with its unit on every field of the schema, down to the leaves, so the technical report's appendix lists each field's meaning and unit; no field, type, bound or requirement changed | patch |
| hp500-loo | 1.0.0 | 2026-10-26 | CrusherCal, the leave-one-survey-out validation with its controls and predictive bands (`chancadem.hp500.loo/v1`) | initial |
| hp500-loo | 1.1.0 | 2026-10-27 | the nested out-of-sample coverage of the 80 percent band beside the in-sample one: `nested_coverage`, `nested_covered`, `nested_sigma` and `nested_note` in each strict `uq` block, all optional; every existing field unchanged | minor |
| hp500-loo | 1.2.0 | 2026-10-30 | three models of the same folds, all optional fields: `B_lin` (the setting-only least-squares line on CSS, throughput and power), `Morrell` and `Morrell_noload` (Morrell's size-specific crusher energy, power only, M_ic and the no-load power fitted per fold), their `pred` lists, `morrell_fit` per block and `config.morrell`; every existing field unchanged | minor |
| hp500-loo | 1.2.1 | 2026-11-11 | a description with its unit on every field of the schema, down to the leaves, so the technical report's appendix lists each field's meaning and unit; no field, type, bound or requirement changed | patch |
| hp500-loo | 1.2.2 | 2026-11-14 | descriptions only: `tph_parity` is the engine at its shipped constants (the base-case capacity of 647 t/h of a Bruno simulation, nothing fitted to the surveys), not an in-sample figure, which is the leaky block; each row of `power_parity` says what was fitted where; `scores.rmse` is in the unit of the target it scores; no field, type, bound or requirement changed | patch |
| hp500-crusherbayes | 1.0.0 | 2026-10-30 | CrusherBayes, the Bayesian calibration of the engine's fitted scalars with a structural discrepancy, held out on the ten surveys: priors with sources, the convergence diagnostic of every posterior, the predictive mean and 80 percent interval per survey, the scores beside B-lin, M0 and M2, the contraction table and the kill-criterion verdict (`chancadem.hp500.crusherbayes/v1`) | initial |
| hp500-crusherbayes | 1.0.1 | 2026-11-11 | a description with its unit on every field of the schema, down to the leaves, so the technical report's appendix lists each field's meaning and unit; no field, type, bound or requirement changed | patch |
| hp500-comparison | 1.0.0 | 2026-11-08 | the paired comparison of the held-out methods per measured target (`chancadem.hp500.comparison/v1`): every method's document MAPE and ten held-out absolute percent errors, the recommended method and the runner-up, and every method's paired difference against the recommended one with its 95 percent percentile bootstrap interval (the CrusherBayes manuscript's resampling), its wins and p_better; CrusherBayes only when its document is present | initial |
| hp500-comparison | 1.0.1 | 2026-11-11 | a description with its unit on every field of the schema, down to the leaves, so the technical report's appendix lists each field's meaning and unit; no field, type, bound or requirement changed | patch |
| surrogate-model | 1.0.0 | 2026-10-26 | the surrogate MLP slot: its inference contract and ONNX graphs, the engine as its baseline (`chancadem.surrogate/v1`) | initial |
| surrogate-model | 1.0.1 | 2026-11-11 | a description with its unit on every field of the schema, down to the leaves, so the technical report's appendix lists each field's meaning and unit; no field, type, bound or requirement changed | patch |
| anomaly-model | 1.0.0 | 2026-10-26 | the denoising autoencoder slot: its inference contract and ONNX graph, the envelope gate as its baseline (`chancadem.anomaly/v1`) | initial |
| anomaly-model | 1.0.1 | 2026-11-11 | a description with its unit on every field of the schema, down to the leaves, so the technical report's appendix lists each field's meaning and unit; no field, type, bound or requirement changed | patch |
| model-metrics | 1.0.0 | 2026-10-26 | the held-out evaluation of the two model slots (`chancadem.model-metrics/v1`) | initial |
| model-metrics | 1.0.1 | 2026-11-11 | a description with its unit on every field of the schema, down to the leaves, so the technical report's appendix lists each field's meaning and unit; no field, type, bound or requirement changed | patch |
| dem-run | 1.0.0 | 2026-11-21 | the discrete element method on the laboratory jaw crusher at three operating points: the measurement, the particle simulation of the pinned package crushdem and the prediction of the population balance with a laboratory preset, nine verdicts per point against bands set before the runs, and one replay file of particle frames per point (`chancadem.dem.run/v1`) | initial |
| dem-run | 1.1.0 | 2026-11-21 | each point gains `paper_simulation`: the net power and the throughput of the source paper's own simulation as far as the package holds a reading of them (the 63/52 mm feed: the net power of the paper's text and a by-eye reading of the throughput curve of its Fig. 14a; the paper draws both curves through the three feeds and the other two are not read), each with its source, and null elsewhere; context for the reader that no verdict uses, added so that the result of this product's particle simulation is read beside what the published study reports for its own; a new required field, no field removed or renamed | minor |
| dem-run | 1.1.1 | 2026-11-21 | the descriptions of `paper_simulation` and of its two values say what the block holds: a reading the package keeps of the paper's own simulation (the paper draws its simulated throughput and power as curves over the feed size and gives one net power in its text), null where the package holds none, where they said "where the paper states it"; no field, type or value changes | patch |
| dem-run | 2.0.0 | 2026-11-29 | the two named settings of the package and the model, the limits and the held-out quantities written into the document (`chancadem.dem.run/v2`): the new required keys `model` (the product's case as the package returns it: contact, retained fraction, failure overlap, throw, open side, nip angle, time step and service interval), `second_case` (the same model for the second case, the one observation of the jaw it reads, what it takes from it and which quantities are held out), `limits` (the five things the comparison cannot settle, each coded with its source), a `second_case` block of the simulation per point, a fourth verdict group `second_case_vs_measured` and `held_out` on every verdict, five counters of the two breakage rules in `breakage`, and `incomplete` now names runs as `<package settings>/<point id>`; a new required field and a changed meaning, so a major step | major |
| readiness | 1.0.0 | 2026-10-26 | what is real in a build, row by row, in one of six declared states (`chancadem.readiness/v1`) | initial |
| readiness | 1.0.1 | 2026-11-11 | a description with its unit on every field of the schema, down to the leaves, so the technical report's appendix lists each field's meaning and unit; no field, type, bound or requirement changed | patch |
| api | 1.0.0 | 2026-10-26 | the dormant read-only API, GET only, 503 with the declared state when a document is absent | initial |
| api | 1.0.1 | 2026-10-27 | the artifact route's description names a ChancaDEM case path; no field, type or response changed | patch |
