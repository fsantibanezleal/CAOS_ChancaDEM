# data/, the data contracts and layout

This folder is governed by the data contracts of ADR-0057, written as schemas in `docs/contracts/schemas/` and listed in
`docs/contracts/catalog.md`. The pipeline reads three source tables, applies their ingestion contracts, and writes the
committed artifacts the web replays.

## Layout

| Path | What | Git |
|---|---|---|
| `raw/` | private or large source inputs | git-ignored (never committed) |
| `examples/params.csv` | the 17 circuit cases as operating points: the table contract 1 validates | committed |
| `examples/hp500-surveys.csv` | the ten measured HP500 surveys, Table A1 of Rocha et al. 2024 (CC BY 4.0) | committed |
| `examples/jaw-tests.csv` | 23 laboratory jaw tests with a varied feed: feed and product mass per class and specific energy, from Bortnowski, Ozdoba and Krol 2026 (CC BY 4.0). The energies are as the paper prints them; the electrical record of the same tests does not confirm their level (card 22), so they serve to compare methods and not as the energy of a jaw | committed |
| `examples/jaw-tests-tabpfn.json` | the stored predictions of a pretrained model the product does not run, for those tests | committed |
| `examples/history-match/` | the six analysed wave files of the history matching of the particle simulation (four calibration waves at 63/52 mm, two held-out waves), the only input of `derived/dem/history-match.json` (DM-050); the raw run records they were made from stay in the data root; `products.json` beside them holds the product size of every run and the measured one (DM-069), read by the technical report and by notebook 09-04 | committed |
| `examples/history-match-size-law/` | the six analysed wave files of the size-law study of the history matching (eight parameters, the seven and the size exponent of the fracture energy, on crushdem 0.11.0: four calibration waves at 63/52 mm, two held-out waves), the only input of `derived/dem/history-match-size-law.json` (DM-059); the raw run records stay in the data root; `products.json` as in the study above (DM-069); the replicate files, the two confirmation files, the runs of the confirmed point at the calibration feed (DM-071) and at half the time step (DM-072) of the study over seeds and `last-passages.json`, its stopped runs read to the last stroke that passed rock (DM-079), the input of `derived/dem/seed-replicates.json` (DM-070) | committed |
| `examples/drawn-chamber/` | the runs of the laboratory jaw in the chamber its paper draws, and the paper's replacement model in the chamber of two flat plates: `runs.json`, one compact row per stored run (DM-080), and `least-energy.json`, the energy that two breakage laws ask for with no machine (written by `manuscripts/comminution-studio/figures/measure_least_energy.py`); the only input of `derived/dem/drawn-chamber.json` (DM-081); the raw run records stay in the data root | committed |
| `derived/manifests/` | per-case `<case>.json` (contract 2) and the flat `index.json` inventory | committed |
| `derived/<case>/trace.json` | the replay artifact of each of the 27 cases | committed |
| `derived/hp500/` | `backbone.json` (the calibrated engine on each survey) and `loo.json` (CrusherCal, leave-one-survey-out) | committed |
| `derived/jaw-tests/study.json` | the hold-out study of the jaw tests: every method's predictions and choices, the comparison, the written rule and its outcome | committed |
| `derived/models/`, `derived/model-metrics.json` | the two released model slots (contracts and ONNX graphs) and their held-out evaluation | committed |
| `derived/readiness.json` | what is real in this build, row by row, computed from the catalog | committed |

## CONTRACT 1, ingestion (raw to pipeline), the bring-your-own-data gate

Defined in `data-pipeline/pipeline/io/contract.py` against `docs/contracts/schemas/params-record.schema.json`. A row of
`examples/params.csv` is **accepted** iff it satisfies the schema; **rejected** with a reason otherwise (never coerced);
a physically unusual row is **accepted and flagged** with the engine's own code, so the controls are baked and shown.

