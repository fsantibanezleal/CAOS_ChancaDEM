# Software design document: ChancaDEM

ChancaDEM is a crusher-comminution studio: a reader picks a crushing case, a synthetic circuit case or one of ten
measured industrial surveys of a secondary cone crusher, and reads the product size, the throughput and the power from a
population-balance, capacity and power engine that re-runs in the browser, beside two learned models and the measured
values. This document states what the product builds and how each statement is checked (ADR-0075); the guard
`scripts/check_sdd.py` holds every requirement to a gate that exists. It was written for release 0.10.000, the product's
re-instantiation on CAOS_PRODUCT_TEMPLATE 0.14.000 and the shared shell 0.19.9; the product itself has shipped since
release 0.01.000 (2026-06-20, `CHANGELOG.md`).

## Problem and non-goals

Problem: crushing is the first stage of comminution, and its setting decides how much work the grinding mill downstream
must do. Four coupled levers, the closed-side setting, the eccentric throw, the eccentric speed and the feed size
distribution, set three outcomes a plant measures, the product size P80, the throughput and the power, through a
non-linear chain: a tighter setting gives a finer product and less capacity, the capacity rises with speed up to an
optimum and falls past it, and a wider throw coarsens the product at a fixed setting. ChancaDEM makes that chain visible
and quantified for one crushing case at a time, with the physics of the Whiten population balance, the Evertsson
capacity model and the Bond energy law, and holds it against ten measured surveys of a Metso HP500 secondary cone
(Rocha et al. 2024) with a leave-one-survey-out validation.

Non-goals, each something a reader could reasonably assume:

- A sizing or selection tool for a real crusher, or a digital twin of a measured plant. The synthetic machines' constants
  are illustrative of their class; only the HP500 lane is calibrated, and to one machine on one ore.
- A particle simulation of the plant machines, or one that runs in the browser. The 3D chamber is a kinematic view of the
  chamber geometry, its motion and the engine's gradation. The discrete element method with breakage is run offline, by
  the bake, on one laboratory jaw crusher with published measurements, in three cases of that one jaw (Method ladder, M16;
  feature `dem`); the plant
  machines stay with the population balance, because no liner geometry of an industrial cone is public and a simulation of
  one needs hours of computing per second of operation.
- A grinding model. Grinding and SAG milling are another product's lane (ChargeCascade); ChancaDEM stops at the crusher
  product.
- A backend. `app/` is a dormant read-only API; the product is a static site.

## Executive brief

The executive view of the Introduction is data, kept apart from this document: one file frames crushing and comminution
as an industry problem for a decision maker (a landing block, five sub-tabs, three illustrations and a linked source for
every figure), in English and Spanish, written from the problem-context research before the development of this release
and valid against the shell's executive schema. The product lands on it; the header order stays App, Introduction,
Methodology, Implementation, Experiments, Benchmark. The standard is
[`docs/guides/06_executive-brief.md`](../guides/06_executive-brief.md).

Data file: content/executive.json

## Research basis

The research was done before each plan and persisted with the product's coordination records (the engineering dossiers
of 2026-06-20 to 2026-07-11, the problem-context dossier of 2026-10-26). The decisions it carried, claim by claim:

| decision | what the research found | source |
|---|---|---|
| The live core is the Whiten classification-breakage population balance, p = (I - C)(I - B C)^-1 f | The crusher model that represents a crushing chamber by a classification function C and a breakage function B solved for the product | Whiten 1972, https://www.saimm.co.za/Conferences/Apcom72/317-Whiten.pdf |
| The classification uses the K1, K2, K3 form; K2 tracks the open-side setting, so a wider throw coarsens the product | The Andersen and Napier-Munn parameterisation and the flow model in which a larger throw lets larger particles escape | Andersen and Napier-Munn 1988, https://www.semanticscholar.org/paper/Power-prediction-for-cone-crushers-Andersen-Napier-Munn/2c60e81b909b65cba85b44583354dc8e310ec2f8; Evertsson 1999, https://doi.org/10.1016/S0892-6875(99)00136-3 |
| The capacity rises with eccentric speed to an optimum and falls past it | The Evertsson cone-crusher flow and capacity model | Evertsson 2000, https://research.chalmers.se/en/publication/759 |
| The breakage matrix comes from the JKMRC t10 energy-fineness relation and the Austin appearance function | The t10 family and the ore's A times b as the breakage descriptors | Napier-Munn et al. 1996, https://search.worldcat.org/title/37081193 |
| Power and specific energy from the Bond third theory | W = 10 Wi (1 / sqrt(P80) - 1 / sqrt(F80)) | Bond 1952, https://onemine.org/documents/the-third-theory-of-comminution |
| The real lane is ten measured surveys of a Metso HP500 secondary cone, with their Andersen-Whiten fit, under CC BY 4.0 | Table A1 (measured CSS, f80, feed rate, power) and Table 5 (the fit) of the paper | Rocha, Campos, Silva and Tavares 2024, https://doi.org/10.3390/min14090919 |
| Industrial DEM of crushers is the state of the art and runs offline; the population balance is its fast approximation | Particle-replacement DEM of compression crushers and its validation needs | Cleary and Sinnott 2015, https://doi.org/10.1016/j.mineng.2014.10.021; Quist and Evertsson 2016, https://doi.org/10.1016/j.mineng.2015.11.004 |
| The particle simulation's case feeds its batch by level, one layer at a time, so no column of spheres stands over the feed opening of the laboratory jaw (crushdem 0.8.0) | Beads discharged through an outlet a few bead sizes wide jam by forming an arch; above a finite ratio of outlet to bead no jam occurs, whatever the material of the beads, and earlier work puts that ratio between 5 and 10, while the jaw's opening is 1.4 to 1.7 coarse spheres across | Zuriguel et al. 2005, https://doi.org/10.1103/PhysRevE.71.051303 |
| A learned surrogate of a phenomenological comminution model is the state of the art for fast what-ifs; it emulates the model, not the plant | A deep network surrogate of a comminution circuit's phenomenological models | Koh et al. 2021, https://doi.org/10.1016/j.mineng.2021.107026 |
| The executive view's sector figures: concentrators took 55.7 percent of Chilean copper-mining electricity in 2024, and electricity per tonne of fine copper rose 46.2 percent from 2010 while the ore grade fell from 0.75 to 0.62 percent | Cochilco's energy-consumption report for 2024 | Cochilco 2025, https://www.cochilco.cl/web/download/991/2025/15151/consumo-de-energia-en-la-mineria-del-cobre-actualizacion-ano-2024.pdf |
| Requirements are written in EARS form, each with its gate | The five EARS patterns | Mavin et al. 2009, https://doi.org/10.1109/RE.2009.9 |
| The held-out errors are reported as the mean absolute percentage error, with its known asymmetry stated | The definitions and the failure modes of the scale-free accuracy measures | Hyndman and Koehler 2006, https://doi.org/10.1016/j.ijforecast.2006.03.001 |
| CrusherCal's bounded residual is a ridge fit | Ridge regression as biased estimation for correlated predictors | Hoerl and Kennard 1970, https://doi.org/10.1080/00401706.1970.10488634 |
| The label-shuffle control is read as a permutation test: how many randomly drawn permutations fit at least as well as the real labels | For randomly drawn permutations the exact p-value is (1 + b) / (1 + B), never zero, with b the permutations at least as extreme among B | Phipson and Smyth 2010, https://doi.org/10.2202/1544-6115.1585 |
| The in-sample error understates the held-out error; the gap is the optimism CrusherCal exposes | The bias of the apparent error rate of a prediction rule | Efron 1986, https://doi.org/10.1080/01621459.1986.10478291 |
| The surrogate's training points are a Latin-hypercube sweep of the engine | Latin hypercube sampling against random and stratified sampling for computer-code inputs | McKay, Beckman and Conover 1979, https://doi.org/10.1080/00401706.1979.10489755 |
| The extrapolation score is a denoising autoencoder | Robust features learned by reconstructing corrupted inputs | Vincent et al. 2008, https://doi.org/10.1145/1390156.1390294 |
| The networks use the GELU activation | The Gaussian error linear unit | Hendrycks and Gimpel 2016, https://arxiv.org/abs/1606.08415 |

