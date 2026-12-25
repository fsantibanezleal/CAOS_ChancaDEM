# ChancaDEM

https://chancadem.fasl-work.com

[![CI](https://img.shields.io/github/actions/workflow/status/fsantibanezleal/CAOS_ChancaDEM/ci.yml?branch=main&label=CI)](https://github.com/fsantibanezleal/CAOS_ChancaDEM/actions)
[![License](https://img.shields.io/github/license/fsantibanezleal/CAOS_ChancaDEM)](LICENSE)
[![Version](https://img.shields.io/github/v/tag/fsantibanezleal/CAOS_ChancaDEM?label=version&sort=semver)](https://github.com/fsantibanezleal/CAOS_ChancaDEM/tags)
[![Live](https://img.shields.io/badge/site-live-2ea44f)](https://chancadem.fasl-work.com)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.21518356.svg)](https://doi.org/10.5281/zenodo.21518356)

A crusher-comminution studio: set the machine, the closed-side setting and the feed, and read the product size, the
throughput and the power. The core is a Whiten population balance with Andersen classification, a JKMRC t10 and Austin
appearance breakage, an Evertsson capacity and a Bond power, calibrated to ten measured surveys of an industrial HP500 cone
crusher and validated out of sample, with two released learned models (a surrogate and an autoencoder) beside it. It runs
in the reader's browser; the committed artifacts are baked offline by a seeded pipeline.

*Un estudio de chancado: ajuste la máquina, la abertura de descarga y la alimentación, y lea el tamaño del producto, la capacidad y la potencia. El núcleo es un balance poblacional de Whiten con clasificación de Andersen, quiebre t10 de JKMRC y aparición de Austin, capacidad de Evertsson y potencia de Bond, calibrado con diez muestreos medidos de un chancador de cono HP500 industrial y validado fuera de la muestra, con dos modelos aprendidos publicados (un sustituto y un autoencoder) a su lado.*

## Areas

The repository by area: its folder, whether the area is active or dormant, and what it holds.

| Area | Folder | Status | What it holds |
|---|---|---|---|
| Web | [`frontend/`](frontend/) | active | The workbench (`/app`) and the five documentation routes, Introduction, Methodology, Implementation, Experiments and Benchmark, on the shared shell `@fasl-work/caos-app-shell` 0.26.8, with the engine ported to TypeScript and onnxruntime-web for the learned models. Build and test: `cd frontend && npm ci && npm run build && npm test && npm run gate`. |
| API | [`app/`](app/) | dormant: this solution does not require it at the moment | A FastAPI layer that would serve the committed documents read-only (`/api/cases`, `/api/artifacts/{path}`, `/health`). Activation is [guide 04](docs/guides/04_run-the-api.md). |
| Core pipelines | [`data-pipeline/`](data-pipeline/) | active | The canonical Python crusher engine (`pipeline/model/crusher/`), the oracles, the HP500 lane with CrusherCal, CrusherBayes and their paired comparison (`pipeline/hp500/`), the laboratory-jaw module (`pipeline/model/crusher/labjaw.py`), the study of the open jaw tests (`pipeline/jawtests/`), the particle simulation (`pipeline/dem/`), the model bundles and the stages (`preprocess`, `train`, `evaluate`, `export`, `infer`, `dem`). Bake: `./scripts/precompute.sh`, about 23 min, nearly all of it the sampler of CrusherBayes; the study of the jaw tests alone, `python data-pipeline/run.py jaw-tests`, three to four minutes; the particle simulation of the laboratory jaw, `python data-pipeline/run.py dem`, takes hours and is a release operation that never runs in CI, and so does the history matching of its settings, `python data-pipeline/run.py history-match`. See [data-pipeline/README.md](data-pipeline/README.md). |
| Packages | (PyPI) [numpy](https://pypi.org/project/numpy/) | active: consumes published libraries, publishes none | No package of its own: the methods live in the pipeline folder. It consumes [crushdem 0.11.0](https://pypi.org/project/crushdem/0.11.0/) ([repository](https://github.com/fsantibanezleal/CAOS_CrushDEM)), the published particle engine of the discrete element method, [numpy 2.4.6](https://pypi.org/project/numpy/) ([repository](https://github.com/numpy/numpy)), and for the learned models [torch 2.15.0](https://pypi.org/project/torch/) ([repository](https://github.com/pytorch/pytorch)), [onnx 1.23.2](https://pypi.org/project/onnx/) ([repository](https://github.com/onnx/onnx)) and [onnxruntime 1.32.0](https://pypi.org/project/onnxruntime/) ([repository](https://github.com/microsoft/onnxruntime)); the notebooks and the contract checks add [jsonschema 4.26.0](https://pypi.org/project/jsonschema/) ([repository](https://github.com/python-jsonschema/jsonschema)). |
| Notebooks | [`notebooks/`](notebooks/) | active | Notebooks in English and Spanish, by topic and from level 1 to level 4, executed on the committed data through the pipeline: the first run and the 27 cases, size distributions, breakage and classification, capacity and power, the ten real surveys, CrusherCal (the held-out validation), the learned models, CrusherBayes and the discrete element method with its history matching. Run: `./scripts/setup.sh --notebooks`, then `python scripts/run_notebooks.py`. See [notebooks/README.md](notebooks/README.md) and [guide 08](docs/guides/08_notebooks.md). |
| Data | [`data/`](data/) | active | The 17 authored circuit cases, the ten HP500 surveys (Table A1 of Rocha et al. 2024, https://doi.org/10.3390/min14090919, licence CC BY 4.0) and 23 laboratory jaw tests with a varied feed (Bortnowski, Ozdoba and Krol 2026, https://doi.org/10.3390/en19246055, licence CC BY 4.0), the committed derived artifacts (manifests, traces, the documents of the ten surveys, the two models, the particle-simulation document `data/derived/dem/jaw-lab.json` with its replay files, and the two documents of its history matching) and the sources with their licence classes. See [data/README.md](data/README.md). |
| Contracts | [`docs/contracts/`](docs/contracts/) | active | The contract catalog, one row per boundary and per model slot (among them `dem-run`, the particle simulation of the laboratory jaw beside the measurement and the population balance), and the JSON schemas that the pipeline and the web are both held to. See [catalog.md](docs/contracts/catalog.md). |
| Documentation | [`docs/`](docs/) | active | The SDD ([docs/design/SDD.md](docs/design/SDD.md)), the [guides](docs/guides.md), the case pages, the framework cards and the architecture diagrams. |
| Tests and gates | [`tests/`](tests/), [`scripts/`](scripts/) | active | `python -m pytest` for the pipeline, `npm test` for the web, and the guards `scripts/check_*.py` (artifacts, contracts, notebooks, README areas, SDD, content standards). See [scripts/README.md](scripts/README.md). |
| Deploy | [`deploy/`](deploy/) | active: deployed to GitHub Pages | A static site on GitHub Pages at https://chancadem.fasl-work.com, built once by CI on `main` and deployed by `deploy-pages.yml` in the same run; never credentials. See [deploy/pages.md](deploy/pages.md). |

## Records on Zenodo

The app has four records, each under a concept DOI that always resolves to its latest version:

| Record | What it is | Concept DOI |
|---|---|---|
| The repository | the software itself, archived from GitHub; each release is a version of this one record | [10.5281/zenodo.23686602](https://doi.org/10.5281/zenodo.23686602) |
| The technical report | ChancaDEM: A Crusher-Comminution Studio, a Held-Out Evaluation of Cone-Crusher Models on Ten Industrial Surveys, and a Comparison of a Particle Simulation and a Population Balance with Laboratory Jaw Measurements, the app and its content, in [`manuscripts/comminution-studio/`](manuscripts/comminution-studio/) | [10.5281/zenodo.21518356](https://doi.org/10.5281/zenodo.21518356) |
| The CrusherBayes manuscript | What Ten Industrial Surveys Identify in a Cone-Crusher Population Balance Model: Bayesian Calibration with Structural Discrepancy Narrows the Engine's Power Band but Gives No Accuracy Gain over a Setting-Only Line, the results of CrusherBayes, in [`manuscripts/crusherbayes/`](manuscripts/crusherbayes/) | [10.5281/zenodo.23843809](https://doi.org/10.5281/zenodo.23843809) |
| The theory manuscript | Shrinkage That Fades and Curvature That Persists: Exact Prediction Risk, an Identifiability Ceiling and a Virtual-Plant Study of a Bayesian Cone-Crusher Calibration, the theory of CrusherBayes and its study on virtual plants, in [`manuscripts/crusherbayes-theory/`](manuscripts/crusherbayes-theory/) | [10.5281/zenodo.24395171](https://doi.org/10.5281/zenodo.24395171) |

## Run it

```bash
./scripts/setup.sh                      # the pipeline environment (.venv-pipeline); setup.ps1 on Windows
./scripts/precompute.sh                 # the canonical bake into data/derived (a release operation)
.venv-pipeline/bin/python -m pytest     # the pipeline tests, sandboxed
./scripts/setup.sh --notebooks          # the notebook environment (.venv-notebooks); setup.ps1 -Notebooks on Windows
python scripts/run_notebooks.py --check --tmp <temp root>   # every notebook runs top to bottom (a local release gate, never CI)
cd frontend && npm ci && npm run build && npm test && npm run gate
```

## Documentation

- [docs/design/SDD.md](docs/design/SDD.md): the design, every requirement with its gate.
- [docs/](docs/README.md): architecture, guides, cases and frameworks.

Licensed under the MIT License (see [LICENSE](LICENSE)). Deployed to pages at https://chancadem.fasl-work.com.