| Column | Unit | Bounds | Notes |
|---|---|---|---|
| `case_id` | n/a | `^[A-Z][A-Z0-9-]{1,15}$` | unique in the table |
| `machine` | n/a | `cone-sec`, `cone-tert`, `cone-short-head`, `gyratory`, `jaw` | selects the engine's per-machine constants |
| `css_mm` | mm | (0, 600] | closed-side setting |
| `throw_mm` | mm | [1, 100] | eccentric throw |
| `speed_rpm` | rev/min | [50, 1000] | eccentric or gyration speed |
| `feed_x63_mm` | mm | (0, 2000] | Rosin-Rammler characteristic size of the feed |
| `feed_m` | dimensionless | [0.3, 4] | Rosin-Rammler uniformity exponent |
| `ore_axb` | dimensionless | [10, 1000] | JKMRC drop-weight A times b; lower is harder |
| `ore_wi` | kWh/t | [2, 40] | Bond work index |

Flags (accepted rows): `pass_through` when `css_mm` is at or above the feed's 80 percent passing size; `css_ge_feed_top`
when it is at or above the 256 mm feed top size. The cases CP1 (160 mm) and CI1 (280 mm) are the controls that carry them.

The survey table has its own contract (`hp500-survey`, `data-pipeline/pipeline/hp500/surveys.py`): five numeric columns
(`survey`, `f80_mm`, `css_mm`, `feed_tph`, `power_kw`) with bounds, whole numbers 1 to n without a gap.

The jaw-test table has its own contract (`jaw-test`, `data-pipeline/pipeline/jawtests/tests.py`): the test's name and mixture,
eight feed masses in kg, eleven product masses in g and the specific energy in J/kg, each with bounds; a rejected row or an
absent published test leaves the study unbuilt, because its protocols need all of them.

Missing data: no params table, the registry's 17 cases are baked and readiness says `missing`; a rejected row drops its
case and readiness is `partial` with the case id; no survey table, the ten real cases and the five HP500 documents are not
baked and readiness says `missing` for their rows. The states are the table in `docs/contracts/catalog.md`.

## CONTRACT 2, artifact (pipeline to web)

Each bake writes a trace (`derived/<case>/trace.json`, `chancadem.trace/v1`) and a manifest
(`derived/manifests/<case>.json`, `chancadem.manifest/v1`) with the operating point, seed, engine and version, the trace
bytes and sha256, the measured lane and gate verdict, the flags as stable codes, the metrics, which model answered per slot,
the expected ranges and the case context; and `derived/manifests/index.json` (`chancadem.index/v1`) listing the cases and
the further files. `frontend/src/lib/contract.gen.ts` is generated from the schemas, so a drift fails the web build.

## CONTRACT 3, the units gate

Run inside the bake and again over the shipped artifacts by `scripts/check_artifacts.py` (`pipeline/core/unit_gate.py`): a
prediction must be finite and lie inside its observable's range widened by a full range on each side, where the range is
the measured values across the ten surveys for a real case's measured observables and the engine's declared physical
domain otherwise. It judges units, not accuracy. `scripts/check_unit_constants.py` is the author-time half: every float
literal of the engine declares the quantity it is measured in.

## Provenance and license

The 17 circuit cases are synthetic outputs of the canonical engine. The ten surveys are measured data from Rocha, Campos,
Silva and Tavares, "Fit-for-Purpose Model of HP500 Cone Crusher in Size Reduction of Itabirite Iron Ore", Minerals 2024,
14(9), 919, https://doi.org/10.3390/min14090919, licensed CC BY 4.0 (`ATTRIBUTION.md`). The jaw tests with a varied feed are
measured data from Bortnowski, Ozdoba and Krol, Energies 2026, 19(24), 6055, https://doi.org/10.3390/en19246055, data set
https://doi.org/10.5281/zenodo.21239431, licensed CC BY 4.0 (`ATTRIBUTION.md`). The derived artifacts are public.