UNVERIFIED: the global shares of world electricity attributed to comminution (figures of 1.8, 3 or 4 percent circulate)
could not be traced to a study opened during the problem-context research and are not used anywhere in the product; two
print-only society papers (Narayanan and Whiten 1988; Karra 1982) have no open landing page, so the product cites the
linked works that reproduce their methods (Napier-Munn et al. 1996, Tavares 2022, Evertsson 2000) instead.

## Sizing and contracts

The design rests on the two artifacts of contract-first parallel delivery (ADR-0080): the sizing, kept with the product's
coordination records (the repositories, components, modules with their owner units, eleven boundaries, the technology
versions verified on primary sources, the machine limits and the parallel units with disjoint write scopes), and the
contract catalog, kept here, [`docs/contracts/catalog.md`](../contracts/catalog.md). Every boundary is a catalog row with
one schema file, an example, a test on each side, its missing-data behavior, a provider and a swap test.

- Ingestion (params-record, contract 1, `data-pipeline/pipeline/io/contract.py`): the operating point of each synthetic
  case (machine, closed-side setting, throw, speed, Rosin-Rammler feed, ore A times b and work index) is validated before
  a run; a value the schema refuses is rejected with its reason, never coerced; a physically unusual point (a setting at
  or above the feed's f80 or its top size) is accepted and flagged, so the controls are baked.
- Real data (hp500-survey, `data-pipeline/pipeline/hp500/surveys.py`): the ten surveys of Table A1, transcribed, validated
  the same way.
- Artifacts (case-index, case-manifest, trace, contract 2): the index of the 27 cases, one manifest per case (operating
  point, the measured survey of a real case, the lane verdict, metrics, expected ranges, the case's context and source)
  and one trace per case (the gradations on the sieve grid, the classification curve, the result scalars, the speed and
  setting sweeps). The web's types are generated from the schema files.
- The validation documents (hp500-backbone, hp500-loo): the calibrated engine on each survey, and CrusherCal, its
  leave-one-survey-out validation with controls and predictive bands.
- The model slots (surrogate-model, anomaly-model) and their held-out evaluation (model-metrics): the surrogate's
  baseline is the engine itself, the autoencoder's is the envelope gate; each slot answers with its baseline, labelled,
  when its released bundle is invalid.
- Readiness: what is real in this build, row by row, in one of six declared states, shown on every view.
- The dormant API (api): GET only; 503 with the declared state when a document is absent.

## Visualization catalog

The six view purposes of ADR-0082, each answering one question of the crushing problem from a contract of the catalog. Every
number a view or a story step shows is read from the release's artifacts or computed by the live engine from them; the
3D chamber is a kinematic view of the chamber geometry, never a particle simulation, and says so. The story mode
(`/story/<step>`) has five steps: Measure (V1), Look inside (V2), Solve (V5 with V3), Compare (V6) and Operate (V4); each
headline states a number from the artifacts, and its exit lands on the App with the step's case and view.

The story's composition is the shell's StoryFrame: one stage and one docked panel per step. ADR-0082 rule 2 sets the 60 percent
floor of the primary drawing for the App route and 80 percent in focus; a story step is measured as its composition, the stage and
the docked panel together at least 80 percent of the viewport, which the shell's gate G21 checks (decided by the coordinator on
2026-11-08, M12 of the 0.13.000 review: the stage alone was 56 percent at 1280 px, and splitting the panel off the measure would
judge the story by a layout it does not have; the story's layout is not changed for M12). On a phone the stage is the viewport less
the header above it (the site header, the headline and the stepper), so its foot is on the screen, and a chart on the stage takes
the free height under its callout band; the controls a chart does not need to be read (the Operate target, drift rate and hours;
the Compare target switch) are in the docked panel (N7 of the re-check).

| id | question | data contract | kind | interactions | linked views | placement |
|---|---|---|---|---|---|---|
| V1 | Where does the selected crusher sit in the crushing circuit, and what enters and leaves it? | `case-index` (the case's stage and machine), `case-manifest` (feed t/h, F80, closed-side setting, power, and a real survey's measured values), `trace` (product P80) | The system: a 2D flowsheet of the three-stage crushing circuit (primary gyratory or jaw, secondary cone, tertiary cone or short-head), each stage named by its machine, the selected case's stage active with its feed and product streams labelled (t/h, F80, P80, kW, closed-side setting) and the flow animated at a speed bound to the throughput; static arrows under reduced motion | Select a stage to load a case of that stage; select a stream to read its values and source; hover for details | V2 (the active machine's chamber), V3 (the feed and product streams' distributions), V6 (a survey selected there is the case shown here) | App, System group (first view); story step 1, Measure |
| V2 | How does the chamber's geometry set the product: the gap down the chamber, the closed-side setting and the nip angle against the grip limit? | `case-manifest` (machine, closed-side setting, throw, speed), the live engine's chamber geometry and nip angle (`frontend/src/engine/chamber.ts`) | The key component: the 3D chamber cutaway (mantle, concave, the gap at the closed side, the feed, the rocks sized by the feed) with its four parts named on the canvas, standing on a ground with soft shadows, its materials and lights the shell's scene environment of the theme, and the 2D section beside it where 3D adds nothing, which draws the nip angle between the mantle and the concave at the engine's value with the grip limit as a second, dashed wedge; callouts on the closed-side setting, the nip angle (anchored inside its wedge) against 2 arctan 0.35 = 38.58 degrees, and the throw (its speed in the source) | Orbit and zoom; select a part (mantle, concave, gap, feed) by its label or by a click on it in 3D, or on the section: the shell's linked-view store selects it in both drawings, both ways, and its callout (gap: CSS, mantle: throw, concave: nip angle) shows selected; the hours cursor of V4 widens the setting in the drawing | V1 (the active stage), V3 (the product the gap gives), V4 (the setting drifting with the hours) | App, System group (second view); story step 2, Look inside |
| V3 | What size distribution does the crusher make from its feed, and where do F80 and P80 sit? | `trace` (feed and product gradations on the square-root-of-two sieve grid, the classification curve), `case-manifest` (a real survey's measured values) | The domain's diagram: the cumulative passing against size on a logarithmic size axis, feed and product, F80 and P80 marked, the classification curve on the same size axis | Hover a size class for its passing and retained mass; select a size class (it is selected in V5); the pass cursor of V5 draws the product after n passes | V5 (the series converging onto this product), V1 (the streams), V4 (the product at the hours cursor) | App, Product group (first view); story step 3, Solve |
| V4 | How does the product drift as the liners wear, and when does P80 leave its target? | `trace` (P80 against the closed-side setting from the setting sweep), the live engine's campaign (`frontend/src/engine/campaign.ts`); the drift rate is the reader's, never asserted | State and dynamics: P80 against operating hours at the reader's drift rate (until one is set, against the millimetres of setting drift), the target P80 as the threshold, opened by the one target rule of the App and the story, `defaultP80Target` (the case's P80 plus 10 percent, SH-010), the hour or millimetre it is crossed marked, the margin's state by its meaning (alarm when the margin m to the target is at or below 0, warning when 0 < m < 0.25 R of the drawn range R, the setting's training range above the current setting, normal otherwise; no state, the reason, when the target is not reached in range: HP500 survey 1, 22 mm of 36 mm, normal; S01, 3.21 mm of 58 mm, warning), the drift response as the secant of the drawn curve from its start to that crossing (never the local slope: the engine's P80 is piecewise in the setting, and the Methodology paragraph names the classification crossing that bends it), the 45 h re-set practice of Ma, Fan and He 2016 as a reference line, the cursor as the now line | Set the drift rate and the target; scrub the hours (the setting in V2 and the product in V3 follow); the story's Operate exit opens this view with the story's target | V2 (the setting at the cursor), V3 (the product at the cursor) | App, Performance group (campaign view); story step 5, Operate |
| V5 | How does the population balance compute the product? | `trace` and the live engine's breakage matrix B, classification C and feed f (`frontend/src/engine/whiten.ts`, `breakage.ts`, `classification.ts`) | The method at work: the Neumann series of the Whiten solve, p_n = (I - C) sum_{k<n} (B C)^k f, drawn on the V3 axes against the closed form p = (I - C)(I - B C)^-1 f (B is strictly lower triangular, so B C is nilpotent and the series is exact after at most as many passes as size classes), with the residual against the pass count n and the mass sent back for breakage per size class at pass n; its third callout is the mass sent back over passes 1 to n in all (at the opening pass the mass sent back at that pass is 0) | Scrub or play the pass count (the story's Solve plays it from 1 to its headline's pass on entry); switch between the primary chart and its second view, Convergence (the residual against n and the mass sent back), so the view opens on one chart; select a size class to follow its mass through the passes | V3 (the product after n passes on the same axes), V2 (the chamber the passes stand for) | App, Product group (population-balance view); story step 3, Solve |
| V6 | Which method should a forecast of throughput and power trust, measured on surveys it never saw? | `hp500-loo` (CrusherCal: the backbone, the ridge and free fits, the setting-only line, Morrell, the controls, the 80 percent bands), `hp500-crusherbayes` (CrusherBayes held out, its predictive bands), `hp500-comparison` (the paired difference of every method against the recommended one over the ten surveys, its 95 percent bootstrap interval with the CrusherBayes manuscript's resampling, its wins), `hp500-backbone` | Comparison and decision: the held-out MAPE of throughput and of power per method on shared axes, the ten per-survey errors drawn as points beside each bar, the predictive bands where the artifact has them; the recommended method per target marked, the view opening on the runner-up so the recommended and the selected method differ, the paired gap of the runner-up (or of the selected method) to the recommended one drawn as its mean and its 95 percent interval as a bracket beside the selected method's dot, in a colour of its own, with its end values, and stated as the third callout, every MAPE with one decimal, and the takeaway saying how sure the ranking is with ten surveys (the interval and the wins), which the story's Compare stage states first in its note; with `hp500-comparison` absent the gap and the certainty sentence give the readiness reason (SH-009, SH-011) | Select a method to read its errors and band, in a list of buttons that wraps (numbered as the axis numbers them below 640 px, where the axis shows numbers and the hover readout the name); select a survey (it is the case of V1 and V3); switch the target between throughput and power; the App opens on the dot plot alone and shows the per-survey predictions as its second view, Each survey; the story's Compare grows the methods' dots one by one on entry | V1 and V3 (the selected survey), V5 (the engine the methods calibrate) | App, Validation group (first view); story step 4, Compare |

## Technology and versions

Every pinned dependency of `requirements-precompute.txt` (through `data-pipeline/requirements.txt`), `requirements-dev.txt`,
`notebooks/requirements.txt` and `frontend/package.json`, with the version installed; `scripts/check_tech_matrix.py` fails when a
pin and this table disagree. A package.json range is recorded at the version `frontend/package-lock.json` resolves it to. The
versions were read at the package registries on 2026-10-26 (the sizing record lists the sources); the six of the learned lane and the 3D view (torch, onnx, onnxruntime, onnxruntime-web, three, @types/three) were read again on 2026-11-21: PyPI and npm `latest`. Runtimes: Python 3.13
(the workstation; CI uses the template's Python 3.12) and Node 24 (the workstation, CI and the Pages build alike: the engine reference is written and checked to the bit on one runtime, and Node 22 rounds one anomaly feature differently).

| component | package | version | use | alternative considered |
|---|---|---|---|---|
| engine | numpy | 2.4.6 | the canonical crusher engine (the Whiten solve, the sieve grid, the capacity and power), the bake, CrusherCal and the notebooks | scipy.linalg for the solve, rejected: the engine ports the TypeScript LU line for line so the two engines agree to 2.3e-12 |
| models | torch | 2.15.0 | trains the surrogate MLP and the denoising autoencoder on the CPU (`data-pipeline/run.py models`, local only) | scikit-learn MLP, rejected: no ONNX export of the same network with its standardisation and seeds |
| models | onnx | 1.23.2 | writes the two networks as ONNX graphs and quantises the surrogate to int8 | TorchScript, rejected: the browser runs ONNX, not TorchScript |
| models | onnxruntime | 1.32.0 | evaluates the shipped graphs held out and checks the export parity; the newest PyPI release, while the web runs the newest npm release of onnxruntime-web (1.31.1) | evaluating in torch, rejected: the metrics must come from the graphs the site runs |
| bayes | emcee | 3.1.6 | the differential-evolution ensemble sampler of CrusherBayes (`data-pipeline/pipeline/hp500/crusherbayes.py`, the offline bake only; latest release on PyPI, 2024-04-19, MIT, read 2026-10-30) | a hand-written stretch move, rejected: a maintained, cited sampler with the integrated autocorrelation diagnostic; PyMC and NumPyro, rejected: the engine is plain Python and gradient free, and a probabilistic-programming stack would add a graph compiler for nothing |
| particles | crushdem | 0.13.0 | the discrete element method with particle-replacement breakage on the laboratory jaw crusher of Barrios et al. 2020 (`data-pipeline/pipeline/dem`, `run.py dem`; offline, hours per bake, never in CI or the browser); the product holds no particle engine of its own (DM-002); released on PyPI as 0.13.0 (MIT licence in its metadata), which gives the settings of the three cases with the rolling spring (CD-041) and the account of a run's energy (CD-046); 0.10.0 (2026-12-08) exposed the five parameters of the work per kilogram as optional fields of the case's settings (CD-029) beside the throw and the nip angle, which the history-matching tool varies (DM-035 to DM-041), and 0.11.0 added the size exponent of the fracture energy (`Settings.size_exponent`, CD-030) that the size-law space varies (DM-051 to DM-053); it keeps the counting of the walls' enclosure and the rate the chamber kept of 0.9.1, installed with its `jit` extra | a particle engine written in the product, rejected: the no-internal-packages rule and DM-002 |
| particles | numba | 0.68.1 | the compiled CPU backend of crushdem's kernels (the `jit` extra), at the release the install resolved (BSD) | the package's numpy backend, rejected: its own module note says it runs much slower than the numba path |
| particles | llvmlite | 0.50.0 | the compiler numba needs, at the release the install resolved (BSD-2-Clause with the LLVM exception) | none: numba's own dependency |
| notebooks | matplotlib | 3.11.2 | the figures of the notebooks and of the technical report (its generators `manuscripts/*/figures/make_*.py` and their tests, pinned in `requirements-dev.txt` too) | none: the notebooks and the report need a plotting library, and the web's charts run in the browser only |
| notebooks | nbclient | 0.11.0 | executes a notebook top to bottom in a fresh kernel (`scripts/run_notebooks.py`) | nbconvert --execute, rejected: a heavier install for the same execution |
| notebooks | nbformat | 5.11.1 | reads and writes the notebook format | none: the format's own library |
| notebooks | ipykernel | 7.4.0 | the Python kernel the notebooks run in | none: nbclient needs a kernel |
| tests | pytest | 9.1.1 | the engine, pipeline, contract, guard and adversarial tests | unittest, rejected: no parametrisation or fixtures |
| lint | ruff | 0.15.18 | lint of data-pipeline, tests, scripts and app | flake8 plus isort, rejected: two tools for one |
| contracts | jsonschema | 4.26.0 | validates every committed document against its schema file | fastjsonschema, rejected: no support for the draft the schemas declare |
| contracts | openapi-spec-validator | 0.9.0 | validates `docs/contracts/api.openapi.json` | none: the maintained validator for OpenAPI 3.1 |
| API | fastapi | 0.143.0 | the dormant `app/`, run by the API contract tests | flask, rejected: no response models to compare with the OpenAPI document |
| API | httpx | 0.28.1 | the test client of the dormant `app/` | requests, rejected: FastAPI's test client needs httpx |
| shell | @fasl-work/caos-app-shell | 0.26.8 | the shared app shell, its workbench, charts, story frame, gate (pinned exactly, ADR-0078) | a hand-rolled shell, forbidden by ADR-0078 |
| web | react | 19.3.0 | the UI | none: the shell requires it |
| web | react-dom | 19.3.0 | the UI renderer | none: the shell requires it |
| web | react-router | 8.5.5 | the routes and the forward of the old focus links; declarative browser routes, supports Node 22.22 or newer | none: the shell requires it; framework SSR and RSC are not used by this static app |
| web | zustand | 5.0.15 | the store the template's workbench pattern uses | redux, rejected: a store of a few keys |
| web | katex | 0.19.1 | typeset equations on the pages | MathJax, rejected: heavier and slower to render |
| web | lucide-react | 1.52.0 | icons | the shell's own set where it has one |
| web | uplot | 1.6.32 | the interactive curves under the shell's `UPlotChart` | a static SVG, rejected: no hover, zoom or data table (G20) |
| web | onnxruntime-web | 1.31.1 | runs the two ONNX graphs in the browser (WASM, single thread, the WASM served by the site) | TensorFlow.js, rejected: the models are exported to ONNX and the release must match the Python onnxruntime |
| web | three | 0.187.0 | the 3D chamber view (a kinematic view of the chamber geometry) | a 2D drawing only, rejected: the chamber is a surface of revolution whose gap changes around the mantle; the 2D section is kept beside it |
| build | vite | 8.3.7 | bundler and dev server | webpack, rejected: slower and needs more configuration |
| build | @vitejs/plugin-react | 6.1.1 | the React transform for vite | none |
| build | typescript | 5.9.3 | type check of the web and the generated contract types | none |
| build | openapi-typescript | 7.13.0 | generates `contract.gen.ts` from the OpenAPI document | hand-written types, rejected: they drift (the build checks them) |
| build | minimatch | 11.0.10 | scoped patched glob dependency of the contract generator (the `overrides` of `frontend/package.json`); the guarded adapter `frontend/scripts/codegen-compatibility.mjs` preserves its legacy consumer, @redocly/openapi-core 1.34.22 | Redocly 2.x override, rejected: incompatible private imports |
| build | @types/node | 24.19.1 | types of the build scripts and the reference writer | none |
| build | @types/react | 19.3.0 | types of React | none |
| build | @types/react-dom | 19.3.0 | types of React DOM | none |
| build | @types/three | 0.187.0 | types of three.js | none |
| tests | vitest | 5.0.3 | the web unit tests: contracts both ways, engine reference and parity, the model encodings, the views | jest, rejected: needs a transform for the vite config |
| gate | playwright | 1.66.0 | the measured UI gate (`npm run gate`), local only; the exact validated Chromium toolchain of the shell | cypress, rejected: heavier install |

## Resources

What each stage needs on the development workstation (Windows 11, Python 3.12.15, Node 24.14.1; measured on 2026-12-06 with `tools/audit/measure_stages.py` of CAOS_MANAGE on `git archive` copies of `25f2b7b` (the training, the bake, the HP500 step alone and the particle document, beside the particle runs below), and of `2693947` (the install, the build, the web unit tests and the Python suite), each committed as one snapshot so the tests that read the repository through git run: the wall time, the peak memory of the whole process tree polled every 20 ms, and the bytes left; the particle runs were measured from no stored run in the working tree, their memory sampled at intervals of 15 s or more from minute 43, when three of the nine had ended). Every measurement ran on a shared, loaded workstation, the first one and the particle runs under Windows power throttling, which slows a process started in the background (the second ran under CAOS_MANAGE `tools/audit/run_unthrottled.py`): the times are upper figures, the memory peaks are the stages' own. The commands and the raw output are in [`measured-resources.md`](measured-resources.md). No stage needs a GPU or a network after the install.

| stage | memory | disk | time | where it runs |
|---|---|---|---|---|
| bake (`data-pipeline/run.py all`: 27 cases, the index, readiness and four HP500 documents; measured on 0.17.000, before the fifth document and the study of the jaw tests) | 1543 MB peak | 249 KB written in `data/derived/` (the folder holds 3,390,277 bytes in 71 files with the trained models and the committed particle document, which the bake does not write) | 72.2 min on a loaded workstation (22.8 min with the workstation to itself in 0.16.000) | workstation, never CI |
| HP500 step alone (`data-pipeline/run.py hp500`: the backbone, CrusherCal, the CrusherBayes sampler, the paired comparison) | 1543 MB peak | 31 KB in `data/derived/hp500/` (30,568 bytes, 4 files) | 60.5 min on a loaded workstation (22.5 min in 0.16.000) | workstation, never CI |
| particle document (`data-pipeline/run.py dem` with the stored runs, as a release bake runs it) | 101 MB peak | 3.1 MB in `data/derived/dem/` (3,081,412 bytes, 4 files) | 6.5 s | workstation, never CI |
| particle runs (`data-pipeline/run.py dem` from no stored run: the nine simulations of `crushdem`, nine at a time, one thread each) | 1285 MB peak over the processes together (sampled at intervals of 15 s or more from minute 43, a lower bound) | the same 3.1 MB, and 8.1 MB of raw records (21 files) outside the repository | 406.0 min on a loaded workstation, nearly all of it the longest run (the second case at the fine feed, 24,359 s) | workstation, never CI and never in a release bake when the records exist |
| training (`data-pipeline/run.py models`: the LHS sweeps of the engine, the surrogate and the autoencoder, ONNX export, held-out evaluation) | 469 MB peak | 60 KB in `data/derived/models/` (59,745 bytes, 5 files) | 77.2 s on the CPU of a loaded workstation (37.6 s in 0.16.000) | workstation, never CI |
| tests (pytest, the whole suite: 2119 passed, 27 skipped, with `CAOS_VENVS_ROOT` and `CAOS_TEMP_ROOT` set) | 5599 MB peak (the process tree, the notebook kernels of the runner's tests and the short particle runs of the stage tests included) | temporary trees under the temp root (`--basetemp`), removed after | 25.9 min on a loaded workstation | workstation; the planted-defect suite `tests/adversarial` also runs in CI |
| install (`npm ci`) | 751 MB peak | 342.8 MB in `node_modules` (342,783,472 bytes, 11560 files) | 13.7 s with a warm package cache | workstation and CI web job |
| build (`npm run build`) | 716 MB peak | 21.9 MB in `frontend/dist` (21,902,069 bytes, 178 files), of which 14.8 MB is the ONNX Runtime WASM | 13.5 s | workstation and CI web job |
| web unit tests (`npm test`, 987 tests in 44 files) | 3577 MB peak (vitest's worker pool) | none | 13.8 s | workstation and CI web job |
| deploy payload (GitHub Pages) | none | 21.9 MB uploaded | one Pages deploy | CI after main |

## Lanes

- Offline: `data-pipeline/run.py` bakes the 27 cases on the canonical Python engine (`data-pipeline/pipeline/model/crusher/`),
  checks each against its expected ranges and the units gate, and writes the HP500 validation documents; the models are
  trained and evaluated by `data-pipeline/run.py models` (torch on the CPU). All of it runs on a workstation, never in CI
  and never in the browser (ADR-0074).
- Replay: the committed artifacts, copied into the site by `frontend/scripts/copy-data.mjs` (exactly the files the index
  declares) and drawn as the dashed replay curves and the Validation views.
- Live: `frontend/src/engine/`, the TypeScript engine the product shipped since 0.02.000, held to the Python engine by
  the shared reference `tests/fixtures/engine-reference.json` (124 operating points, the largest relative difference
  2.3e-12) and to the baked traces by `frontend/src/engine/crusher.parity.test.ts`; the two ONNX models run in the
  browser through onnxruntime-web 1.31.1 with its WASM served by the site. The basis for the live lane is measured: the
  lane gate (`data-pipeline/pipeline/core/gate.py`) judges each case's engine time against 1500 ms and its trace against
  256 KiB, and every case is live-eligible (the canonical engine evaluates a case in 1.43 ms, the median over the 27 cases of the median of seven warmed runs, at most 1.84 ms, measured while the release's gate ran; the largest trace is 4,127 bytes; [`measured-resources.md`](measured-resources.md)).

## Method ladder

Classical to learned, each method with its acceptance criterion and the gate that fails it (ADR-0069). The engine is one
vertical implementation in two languages: the Python package `data-pipeline/pipeline/model/crusher/` is canonical, and every
criterion below holds in the TypeScript port because the shared reference holds the two equal
(`tests/test_crusher_engine.py::test_python_engine_reproduces_the_reference`, `frontend/src/engine/reference.test.ts`).

| id | tier | method | acceptance criterion | gate |
|---|---|---|---|---|
| M1 | classical | Rosin-Rammler feed on a square-root-of-two sieve grid (Rosin and Rammler 1933), P80 by interpolation | the feed masses sum to 1 and the coarsest edge passes 100 percent | `tests/test_crusher_engine.py::test_feed_psd_normalizes_and_f80_is_sensible` |
| M2 | classical | JKMRC t10 energy-fineness relation and the Austin appearance function (Napier-Munn et al. 1996) | the breakage matrix is strictly lower triangular and every column conserves mass | `tests/test_crusher_engine.py::test_breakage_matrix_is_strictly_lower_triangular_and_columns_conserve_mass` |
| M3 | classical | Andersen and Napier-Munn classification K1, K2, K3, with K2 tracking the open-side setting | C(d) is monotone, 0 below K1 and 1 above K2; a wider throw coarsens the product at a fixed setting and is neutral at the design throw | `tests/test_crusher_engine.py::test_classification_is_monotone_non_decreasing_c_small_zero_c_large_one`, `tests/test_crusher_engine.py::test_more_throw_widens_oss_and_gives_a_coarser_product_with_higher_capacity` |
| M4 | classical | The Whiten population balance p = (I - C)(I - B C)^-1 f (Whiten 1972), with its conditioning proxy | mass closure and a product finer than the feed; a tighter setting gives a finer product | `tests/test_crusher_engine.py::test_whiten_solve_conserves_mass_and_product_normalizes`, `tests/test_crusher_engine.py::test_tighter_css_gives_a_finer_product` |
| M5 | classical | Evertsson capacity with eccentric speed (Evertsson 2000) | the capacity is unimodal in speed | `tests/test_crusher_engine.py::test_capacity_is_unimodal_in_speed` |
| M6 | classical | Nip angle against its grip limit, and the regimes | the pass-through and invalid regimes are flagged at a setting at or above the feed's F80 and top size | `tests/test_crusher_engine.py::test_pass_through_and_invalid_guard_fires_when_css_ge_feed_top_size` |
| M7 | classical | Bond power (Bond 1952) and the current-based power form of Rocha et al. 2024 | positive and finite at every valid point; the honest negative of the current-based form on the engine's Bond draw is reported, not hidden | `tests/test_crusher_engine.py::test_throughput_and_power_are_positive_and_finite_for_a_valid_point`, `tests/contracts/test_hp500_validation.py::test_loo_validates` |
| M8 | sota | The Andersen-Whiten fit calibrated to the ten HP500 surveys (Rocha et al. 2024 Table 5) (calibrated) | the calibrated engine at each survey equals the backbone document; the surveys are physically plausible | `tests/contracts/test_hp500_validation.py::test_backbone_is_the_engine`, `tests/test_crusher_engine.py::test_envelope_gate_the_ten_real_hp500_surveys_are_physically_plausible` |
| M9 | classical | The envelope gate: implausible and out-of-calibrated-support inputs flagged, never answered with a confident number | an implausible point is flagged and invalid; a calibrated point outside the HP500 support is flagged as extrapolating | `tests/test_crusher_engine.py::test_envelope_gate_an_implausible_point_is_flagged_and_marked_invalid`, `tests/test_crusher_engine.py::test_envelope_gate_calibrated_lane_flags_out_of_support_as_extrapolating` |
| M10 | classical | CrusherCal: leave-one-survey-out validation of the backbone (M0), a bounded ridge residual (M1) and a free-form fit (M2), with a constant-mean baseline, a label-shuffle control and an 80 percent predictive band (a validation protocol, not a method of its own) | the label-shuffle control does not beat the backbone; the backbone beats the constant mean on throughput; the leaky-strict optimism gap is exposed; the band's coverage is reported | `tests/test_hp500_loo.py::test_adversarial_the_label_shuffle_control_does_not_beat_the_backbone`, `tests/test_hp500_loo.py::test_tph_backbone_has_real_skill`, `tests/test_hp500_loo.py::test_adversarial_the_leaky_folds_expose_the_optimism_gap` |
| M11 | sota | The surrogate MLP 11-64-64-32-10 trained on a Latin-hypercube sweep of the engine; baseline: the engine itself (learned) | held out on an independent draw, every output's R2 is computed from the shipped graph through onnxruntime; P80 monotone in CSS on every machine; with an invalid bundle the engine answers, labelled | `tests/contracts/test_models.py::test_metrics_validate`, `tests/contracts/test_models.py::test_adversarial_swap_engine_baseline_and_surrogate` |
| M12 | sota | The denoising autoencoder 14-16-6-16-14 as an extrapolation score; baseline: the envelope gate (learned) | false-alarm and detection rates on the held-out draw and on planted off-manifold points, beside the envelope gate's on the same points | `tests/contracts/test_models.py::test_metrics_report_the_anomaly_comparison_and_the_planted_points`, `tests/contracts/test_models.py::test_adversarial_swap_envelope_baseline_and_autoencoder` |
| M13 | classical | The campaign view: the closed-side setting at which the engine's P80 reaches a target, and the hours to get there at a drift rate the user supplies (the form of Ma, Fan and He 2016; no wear rate asserted) (what-if) | both engines return the same setting on a shared table of 45 rows to 1e-6 mm; the engine's P80 at the returned setting is the target; a target already exceeded, never reached, an invalid point and a non-monotone P80 give zero hours or no answer, never a guess | `tests/test_campaign.py::test_the_shared_table_is_reproduced_to_1e6_mm`, `tests/test_campaign.py::test_a_target_never_reached_below_the_ceiling_is_none`, `frontend/src/engine/campaign.test.ts`, `frontend/src/views/campaign.test.tsx` |
| B-lin | classical | The setting-only power line: ordinary least squares of throughput and of power on the closed-side setting alone, refit without each held-out survey (the baseline every other HP500 method is held to) | it reproduces the dossier's 12.78 percent (power) and 13.67 percent (throughput) leave-one-survey-out MAPE on the ten surveys, and a survey planted with an absurd target moves every other fold and not its own | `tests/test_hp500_loo.py::test_b_lin_reproduces_the_dossier_numbers`, `tests/test_hp500_loo.py::test_adversarial_a_fold_never_sees_its_held_out_survey` |
| M14 | sota | Morrell's size-specific crusher energy W_c = S_c K2 M_ic 4 (x2^f(x2) - x1^f(x1)) (Morrell 2009; GMSG guideline, equations B4 and B5), beside Bond, with M_ic and a no-load term fitted per fold because the ore's M_ic is not published | equation B4 is the guideline's, its result is kWh/t (kW with the throughput), S_c is applied below 1 and dropped above it; the held-out numbers (38.08 and 15.21 percent) are reported as they come, the negative M_ic of the no-load variant flagged | `tests/test_morrell.py::test_the_equation_b4_as_printed`, `tests/test_morrell.py::test_units_give_kwh_per_tonne_and_kw`, `tests/test_morrell.py::test_sc_is_applied_below_one_and_dropped_above_one`, `tests/test_hp500_loo.py::test_morrell_variants_report_the_numbers_as_they_come` |
| M15 | classical | The laboratory-jaw module (offline, `data-pipeline/pipeline/model/crusher/labjaw.py`): the jaw capacity model of Sastri (1994), a laboratory classification preset (the first estimate of Donovan 2003 with the ranges of King 2000 as a band), a narrow feed class through the engine's own breakage and Whiten solve, Bond's energy per unit of work index and no power (the ore's work index is not published) | Sastri's Table 2 is reproduced (eight rows within 0.2 percent, the fifth within 3 percent); the capacity is continuous at the critical speed; the product closes mass, is finer than the feed and finer at a tighter setting; no constant of the module is a measured value of the jaw it is compared with; the five plant machines and the learned models' encodings are unchanged | `tests/test_labjaw.py::test_sastri_table_2_rows`, `tests/test_labjaw.py::test_capacity_is_continuous_at_the_critical_speed_and_peaks_there`, `tests/test_labjaw.py::test_the_evaluation_closes_mass_and_is_finer_than_the_feed`, `tests/test_labjaw.py::test_the_module_source_holds_no_measured_value_of_the_laboratory_jaw`, `tests/test_labjaw.py::test_the_plant_engine_holds_exactly_the_five_plant_machines` |
| M16 | sota | The discrete element method with particle-replacement breakage (the Tavares breakage model), run offline by the bake through the published package `crushdem` (the version is the one pinned in `requirements-precompute.txt`, and the document names it) on the laboratory jaw crusher of Barrios et al. 2020, at the three operating points with a measured throughput, net power and product, beside the measurement and the laboratory-jaw evaluation of the population balance (M15). The model of the product's case has three changes, each taken from the paper's single-particle data: the contact has the stiffness of the single-particle curve (Fig. 6a), with the ore mapped by that contact; the pieces of a sphere broken while it is held may keep the load the parent held, never more; and a sphere pressed to the largest overlap that the 90 single-particle tests survived breaks whatever its drawn fracture energy. Its feed keeps the chamber full to its feed opening and admits one layer of spheres at a time, so no column stands over the opening to arch (the level chosen by the package's study by the completion of its runs). A second case, a calibration named as one, reads the open side from the top size of the measured product (13.2 mm); a third case, a calibration named as one, releases the batch at the measured throughput of each feed class, so its throughput is imposed and its net power and product are held out; each is judged apart from the first | the document holds the package's own result of each point (its window statistics and its resolved rule), a run that does not complete (stalled runs included) is recorded as such and no verdict rests on it, every verdict follows its band, the inputs of the product's case read no measured outcome, the second case reads one observation, named with its source, with its reduction ratio not held out, the third case reads the measured throughput as its rate and its throughput verdict is imposed, never met or not met, and a fixed-seed run is reproduced bit for bit; the verdicts are reported as they come | `tests/contracts/test_dem_run.py::test_every_verdict_follows_its_band`, `tests/test_dem_stage.py::test_a_run_that_does_not_complete_is_recorded_as_such`, `tests/test_dem_stage.py::test_no_input_reads_the_measured_outcome`, `tests/test_dem_stage.py::test_a_short_run_is_reproduced_bit_for_bit`, `tests/test_dem_stage.py::test_the_stage_takes_the_simulation_from_the_package`, `tests/test_dem_stage.py::test_adversarial_the_third_case_is_the_product_case_fed_at_the_measured_rate_and_its_throughput_is_imposed` |
| M17 | sota | History matching of the particle simulation by Bayesian emulation (Craig et al. 1997, https://doi.org/10.1007/978-1-4612-2290-3_2; Vernon, Goldstein and Bower 2010, https://doi.org/10.1214/10-BA524): a Gaussian-process emulator per output (Rasmussen and Williams 2006) over seven parameters of the contact and of the work per kilogram, the implausibility measure with cutoff 3 against the measured throughput and net power at the 63/52 mm feed, a choke screen that keeps choked runs out of the emulators, waves of nine runs from a maximin Latin hypercube refocused on the non-implausible region, and the result held out at the 31.5/26.5 and 16/13.2 mm feeds under the acceptance rule written before the runs (CAOS_MANAGE `plans/chancadem/plan-methods-2026-12.md` decision 2; DM-035 to DM-047), and a second space of eight parameters, the seven and the exponent of the size law of the fracture energy, run on crushdem 0.11.0 in a runs folder of its own (decision 3; the size-law space, DM-051 to DM-053) | the emulator interpolates a smooth function and its leave-one-out errors are near unit variance; a failed or choked run is never a value of an emulator and never counts against the region; the document's verdict follows the clauses as written and states "accepted", "killed", "neither" or, in the second space, "at_edge" (the seven parameters: neither; with the size law: killed) | `tests/test_history_match.py::test_leave_one_out_errors_are_near_unit_variance_on_a_draw_from_the_prior`, `tests/test_history_match.py::test_adversarial_a_failed_run_is_never_a_value_of_the_emulator`, `tests/test_history_match.py::test_the_verdict_follows_the_clauses_and_a_choked_run_never_meets`, `tests/contracts/test_dem_history_match.py` |
| BS-2 | beyond | CrusherBayes: a Bayesian calibration of the engine's fitted scalars with a structural discrepancy term per target (Kennedy and O'Hagan 2001), sampled by a differential-evolution ensemble sampler, refit without each held-out survey | the kill criterion of `## Beyond the state of the art`, applied as written; the identifiability table reported in any case | `tests/test_crusher_bayes.py::test_kill_criterion_is_applied_as_written`, `tests/test_crusher_bayes.py::test_loo_refits_without_the_held_out_survey`, `tests/test_crusher_bayes.py::test_a_short_chain_is_recorded_as_not_converged_never_kept_silently`, `tests/test_crusher_bayes.py::test_the_document_is_byte_identical_and_independent_of_the_worker_count`, `tests/contracts/test_hp500_crusherbayes.py::test_crusherbayes_validates` |

Landed for 0.12.000 (CAOS_MANAGE `plans/chancadem/plan-0-12-000.md`): the setting-only power line B-lin (classical),
Morrell's size-specific energy (M14) beside Bond, and CrusherBayes (BS-2). Landed for 0.15.000 (CAOS_MANAGE
`plans/chancadem/plan-0-15-000.md`): the laboratory-jaw module (M15) and the discrete element method with particle
replacement (M16), run through the separate published package `crushdem` on the laboratory jaw of Barrios et al. 2020
(https://doi.org/10.3390/min10080717) and compared there with the measurement and with the population balance. Open: a
cone (no readable result of a laboratory cone test was found; CAOS_MANAGE `plans/chancadem/dem-plan.md`, units K1 to K4).

### Candidate methods under a pre-registered test (gap A)

No method of the product beats the setting-only line B-lin on the ten HP500 surveys (held-out MAPE on throughput and power: the
engine 12.09 and 25.94, B-lin 13.67 and 12.78, CrusherBayes 12.00 and 14.31). Three candidates are held to the line under the
existing strict leave-one-survey-out and paired bootstrap (CAOS_MANAGE `plans/chancadem/plan-methods-2026-12.md` decision 3;
research `wip/chancadem/r4-proposed-methods-research-2026-12-08.md` sections A3, A4, A5). The rules below were written before
any run and are never tuned after a result. A candidate that is accepted is promoted to a claim BS-<n> of `## Beyond the
state of the art` with its notebooks and manuscript in the unit that records the result; one that is killed stays a reported
negative of the product and is no claim, so these rows sit beside the ladder, not in it (the ladder's gates ask a notebook
and a manuscript of every beyond and every state-of-the-art row).

| id | candidate | rule written before the run | gate |
|---|---|---|---|
| CA-5 | The stiff-subspace engine: inside each fold the Jacobian of the engine's log throughput and log power with respect to its eight fitted scalars (`Hp500Scalars`) at the shipped calibration, on the nine training surveys' inputs only; its singular value decomposition; the coefficients of the k leading right singular vectors (k at most 3, at most the numerical rank) fitted by ridge least squares on the training targets, k and the ridge penalty chosen by an inner leave-one-out (Transtrum et al. 2015, https://arxiv.org/abs/1501.07668, for the stiff and sloppy directions; the choice by input-only sensitivity inside the held-out folds is the product's) | accepted when the paired mean difference against B-lin is at most -3.0 points with the upper bound of its 95 percent bootstrap interval below 0 on a target and the other target is no worse than +1.0 point; otherwise killed with the numbers | `tests/test_hp500_gap_a_methods.py::test_adversarial_the_stiff_subspace_prediction_ignores_the_held_out_targets`, `tests/contracts/test_hp500_subspace.py::test_subspace_validates` |
| CA-3 | The multi-fidelity engine: y = rho engine + a + b css, ridge toward (rho, a, b) = (1, 0, 0) with the penalty from an inner leave-one-out, the engine at its shipped constants (Kennedy and O'Hagan 2000, https://tonyohagan.co.uk/academic/abs/techrep9.html); tested on throughput, power exploratory | the accept rule of CA-5 on throughput; the power row is labelled exploratory and carries no part of the verdict | `tests/test_hp500_gap_a_methods.py::test_adversarial_the_multifidelity_prediction_ignores_the_held_out_targets`, `tests/test_hp500_gap_a_methods.py::test_an_exploratory_target_carries_no_part_of_the_verdict` |
| CA-4 | The nested stack: B-lin, the line on css and f80 and the engine (each refit on the training surveys of the fold), weights on the simplex by the inner leave-one-out log predictive density with each member's inner residual variance (Yao et al. 2018, https://arxiv.org/abs/1704.02030); CrusherBayes enters only as an exploratory fourth member, because its document holds one posterior per survey, not one per inner fold | retained when its MAPE is at least 1.5 points below its best member's on a target and the largest L1 distance between two folds' weight vectors is at most 0.5; killed otherwise | `tests/test_hp500_gap_a_methods.py::test_adversarial_the_stack_prediction_and_weights_ignore_the_held_out_targets`, `tests/test_hp500_gap_a_methods.py::test_adversarial_each_clause_of_the_stack_rule_kills_alone` |

The bootstrap is the one of `comparison.py` (`numpy.random.default_rng(42).integers(0, n, size=(20000, n))`, the 2.5 and 97.5
percent quantiles), so the intervals print comparable to the comparison document's; the product's 20,000 resamples supersede the
10,000 of the research dossier. The result is the contract `hp500-subspace` (`data/derived/hp500/subspace.json`); requirements
GA-001 to GA-008 in `docs/design/features/gap-a-methods/`.

### The jaw tests with a varied feed

A second hold-out study, of the feed-dependent breakage operator against a mean, two regressions, ridge, partial least squares, a Gaussian process, the
engine's population balance and a stored pretrained tabular model, on 23 open laboratory jaw tests that differ in the size distribution of the feed
(Bortnowski, Ozdoba and Krol 2026, https://doi.org/10.5281/zenodo.21239431). The rule was written before any fit and the operator did not pass it
(`not_accepted`, for the product and for the specific energy); it is a reported negative and no claim, so it sits beside the ladder, not in it. The result
is the contract `jaw-tests-study` (`data/derived/jaw-tests/study.json`); requirements JT-001 to JT-012 in `docs/design/features/jaw-tests/`,
method card `docs/frameworks/22_feed-dependent-breakage/`.

## Cases

27 cases in five categories (`data-pipeline/pipeline/cases/`; the coverage matrix is [`docs/cases/README.md`](../cases/README.md)):

- Primary crushing: G01 and G02 (gyratory, hard run-of-mine and soft high-tonnage), J01 and J02 (jaw, hard run-of-mine and
  a trickle-fed medium ore).
- Secondary cone: S01 (the reference point, choke-fed at the capacity optimum; the default case), S02 (soft and coarse,
  below the optimum speed), S03 (hard, past the optimum: the throughput falls), S04 (hard run-of-mine at a wide setting), S05
  (fines-heavy, tight setting), S06 (trickle-fed, tight setting).
- Tertiary crushing: T01 and T02 (tertiary cone, fine feed; hard and closed), H01 and H02 (short-head, the finest product;
  hard and choke-fed).
- Controls: CP1 (pass-through: a setting wider than the feed's F80, a reduction ratio near 1, flagged), CI1 (invalid: a
  setting wider than the feed top size, flagged and marked invalid, never a confident number), CK1 (a synthetic control for
  absolute numbers; the product's absolute anchor is the calibrated HP500 lane, Rocha et al. 2024, and Duarte et al. 2021
  cannot serve as an anchor because it gives no throw, speed, ore properties or power and its size data are plots only).
- Real surveys: HP500-01 to HP500-10, the ten measured surveys of a Metso HP500 secondary cone at Minas Rio (Rocha et al.
  2024, CC BY 4.0), each at its measured setting and feed f80, scored against its measured throughput and power.

Every case states numeric expected ranges, enforced by `data-pipeline/pipeline/core/expect.py`, and its context (the
problem, the variables, how to read the views). Variants, computed live: the canonical setting, a tight setting (15 percent
lower) and an open setting (15 percent higher).

## Oracles

- Closed forms independent of the engine's numerics (`data-pipeline/pipeline/oracles.py`, `tests/test_oracles.py`): the
  Rosin-Rammler passing at the characteristic size equals 1 - 1/e; the Bond energy of a reduction from F80 to P80 by its
  closed form; the mass of every baked product sums to the feed's within the solver's closure.
- Parity: the Python engine is the reference of the TypeScript engine, point for point, to 1e-9 relative
  (`tests/test_crusher_engine.py`, `frontend/src/engine/reference.test.ts`).
- The measured surveys: the HP500 cases are scored against the measured throughput and power, out of sample, by
  CrusherCal (`data-pipeline/pipeline/hp500/loo.py`), with a constant-mean baseline and a label-shuffle control.
None of these is a model judging a model.

## Beyond the state of the art

- BS-2, CrusherBayes. Hypothesis: the calibration of Rocha et al. 2024 (https://doi.org/10.3390/min14090919) is a point fit; a
  Bayesian posterior over the engine's fitted scalars (the Andersen K1, K2 and K3, the t10 parameters, the capacity and power
  constants), together with an explicit model-form discrepancy term per target, gives a predictive distribution that is better
  calibrated and sharper than the residual band of CrusherCal (M10), and shows which parameters the ten surveys identify and
  which stay at their prior. Method: the engine is its own simulator (about 1.3 ms per evaluation, so no emulator); a likelihood
  on the measured throughput and power with a noise per target; a low-order discrepancy on the setting variables in the form
  of Kennedy and O'Hagan 2001 (https://doi.org/10.1111/1467-9868.00294), sampled with the moves of ter Braak 2006 (https://doi.org/10.1007/s11222-006-8769-1) and ter Braak and Vrugt 2008 (https://doi.org/10.1007/s11222-008-9104-9), in emcee (Foreman-Mackey et al. 2013, https://doi.org/10.1086/670067), whose stretch move (Goodman and Weare 2010, https://doi.org/10.2140/camcos.2010.5.65) was tried first and did not converge; weakly informative priors from the literature
  ranges; a differential-evolution ensemble sampler (gradient-free; ter Braak 2006, ter Braak and Vrugt 2008); posterior predictive intervals per held-out survey. Closest
  work and difference: general Bayesian calibration with discrepancy is Kennedy and O'Hagan 2001, and the confounding of
  calibration parameters with the discrepancy is treated by Arendt, Apley and Chen 2012 (https://doi.org/10.1115/1.4007390),
  Tuo and Wu 2015 (https://doi.org/10.1214/15-AOS1314) and Plumlee 2017, whose orthogonal discrepancy prior removes it
  (https://doi.org/10.1080/01621459.2016.1211016); the identifiability of a mill population balance is assessed by profile
  likelihood in Bhonsale, Stokbroekx and Van Impe 2020 (https://doi.org/10.1016/j.compchemeng.2020.107056). Duarte et al. 2021
  (https://doi.org/10.3390/min11111256) validate a least-squares cone-crusher calibration of the product size distribution on
  an industrial data set left out of the fit, with point estimates; Rocha et al. 2024 fit their model on the same ten surveys.
  The searches of 2026-10-28 and 2026-11-11 found no posterior of the fitted scalars of a crusher model, no predictive
  interval and no survey-by-survey held-out evaluation of crusher throughput and power (not exhaustive: Scopus and Web of
  Science were not searched; CAOS_MANAGE `wip/chancadem/beyond-sota-research-2026-10-28.md` section 3 and
  `wip/chancadem/r6-crusherbayes-ms-2026-11-10.md` section D1). What CrusherBayes adds: a Bayesian posterior with a
  structural discrepancy, a predictive distribution per held-out survey, strict leave-one-survey-out against eleven methods
  (the published throughput model of Rocha et al. among them), and the exact form of the confounding in this engine.
  Evaluation, stated before the run: strict leave-one-survey-out with the posterior refit without the held-out survey;
  scores the LOO MAPE of the posterior mean, the log predictive density, the nested 80 percent coverage and the mean band width,
  against B-lin, the backbone M0 and the free-form M2 of CrusherCal and the CrusherCal band; and a prior-against-posterior
  contraction table per parameter. Kill criterion: dropped as a predictor if (a) its power LOO MAPE is not below B-lin's
  (12.78 percent) by at least 3 points and it does not beat the backbone on throughput (12.09 percent) by the same margin, and
  (b) its nested coverage lies outside 0.7 to 0.9 or its band is wider than the CrusherCal band at equal coverage. Even then
  the identifiability table is the result and is reported, with the negative on power, as the rule requires. With n = 10, a
  difference below about 3 MAPE points is noise.
  Theory and virtual-plant study (0.14.000; CAOS_MANAGE `plans/chancadem/crusherbayes-theory-plan.md`, research
  `wip/chancadem/cbt-research-2026-11-19.md`): the question the ten surveys cannot answer, when the physics pays against an
  empirical regression, answered in closed form and on virtual plants with known truths. Given the scalars the predictive mean is
  least squares on the discrepancy regressors shrunk toward the engine's plane plus the engine's departure from it; its exact risk
  splits the gain into a shrinkage that fades with the number of surveys and a curvature term that persists and is positive only
  when the engine's curvature is aligned with the plant's and less than twice as large. Evaluation: 176 cells of 1,900 replicates
  (four virtual plants, four designs, n = 10 to 160, eleven predictors including the orthogonal prior of Plumlee 2017 and the
  scaled prior of Gu and Wang 2018, https://doi.org/10.1137/17M1159890), the theory against the simulation in every cell, a
  design study by expected information gain (Rainforth et al. 2024, https://doi.org/10.1214/23-STS915) and a simulation-based
  calibration of the sampler (Talts et al. 2018; Modrak et al. 2025, https://doi.org/10.1214/23-BA1404). Harness, analyses and
  summaries in `manuscripts/crusherbayes-theory/`; notebook `08-crusherbayes/04`; the manuscript is a second record of this
  method's results (product.json `manuscripts`).

CrusherCal (M10) is the evaluation protocol every method above is held to, not a proposal of its own (CAOS_MANAGE
`conventions/method-tiers-and-manuscripts.md` section 1): an out-of-sample validation of a calibrated crusher model on open industrial survey data, with a
  calibrated predictive band and pre-registered controls, run in the reader's browser. The state of the art it goes
  beyond: the HP500 model of Rocha et al. 2024 is fitted and judged in sample on the same ten surveys
  (https://doi.org/10.3390/min14090919), and the learned surrogates of comminution models (Koh et al. 2021,
  https://doi.org/10.1016/j.mineng.2021.107026) report no held-out industrial parity and no uncertainty. Evidence, from the
  committed `data/derived/hp500/loo.json`: the calibrated capacity backbone reproduces the measured throughput with a strict
  leave-one-survey-out MAPE of 12.09 percent, against 10.95 percent in sample for the same backbone (its capacity base
  fitted on all ten surveys, `loo.tph.leaky`), 11.55 percent for the engine at its shipped constants (`tph_parity`: the
  base-case capacity of 647 t/h comes from a Bruno simulation, so it fits nothing to the surveys) and
  18.29 percent for the constant-mean baseline; the label-shuffle control (25.04 percent) does not beat it; the 80 percent
  band's coverage is reported twice, in sample (0.90 on throughput, sigma taken from the same ten residuals) and nested out
  of sample (0.80 on throughput and 0.90 on power, sigma of each survey taken from the other nine only); and the bounded
  residual's failure to beat the backbone out of sample (13.45 percent) is reported as the pre-registered null it is. The
  paper's own in-sample error figure is not carried by this repository (its tables are figures and the publisher page could
  not be opened by the documenting sessions), so no comparison with a band of the paper is claimed: the held-out error
  is set beside the in-sample error of the same backbone computed here. The synthetic secondary-cone cases of the App
  carry the relative half-width of that band as a labelled lower bound (the held-out error of the same model family once
  calibrated, read from the committed document at run time); the other machine types have no measured data and show no
  band. Covered by level 2 and level 3 notebooks in each language (`notebooks/*/06-crushercal/`): CrusherCal is the
  evaluation protocol, not a proposed method, so it has no level 4 notebook.

## Deploy driver

GitHub Pages at chancadem.fasl-work.com: a static site with every artifact committed, no secret and no server, for a public
repository. The measurement behind it is the lane gate (every case is live-eligible) and the site size (21.9 MB of site files, 14.8 MB of it the self-hosted ONNX Runtime WASM, and 3.4 MB of artifacts, 3.1 MB of them the particle document with its replay files, [`measured-resources.md`](measured-resources.md)).
The target is written in `deploy/TARGET` and checked by `scripts/check_deploy_place.py`.

## Risks and kill criteria

- Risk: the two engines drift. Kill: the shared reference fails on either side (`tests/test_crusher_engine.py`,
  `frontend/src/engine/reference.test.ts`), and the parity test fails against the baked traces.
- Risk: a learned model is read as measured reality. Kill: every learned view is labelled with the model that answered and
  that it emulates the engine, the Benchmark reports its held-out error from the committed metrics, and the anomaly slot
  stands beside the rule-based envelope gate.
- Risk: the calibration leaks into the validation. Kill: CrusherCal refits every fitted scalar without the held-out survey
  (strict folds), reports the leaky folds beside it, and its label-shuffle control must not beat the backbone.
- Risk: an answer in the wrong units. Kill: the units gate (CONTRACT 3) in the bake and over the shipped artifacts, and
  `scripts/check_unit_constants.py` (CONTRACT 3b) over the engine's constants.
- Risk: a test rewrites the committed artifacts. Kill: the session guard in `tests/conftest.py` fails the run.
- Risk: the site looks right and is not (a blank drawing, a dead control, a broken deep link). Kill: the measured gate
  (`npm run gate`) fails before a deploy.
- Risk: a provider ships as if it were the product. Kill: readiness labels it on every view, and `scripts/check_skeleton.py`
  lists every row still on a provider.
- Kill criterion for the HP500 lane: if a re-transcription of Table A1 disagrees with the committed table, the lane is
  withdrawn from the release until the table is corrected.

## ADR fit

| ADR | Rule | Carried by |
|---|---|---|
| ADR-0054 | the committed artifacts are the evidence; the web replays them and re-runs only a light engine live | `data-pipeline/`, `docs/contracts/catalog.md`, the lane gate |
| ADR-0057 | two contracts, named stages, lanes; the product declares no package | `data-pipeline/`, `docs/contracts/catalog.md`; `product.json` `method_packages` is `[]` |
| ADR-0058 | architecture modal, five themed bilingual tabs | `frontend/src/architecture/`, validated by the shell on mount |
| ADR-0069 | every promised method one vertical implementation with its acceptance criterion | the Method ladder above, each criterion with its gate; the discrete element method is a vertical of its own from 0.15.000 (the package, the bake stage, the contract `dem-run`, the view, the notebooks) |
| ADR-0070 | Focus mode for the App: the workbench opens the open group of a case in the full viewport; `?focus=1`, Escape or the exit button returns to the same case, group and sub-view | `frontend/src/workbench/Workbench.tsx` (`focus`), `npm run gate` with `--require-focus` (G18); the App is a workbench (`product.json` has no `app` field) |
| ADR-0071 | the page is the viewport; one tab row; the instrument at least half the App route | the shell's `CaseWorkbench`; the gate (G5, G6) |
| ADR-0074 | CI runs cheap checks only; training and the bake are local | `.github/workflows/ci.yml`, `scripts/check_ci_budget.py` |
| ADR-0075 | every requirement names its gate | `docs/design/features/`, `scripts/check_sdd.py` |
| ADR-0078 | rules live in the base | shell 0.26.8 (pinned exactly) over template 0.15.019 (`.template-version`); no product re-implements them, and on adopting 0.26.0 the product dropped its hold of the callout band (known defect 65 fixed in the shell) |
| ADR-0080 | contract-first parallel delivery | `docs/contracts/`, `tests/contracts/`, `frontend/src/readiness/`, `scripts/check_contracts.py`, `scripts/check_readiness.py` |
