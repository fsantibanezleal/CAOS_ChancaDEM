# Changelog

All notable changes to ChancaDEM are documented here. Versions follow `MAJOR.MINOR.PATCH` as
`X.XX.XXX`. The project stays on `0.x` while the physics constants are illustrative / pending calibration to
open industrial data.

## [Unreleased]

- Changed: the three cases of the laboratory jaw run with the rolling spring of `crushdem` 0.13.0 (#205, DM-076): the constant torque of the earlier runs lost its hold on small loaded rocks by an amount
  that depends on the time step. The stored studies keep the case they ran. Contract `dem-run` 5.0.0.
- Added: every run of the laboratory jaw keeps the account of its energy (#211, DM-077), and the Particle simulation view shows where the joules of a kilogram went, breaking, friction, damping, rolling
  and what was left, beside the measured energy per kilogram (DM-078). A document whose account does not close is refused.
- Fixed: the spread between seeds at the finest feed was mostly the wait of one run (#212, DM-079). A run that stops with a rock locked in the chamber waits 40 strokes before it is called stalled, and
  its whole-run throughput and net power count them. The document of the replicates now also states such a run to its last passage and the spread with it (contract `dem-seed-replicates` 1.1.0), the view says
  so under its table, and the report states every such run. No reading of the held-out condition and no verdict of the three studies changes.
- Added: the technical report reads its rule on products made from a known operator (#209): none of the eight sets would have been accepted, not even with the known product itself in
  the operator's place, and the scatter of the real tests puts the least gain that could be seen at 0.41 points (18 percent). It also says why one setting of the population balance does
  not follow the feed: above about 16 mm nearly every particle is broken again, so six of the eight classes give the same product. A true gain of 10 percent would pass the first clause
  of the rule half of the time at any number of tests, and ten repeats of one feed in another laboratory jaw give a scale for the scatter that no model of the feed can remove. The errors of a
  test are linked: its fine classes miss together, so a whole test comes out finer or coarser than predicted, and the data do not say why. The report also states that the electrical record of the tests
  does not confirm the level of the specific energies their paper prints: one phase has the opposite sign in every running second, the logged total subtracts it, and the printed values are about 3.97 times that total. The methods are compared on the printed energies; run again on the
  energies of that record, in two readings, the conclusions hold and the order of the methods that lie close together does not.
- Fixed: the README, the pipeline guide and four pages of `docs/` said that the release bake takes about 5 seconds and writes two or four HP500 documents. It takes about 23 minutes, nearly
  all of it the sampler of CrusherBayes, and writes five. `data-pipeline/README.md` lists every command and module, the study of the jaw tests and the particle simulation included. `data/README.md` and
  the lesson on the case matrix also said two and three.
- Fixed: the table of the predictive bands on the Benchmark page was wider than the page in Spanish at 1280 px and its caption was cut; its column names now wrap.
- Added: notebook `07-learned-models/04` (English and Spanish), the feed-dependent breakage operator on the open jaw tests worked by hand and held out,
  and the reason the operator is not accepted; `notebooks/coverage.json` maps the three jaw contracts to it. Made-up operators of known strength, at the noise of the real tests, show that
  even a model without error meets the two clauses of one test out in only 4 of ten studies of this size when the interaction is as spread as the linear effect; a table of your own is held out with two simple rivals.
- Added: the Benchmark page shows the jaw tests with a varied feed (JT-011, JT-012): the outcome of the written rule clause by clause (not accepted), the errors
  of every method under both protocols, the comparison, the ablations and the left-out test apart, and the predicted against the measured product of any test.
- Added: the hold-out study of 23 open laboratory jaw tests with a varied feed (Bortnowski, Ozdoba and Krol 2026, CC BY 4.0): the table and contracts
  `jaw-test`, `jaw-tests-external` and `jaw-tests-study` 1.0.0, `run.py jaw-tests` (also part of `run.py all`) and `data/derived/jaw-tests/study.json`,
  with every method's predictions in both protocols and the choices of every fold. The proposed feed-dependent breakage operator did not pass the rule
  written before any fit (`not_accepted`). Contract `api` 1.1.0 (three components for the type generator, no route change).
- Added: `pipeline/dem/emulator_fit.py` (#204, DM-074 and DM-075), the fit of the emulators for the next history matching: at least 48 climbs of the likelihood and three of them within 0.01 of the best, and the
  region stated with the least and the most candidates over every fit the runs do not tell apart from the best. Agreement alone accepts a value below the best on the runs of the size-law study. The two published studies keep the fit
  they were made with, and no document changes.

## [0.21.000] · 2026-12-24

- Changed: shell 0.26.8. Only its gate changes; the components and their styles are those of 0.26.7.
- Changed: `vite` 8.3.7 (#203), which closes the advisory GHSA-p4f5-76q4-ffq7 on development servers exposed to the network. The local scripts of this repository serve on the loopback address and the site is static files, so neither was exposed.
- Added: the history-matching section of the Particle simulation view shows the replicates over seeds when the build holds them and they repeat the study on screen (#193, DM-067 and DM-068):
  the result, the spread between seeds per feed, every parameter set at every seed with its mean against the held-out condition, the calibration region read with the spread and the confirmation.
- Added: `run.py seed-replicates` (#193, DM-060 and DM-061) runs the points of an analysed wave of the history matching again with other seeds and
  writes them beside the wave files, with the wave's own runs and every ratio to the measurement.
- Added: `seed_readings` (#193, DM-062) reads the replicates: the variance between seeds at each feed with its 95 percent interval, the held-out condition
  on the geometric mean of each point's runs, and the calibration region with the measured spread as the emulators' noise and as a term of the
  implausibility; the points that meet run again with seeds 4, 5 and 6 (`seed-replicates --confirm`, DM-063) and those runs alone confirm or refuse
  them. `history_match.fit_gp` and `analyse` take that spread as an option; without it their results are bit-for-bit the same.
- Added: `run.py seed-replicates --document` (#193, DM-064 to DM-066) writes `dem/seed-replicates.json`, the readings of the replicates over seeds with
  every run they rest on (contract `dem-seed-replicates` 1.0.0); the index lists it when it exists and readiness states it.
- Changed: the documents, the App and the technical report say that the chamber the source paper draws is not the simulated one (#197). The paper prints no nip angle; its section of the
  machine shows plates 32 to 35 degrees apart, partly curved and grooved, where every run so far has two flat plates, at an assumed 20 degrees in the product's three cases and between 15 and 25 in both history matchings.
  Contract `dem-run` 4.0.2 (patch): its description states which chamber is simulated; no field, type or bound changes. Notebooks 09-01, 09-03 and 09-04 state it too.
- Added: notebook 09-05 (en, es) works the replicates over seeds (#193): what a seed draws, the variance between seeds built from the runs with its
  interval, the held-out condition on geometric means and on the new seeds, the region read with the measured spread, where the pooled variance
  breaks and how to plan replicates.
- Added: `run.py seed-replicates --calibration-check` and `--step-check` (#193, DM-071 and DM-072) run a confirmed point at the calibration feed and, at both finer feeds, with
  half the time step. The confirmed point is outside the acceptance box at the calibration feed and with half the step it fails the held-out condition at 31.5/26.5 mm. The document keeps the outcome
  of its rule and the App says that it does not stand.
- Changed: the App, the method cards 07 and 21, notebooks 09-01 and 09-05 and the technical report say what the rolling resistance of `crushdem` 0.11.0 does to small loaded spheres, and that
  every particle run of this product so far was made with it (#193, DM-073).
- Added: `make_emulator_fit.py` and the table it writes in the report (#193, #204). The study's emulators were fitted by a climb that stops below the maximum of the likelihood: with a longer one the
  region still nearly doubles when the spread between seeds is held, and the number of candidates in the acceptance box does not hold. No conclusion rests on that number, in the report or in notebook 09-05.
- Added: `make_spin_step.py`, the equation of the step that keeps the spin of a loaded sphere and its table in the report (#193). A low restitution asks for a smaller step than the package's default: at the overlap
  limit the step of the case is too large for 28 of the 45 settings of the seven-parameter study and 27 of the 45 of the size-law study, half of it is too large for none, and the product's three cases stay inside the limit.
- Added: `make_seed_replicates.py` (#193) writes the report's macros, tables and figure on the replicates over seeds from that document, and nothing while its
  result is pending or it repeats another study.

## [0.20.000] · 2026-12-23

- Added: the size-law study is released (#185, #187): the six wave files, their product readings and `dem/history-match-size-law.json`. Its result is `killed`. Two
  runs fall inside the acceptance box at the 63/52 mm feed, three points meet the held-out condition at each finer feed, and none meets it at both. The technical report
  states the study, what fails at each point and how narrow it is, in the results, the discussion and the conclusions.
- Added: notebook 09-04 (en, es) works the size-law study beside the seven-parameter one (#187): the law with the contact of the product's case,
  the eight-parameter document, the runs of both studies against the box, the survivors by size exponent, the held-out points at both finer feeds,
  the four kills and the outcome, and what the two studies teach; its opening, objectives, results and summary state both.
- Added: the product size of the runs of both history matchings beside the measured curve of their feed (#196, DM-069). `run.py history-match --products` reads the
  stored runs of a study and writes `products.json` beside its wave files, and `make_run_products.py` states it in the technical report with a table and a figure. In
  every run that completed or drained the product is coarser than the measured one at every sieve, the two runs inside the acceptance box included. No
  verdict changes: the rules were written on throughput, power and energy. The card of each study says so in the app.
- Changed: contract `hp500-subspace` 2.0.0 (major, #191): the four method ids name what each method is (`A5_subspace` is now
  `stiff_subspace`, `A3_multifidelity` is `multifidelity_discrepancy`, `A4_stack` is `nested_stack`, `A4_stack_crusherbayes` is
  `nested_stack_crusherbayes`) and the `rule` value `accept_vs_blin` is `accept_vs_setting_line` (`chancadem.hp500.subspace/v2`),
  in the schema, the producer, the baked document, the Benchmark view, the report tables and the two notebooks. No number changes.
- Fixed: the headers of the history-matching, model-card, rule and subspace tables, and of the K1 and K2 columns of the Methodology's classification table,
  stand on the side of the cells under them (WK-005, #194): a rule written for the verdict tables reached every table of their card. `npm run check:story` now
  measures the header alignment of every table of the App and the pages. The history-matching section joins the two held-out feeds with a word, not a slash.
- Fixed: on a phone the particle view opens on the jaw (#187): under 900 px the stage stands before the choice of the feed, the player and the note, which
  took 380 px and left no drawing on the first screen.
- Fixed: the survey choice of the Benchmark page names each survey (`HP500-01`), as its tables and the App do (#199). It showed the number alone, on chips 30 px wide.
- Fixed: in Spanish the last step of the story had a second line under its headline at 1280 px, which left the stage and its panel 77.5 percent of the viewport,
  under the floor of 80 percent (SH-022, #187). The line is shorter, and `npm run check:story` measures the share of every step in both languages.
- Changed: the tests of the size-law study read a planted study of their own (`tests/fixtures/dem/history-match-size-law-planted.json`), so the released
  document can take its place in the provider tree; the list of indexed files in `tests/test_pipeline_smoke.py` knows that document (#187).
- Fixed: the report and notebook 09-04 name the closest calibration run among those that completed or drained, which is how the document picks it, and the app says the
  same of the seven-parameter study (#187). The report prints no requirement id and sets no words in math mode (RM-019), and its statements about earlier runs name the
  package version they were made with.
- Fixed: the README, the overview, the method cards and the Methodology citation describe this release (#195): the pinned `crushdem`, the nineteen methods of the
  design document, the notebook topics, how the site is deployed, and two throughputs of the particle card that predate the count of escaped mass (819.5 and
  1221.2 kg/h, not 820.0 and 1221.4). Added: a method card for the history matching, and `tests/test_documentation_facts.py`, which holds these documents to the
  pins, the design document and the committed data (RM-016 to RM-018).
- Fixed: `scripts/ci_local.py` prints the result of each step as it ends (#199), so a run that is cut before its summary still names what failed. The step of
  `ci.yml` that compares a push with the commit before it no longer turns a complete clone shallow when it runs locally.
- Fixed: `scripts/ci_local.py` reads the branch conditions of `ci.yml` (#190): a step or job whose `if:` is a conjunction that starts with
  `github.ref == 'refs/heads/<branch>'` is skipped on any other branch, as in CI (the main-only Pages steps ran on every branch and failed for want of
  `$GITHUB_ENV`), and the `KEY=VALUE` lines a step writes to `$GITHUB_ENV` reach the steps after it. Tests in `tests/test_ci_local.py`.
- Changed: contract `dem-history-match` 1.1.1 (patch): the descriptions of the schema and of `verdict` name the two studies by
  their package and parameters, without the coordination plan's wording, which the technical report's field table reproduced;
  the report's contract tables are regenerated (1.1.1). No field, type, bound or enum changes.
- Added: `make_history_match.py` writes the size-law study's macros, tables and figures for the technical report (#187): from `dem/history-match-size-law.json`
  and its wave files, `numbers-history-match-size-law.tex` (macros `\hmsl...`, among them kill 4, the edge reading and the range of the size exponent),
  `tab-hmsl-{space,region,runs,held,outcome,edges,signal,sensitivity,design}.tex` (the held-out table with a size-exponent column, the outcome table with kill 4
  and the edge reading, the design table with each wave's method and, after an empty region, its fallback source and pool), `fig-hmsl-region.pdf` and
  `fig-hmsl-plane.pdf`, and `tab-hm-studies.tex` that sets the two studies side by side; nothing of it is written while the document is absent or pending,
  and the seven-parameter outputs are byte-identical.
- Added: the size-law study in the Particle simulation view (DM-058, #185): when the build holds `dem/history-match-size-law.json` the history-matching
  section offers the two studies by name, the size-law one first, and shows for it kill 4, the edge reading (each point meeting both feeds with its size
  exponent against the threshold), the result `at_edge` said as not an acceptance, the eighth parameter in its scope sentence, a size-exponent column in the
  held-out table and a note when a calibration wave drew from an empty region; without the document the section is unchanged.
- Added: the design of a calibration wave after an empty region (DM-057, #185): when the region of wave 1 to 3 is empty under the primary
  rule, the next wave is drawn by the maximin rule from the candidates the rule of 2026-12-12 admits and the choke screen keeps, or from the 1,000 candidates of
  least primary implausibility, and its design (`empty_region_fallback`) states the source, the pool and the counts; held-out waves, wave 5 and the verdict
  readings are unchanged and a non-empty region designs as before.
- Added: the size-law study's document (`run.py history-match --document --space size-law` writes `dem/history-match-size-law.json`):
  the eight parameters, kill 4 `size_law_not_carrying`, the edge reading and the result `at_edge`, under the contract
  `dem-history-match` 1.1.0; the index lists it when it exists and readiness of the row goes `stale` for either document of another
  version; the seven-parameter document is byte-identical (DM-054 to DM-056, #185).
- Added: the size-law space of the history-matching tool (`run.py history-match --space size-law`): the seven parameters and
  `size_exponent`, the exponent of the size law of the fracture energy, over 1.30 to 2.30, in a runs folder of its own
  (DM-051 to DM-053, #185). Changed: `crushdem` 0.11.0 (the release that adds `Settings.size_exponent`, CD-030); the
  seven-parameter space, its run keys and its wave files are unchanged.
- Added: the technical report's method subsection on the size-law study (`sec:m-hm-sl`, #187): the size law of the fracture energy and its refit through the two
  coarse classes, the range of the exponent and why it starts where it does, the protocol shared with the seven-parameter study, kill 4 and the edge reading
  written before the runs, the design of a calibration wave after an empty region and its measured reason, the calibration loop (`alg:hm-sl`) and the check that
  `crushdem` 0.11.0 reproduces the run w03-p7 at the released exponent; every number is a generated macro.

## [0.19.001] · 2026-12-17

The base moves to template 0.15.019 and shell 0.26.7 (#171). No method, data source or result changes. The release bake
changes only the release stamps, compared with `compare_bake.py`. The technical report stays at 0.19.000.

- CI builds the site once and deploys that build from the same run. The checks job installs, builds, tests and, on main,
  uploads the Pages artifact. The deploy job calls the Pages workflow, which deploys it and checks the live site.
- New guards from the template: local CI steps (`scripts/ci_local.py`, with an optional pre-push hook), contract
  normalization in the type generator, the patched code-generation adapter, typed binary content, named JS gates, the
  live-domain check and the notebook root manifests (NB-095). The notebook bar refuses placeholders (NB-094).
- Shell 0.26.7: a keyboard-selected record stays selected when records share a plotted coordinate. Contained story
  stages stay inside tablet viewports. Callout values and units wrap instead of truncating.
- The HP500 comparison requirements move from CT-043 and CT-044 to CT-047 and CT-048. The template now uses CT-043 to
  CT-046.
- react-router 8.5.5, playwright 1.66.0, the minimatch override at 11.0.10, and Node ^22.22.0 or newer on the 22 line.

## [0.19.000] · 2026-12-16

Two studies held to rules written before their runs: the three reparameterisations of the engine against the setting-only line
(#134, #157), all rejected on the ten surveys, and the history matching of seven open parameters of the laboratory-jaw particle
simulation (#135, #141, #146, #156), whose rule neither accepts nor rejects it. The particle runs move to `crushdem` 0.10.0 and the
release bake builds the history-matching document (#158).

### Added

- History matching of the laboratory-jaw particle simulation (#135; requirements DM-035 to DM-041):
  `data-pipeline/pipeline/dem/history_match.py` and the command `python data-pipeline/run.py history-match --wave N --runs <folder>
  --feed 63/52 --jobs 9 --threads 1 [--design-only]`. It designs waves of nine runs over seven parameters of `crushdem` 0.10.0
  (a maximin Latin hypercube, then points drawn from the non-implausible region of the previous wave's emulator), runs them as the
  product's case through the product's own run path (the seven values are part of the key a stored run is found by), fits a Gaussian
  process per output in numpy (the logarithm of the whole-run throughput and of the whole-run net power over the measured values),
  scores every point by its implausibility against the measurement and writes one JSON file per wave. It runs no study by itself.
  Guide: `docs/guides/01_precompute-pipeline.md`.
- The failed-run rule of the history matching (#141; requirement DM-042): a run that stalled or reached the stroke limit enters the
  emulator with its whole-run figures, as drained when its batch passed at least 99 percent of its mass and as choked (its throughput an
  upper bound, marked in the wave file) below that; a contact overflow is run again once with the package's `max_contacts` at 64; a worker
  error never enters. Every calibration wave file states the region under this rule and under the earlier one (completed runs only).
- The choke screen of the history matching (#146; requirement DM-043), the primary rule from wave 4: a choked run is no longer a value
  of the throughput and power emulators (two runs of wave 3 that passed almost nothing raised the throughput emulator's signal variance
  from 0.39 to 4.0 and the region grew wave by wave); a least-squares Gaussian-process classifier on labels +1 (complete or drained) and
  -1 (choked) rules out the candidates it predicts below 0. Each calibration wave file states the region under the three rules.

- The history-matching document (#156; requirements DM-044 to DM-047, contract `dem-history-match` 1.0.0): `python data-pipeline/run.py
  history-match --document --runs <folder> [--output <root>]` builds `data/derived/dem/history-match.json` from the wave files, reading
  them only (no run, no design, nothing written into the folder; the same bytes for the same files). It states the parameters, the
  measurement of each feed, every calibration and held-out wave and the verdict against the rules written before the runs, clause by
  clause with its evidence (`in_box` 2,572 of 26,157 survivors; the held-out condition met at 31.5/26.5 mm by p2 and at 16/13.2 mm by
  p1, p7 and p8, so by no point at both; no kill fired; the result is `neither`). A missing wave file makes the result `pending`; no wave
  file at all makes the command refuse with exit code 3. The command also lists the document in the `files` of the index of its root
  when that index exists, and the bake's index lists it whenever it is present (requirement DM-049), so the web finds it.
  Guide: `docs/guides/01_precompute-pipeline.md`.
  The view "Particle simulation" shows it below its own content (requirement DM-048): the verdict said plainly, neither accepted nor killed, with each clause
  and each kill and its evidence; the share of the candidates that are not implausible by calibration wave under the three failed-run rules; the
  calibration runs and the held-out points in the plane of the throughput ratio and the net power ratio (logarithmic axes) with the acceptance
  box, the held-out limits and a mark per entry (complete, drained, choked); and the table of the nine held-out points at both feeds with the
  condition met or not, in English and Spanish, every number read from the document (`frontend/src/views/demHistoryMatch.tsx`,
  `demHistoryMatchModel.ts`; layout rule H1 in `dem.rules.mjs`, measured by `dem.browser.mjs`).
  The teaching and the report of the history matching (#156): the notebook pair `09-discrete-element/04-history-matching-held-out` (level 3,
  English and Spanish, 28 notebooks per language) teaches the emulators, the implausibility, the choke screen, the three failed-run rules and the
  held-out test on the committed document without running a particle simulation, and states the negative result (`neither`) without calling the
  model calibrated; the technical report gains the method (`sec:m-hm`), the protocol, the results with the data of
  `figures/make_history_match.py`, a discussion subsection (a size law of the fracture energy is named as planned only, not run) and the
  `dem-history-match` contract in its data section and appendix; `product.json` lists the notebook's pipeline functions as method entry points.

- Gap A of the HP500 lane, held to the setting-only line (#134): the stiff-subspace engine, the multi-fidelity engine and the
  nested stack, run under the strict leave-one-survey-out and the comparison's paired bootstrap (seed 42, 20,000 resamples) with
  the accept and kill rules of the plan written before the run. The contract `hp500-subspace` 1.0.0
  (`data/derived/hp500/subspace.json`, `python data-pipeline/run.py subspace`, about 90 s) holds per method and target the
  ten predictions, the paired difference with its interval, the choices of every fold (k, the ridge penalty, the weights) and
  the verdict. The three methods are killed by the written rules: none moves a target by 3 points below the line with the
  interval's upper bound under 0, and the stack's weights are unstable between folds. The stack with CrusherBayes as a fourth
  member is reported as exploratory and not judged, because that document's predictions of a training survey were fitted with
  the held-out survey. The SDD records the candidates and requirements GA-001 to GA-008.
- The Implementation page's table of contracts, the readiness rows and their tests carry the new row. The result is taught and reported (#134):
  the notebook `06-crushercal/05-three-reparameterisations-held-out` (both languages, level 3: identifiability and the singular value
  decomposition, the three methods refit inside a fold, the paired design and the rule written beforehand, the live refit checked against
  the document, where the methods break, and using them on your own surveys) maps `hp500-subspace` in `notebooks/coverage.json`; the
  technical report gains the methods subsection, the protocol and decision rule, the results with three figures and three tables, a
  discussion paragraph and the contract's data section (`manuscripts/comminution-studio/coverage.json` maps `hp500-subspace`), all read
  from the document by `figures/make_subspace.py`; the outputs of `01-getting-started/02-case-matrix-and-replay` (both languages) are
  re-executed and count the catalog's contracts again. `product.json` lists the new entry points for the notebook gate.

- The held-out test of the three reparameterisations of the engine on the Benchmark page (#157; requirement GA-009, catalog row
  `hp500-subspace`): a section after the comparison shows, in English and Spanish and from `data/derived/hp500/subspace.json` alone,
  the sentence of the verdict (none of the three beats the setting-only line B-lin by the rule written before the run), each method with
  its verdict, the conditions it failed and the document's own basis, two charts of the paired difference with its 95 percent interval
  against the zero line and the -3.0 point threshold, the error of each method beside B-lin's, the written rule condition by condition,
  the stack's members and weights, and the stack with CrusherBayes apart, labelled as not judged and with no verdict. A document that is
  absent shows the readiness state of its row and nothing else. The figures come from pure functions of
  `frontend/src/content/benchmark/gapAModel.ts`, tested on the committed document and on planted ones.

### Changed

- The `crushdem` pin moves from 0.9.1 to 0.10.0 in `requirements-precompute.txt`, the SDD technology table,
  `notebooks/requirements.txt` and the install cell and metadata of the six particle notebooks, which are executed again on 0.10.0.
  The runs of the settings the product names run as in 0.9.1 (the package's released-path tests), but the stored raw records are
  keyed by the bytes of the installed package, so the stored runs of release 0.18.000 no longer match: the next release bake runs the nine
  particle runs again (about 7 hours on nine cores), and the document is read from them as before. The nine runs of this release
  took 60,358 s summed and 244 minutes of wall clock with `--jobs 9 --threads 1`; their document equals that of 0.18.000 but for
  the package version, and the replay frames are the same byte for byte (`docs/design/measured-resources.md`).
- The technical report 0.19.000: the abstract, the contributions and the conclusions state the reparameterisations of the engine
  and the history matching; its tables, macros and the dataflow figure are regenerated from the release bake (1,400.6 s, peak
  1,471.3 MB); process vocabulary is removed from its text (the outcome table of the history matching is `tab-hm-outcome`); the
  edges table of the history matching fits the text width; `make_subspace.py` no longer names the setting-only line twice in the
  appendix schema table.

### Fixed

- The release bake builds the history-matching document (#158; requirement DM-050). No step of the generation workflow built
  `dem/history-match.json`, so the release bake of 0.19.000 was refused after 1,400 s at `Partial stage: data/derived/dem/history-match.json`.
  The six analysed wave files the document reads are committed in `data/examples/history-match/` (about 134 kB; the raw run records
  stay in the data root) and listed as stage inputs, and the workflow builds the document from them after the particle document. The
  committed wave files rebuild the committed document byte for byte but for its release stamp. The document command also rewrites
  the readiness record of a tree that has an index, as every other command of the bake does (DM-049); before, the staged readiness
  still said `missing` for the document and the second release bake was refused at `readiness: stale`.
- Running a history-matching wave again (#148) goes straight to the stored rerun of a point that overflowed its contacts; before, the
  point was simulated from the start until it overflowed again, because a run that ends in a worker error is not stored.
- The thread guidance of the 16/13.2 mm runs (#152): the guide and the `--threads` help said those runs need 16 threads; they say now
  that threads change only the wall time and pay only on an otherwise idle machine, with the measurement on a loaded one (two runs of
  16 threads stalled at a 10-hour timeout; nine runs of 1 thread reach stroke 5 in 233 to 273 s).

## [0.18.000] · 2026-12-08

The particle runs on `crushdem` 0.9.1 (#125): a sphere that leaves the jaw over its walls is counted apart and never as product,
and the run fed at a rate states the share of its rate the chamber kept.

### Added

- The nine particle runs again on `crushdem` 0.9.1 (their stored records are keyed by the package's bytes) and the document
  baked from them through `scripts/local/02_generate-data --release`. Five of the nine runs had escapes: 8 spheres and 2.76 g
  over the nine runs, at most 3 spheres and 1.70 g in one (the third case at 63/52 mm), each removed as before and now outside
  the product and the throughput. The coarse run of the product's case has the one sphere issue CAOS_CrushDEM#22 saw thrown
  over the fixed plate (0.18 g). The window throughputs are lower by at most 0.06 percent (819.98 to 819.50 kg/h, the third case
  at 63/52 mm), the product P80 and the net power do not change, and the trajectories, and so the three replay files, are byte
  for byte those of 0.17.000. The release first ran on `crushdem` 0.9.0, whose rule took a sphere for an escape by where it
  crossed the discharge plane; the frames showed that most of the 73 spheres it counted were fragments thrown sideways out of
  the opening, which are product, so the package decides an escape by the walls' enclosure since 0.9.1 (CAOS_CrushDEM#38) and
  the runs were made again on it. The third case kept up with its rate at the three feeds (rate ratio 1.026, 0.947 and 1.001),
  so its three throughput verdicts stay `imposed`; none is `held_back`. The decisions are those of 0.17.000.
- `CITATION.cff`, the software's citation with its concept DOI, held to `VERSION` by `scripts/check_version_coherence.py`.

### Changed

- `dem-run` 4.0.1 (`chancadem.dem.run/v4`; 4.0.0 with the escape keys described by the rule of `crushdem` 0.9.0): every simulation block and each of its attempts states the spheres and the mass
  the package removed for leaving the jaw over the hopper walls instead of through its discharge opening (`escaped_spheres`,
  `escaped_kg`; they are never product, and a record made before `crushdem` 0.9.0 is refused when the document is built).
  Every simulation block states the ratio of its throughput to the rate its feed was given and whether the chamber kept up
  (`rate_ratio`, `kept_up`; kept up is at least 1 minus the throughput band, the boundary included). The third case's
  throughput verdict is `imposed` when the chamber kept up and `held_back` (basis `feed_rate_held_back`) when the level held
  the feed back, the relative error stated and no band decision, never `met` or `not met` (DM-032, DM-033).
- The particle view says a held-back verdict with a word, a mark and a basis of its own in English and Spanish, counts it
  apart in the card of the third case, says on the throughput chart that the chamber did not take the set rate, and states
  under the stage the spheres that left over the walls and are not product when any run of the selected feed has any
  (DM-034). The method page counts the held-back verdicts and the escaped spheres of the nine runs.

## [0.17.000] · 2026-12-07

The particle simulation on `crushdem` 0.8.0: every batch fed by level, a third case fed at the measured rate, and every run
complete (#119).

### Added

- A third case of the particle simulation, `fed_at_measured_rate`: the product's case with its batch released at the measured
  throughput of each feed class, a second calibration named as one. Its throughput is set by its feed and carries the verdict
  `imposed`, never a prediction; its net power and product are compared and held out, and its decisions are counted apart.
  It keeps up with its rate at the three feeds, its hold-up bounded (at most 0.49, 0.28 and 0.51 kg against 2.34, 2.18 and
  2.21 kg in the product's case); its window throughput is 820.0 kg/h against 798.7 set, 887.2 against 937.2 (5.3 percent
  below, inside one standard error) and 1221.4 against 1220.4, and its energy per kilogram is 192, 200 and 55 J/kg against 1533, 636 and 397 J/kg
  measured: fed as slowly as the paper's machine, the model's jaw does a small part of the measured work.
- Contract `dem-run` 3.0.0: the third case, the feed of every run (level, rate, the services the level held back), the model's
  sources as reader texts without code names; readiness counts nine runs and names any incomplete one by case and point.
- The view of the particle simulation draws the third case (a hollow square, its imposed verdict with its own word and mark,
  its block of decisions, the model's third column, the feed line and the state of the three runs), both languages.
  The model card gives each case a third of the table at 900 px and wider; on a phone its rows stack, and the view's
  browser check measures that no number of the model card or the verdict tables breaks across lines (the measured gate
  found every number of the card broken at 390 px when the desktop rule applied there too).
- Notebooks of the particle topic: notebook 02 teaches how the batch enters the chamber (the level, the slab, the outlet-to-bead
  ratio after Zuriguel et al. 2005, the rate's credit and its half-sphere bound) with live cells, and notebook 03 reads the
  third case; every number a reading quotes is printed by a cell above it. The live runs of notebook 02 pass the product's
  wall-time limit (`P.MAX_WALL_S`, set so that it never binds), so a run never depends on the machine: a limit of 900 s stopped
  its 1 kg run at stroke 8 on a loaded machine.

### Changed

- `crushdem` 0.8.0, pinned exactly with its `jit` extra for the pipeline and the notebooks (from 0.7.0): every case feeds by
  level to the top of the plates, the level chosen by the package's study of the feed by a rule written before its runs. The
  nine runs complete and the document is `available` (the local workflow declares `api` its only readiness exception), where on 0.7.0 the second case's coarse run stalled with three spheres
  arched at the throat. The product's case passes 2649, 2482 and 2739 kg/h (2620, 2523 and 2828 fed at once): it moves by
  less than the spread of the coarse seeds and its one met verdict, the net power at the middle feed, stays met.
- The replay encoding reaches three gapes beyond the opening and the cheeks below the plates: the first bake of the nine runs
  stopped on a fragment thrown to y -175.1 mm; the ranges stay fixed from the geometry and nothing is clipped. A fragment of the
  coarse run is thrown above the hopper's walls and lands behind the fixed plate, where the package counts it as product
  (CAOS_CrushDEM#22, about 0.18 g of the batch); the view crops the section to the highest sphere, so it is drawn.
- The Methodology, the particle framework card, the validation page of the feature, the overview and the precompute guide read
  the nine runs, the third case and the study of the feed; the run times of the nine runs are those of the release bake.

- Zoom is off on every chart that carries callouts (the product view's gradation and passes, the campaign, the comparison of
  methods, and the story's solve, compare and operate steps), with the reason printed under the plot: the shell re-ranges a
  chart's y axis on a zoom of x and publishes only its x range (CAOS_APP_SHELL#245), so after a zoom every callout pointed at a
  wrong value. Measured by the new browser check `zoom` of `src/views/showcase.browser.mjs`: on 0.16.001 all 42 leaders of the
  seven charts missed their points after a brush zoom, by 6 px to thousands of px; now 169 zoom and anchor checks pass with the
  worst anchor at 1.5 and 1.8 px in two runs. Zoom returns when the shell publishes its y range (#117).
- The operating knobs of the App's rail re-render only when their own props change: one memoized group with bounds memoized on
  the case's parameters and one stable setter, where every knob was rebuilt on each loading state of the workbench. Measured on
  the first knob at 390x844 with a 4x CPU throttle, two loads each: 23 attribute writes in six re-renders on 0.16.001, 8 in two
  now (the case's bounds arriving, then the knob's own enabling), none after the first 1.8 s; this was the motion the release
  gate's at-rest check read once on `/app` in the live gate of 0.16.001 (#118).
- The product's browser checks (`check:story`, the particle view's, the showcase's and the story-mode check) launch the full
  Chromium build in its headless mode instead of the headless shell: on the default device the headless shell stopped sending
  the first request of a new browser context after three to five contexts, where the full build loaded 20 of 20.
- `scripts/run_notebooks.py --cell-timeout S` sets the seconds one cell may take (600 by default). On a loaded machine the
  live particle cells of topic 09 run on one thread (`NUMBA_NUM_THREADS=1`): with four, the package's OpenMP pool waited at its
  barrier for threads the machine did not schedule, and one live 0.2 kg run passed 2400 s, where on one thread it took 605 s.
- The technical report reads the laboratory jaw at the nine runs of crushdem 0.8.0, with the record of the package's feed study,
  the third case judged against its rate and the measurement, and the resources measured on this release (among them a second
  bake of the nine particle runs from no stored run, whose raw records and replay files equal the release's byte for byte). A
  reader other than its writer read it three times and every finding was applied before its Zenodo version; it is deposited as
  version 0.17.000 (https://doi.org/10.5281/zenodo.24912023), 139 pages, and `product.json` names that version.

### Fixed

- The story's comparison chart on a phone keeps a plot in a wide font: the phone fit reserved the callout band plus a fixed
  160 px for the drawing, and at 390 px with a wider typeface the chart's key and readout took all of it, so the plot was 0 px
  tall and never drawn (the shell gate's G7 on the Compare step). The fit now reserves the band plus what the chart's own parts
  measure (its axis title, key, foot and readout) and a plot of 100 px; in the product's own font nothing moves.
- The particle view's number-break rule no longer reads a reference as a number: the story check failed on the DOI of Zuriguel
  et al. (2005), whose digits wrap with the link. A token inside a word that is a URL or a DOI is skipped, with a unit test.

## [0.16.001] · 2026-12-02

The base of 2026-12-02: template 0.15.017 and shell 0.26.4. No method, data, result or view of the product changes.

### Changed

- Template 0.15.017 adopted (from 0.15.016), its base files taken verbatim: the notebook guard refuses a control character
  hidden by a JSON escape in a notebook's source, a level 3 notebook may name established published methods beside the current
  ones, the design-document guard validates the executive view against the schema of the pinned shell, and a test session is
  judged on what it changed in the committed artifacts since it started.
- Shell `@fasl-work/caos-app-shell` 0.26.4, pinned exactly (from 0.26.3): the executive schema 2.1.0, in which a cause may
  state an unquantified contribution with a note in both languages. The product's executive view states a share for each of
  its causes and is unchanged.
- The documents of the bake are stamped with this release (the models, the 27 cases, the four HP500 documents, the particle
  document rebuilt from the stored runs, the provider tree): a key-by-key comparison with the documents of 0.16.000 finds 53
  values that differ in 49 documents, every one a release stamp, and no model or replay file changed by a byte. The ten
  notebooks that print the release label are re-executed (one line each). The technical report stays at 0.16.000 and
  describes the artifacts of that tag.

### Fixed

- `docs/design/measured-resources.md` gave the story check 1,511 drawing checks, the count of an earlier run; the run on the
  release build of 0.16.000 counted 2,599, as does the run on this release.

## [0.16.000] · 2026-12-02

A study of what the particle simulation of the laboratory jaw did not reproduce in 0.15.000, the changes of the model it led to,
and the result with them, stated as it is: the runs now stay inside the contact law and the comparison with the measurement did
not improve.

### Changed

- The particle simulation runs on `crushdem` 0.7.0 with three changes of its model, made after the results of 0.15.000 were
  known and none selected by its effect on a throughput, a power or a product of the jaw (the stiffness and the failure overlap from the paper's single-particle
  data, the rule for pieces under load from an energy balance; the package's study, `docs/STUDY.md` of `crushdem`): the contact of the
  paper's single-particle curve (Fig. 6a, about six times stiffer than the tabulated moduli of 0.15.000, with the ore mapped by
  the same contact); the pieces of a sphere broken while it is held may keep the load the parent held, never more; a sphere
  pressed to the largest overlap the paper's 90 single-particle tests survived (0.238 of its radius) breaks whatever its drawn
  fracture energy.
- The three runs of the product's case complete at the one overlap limit of 0.3, in 55, 57 and 49 strokes, and no stroke of a
  steady window is above the reference overlap. In 0.15.000 the 63/52 and the 16/13.2 mm runs completed only at the relaxed limit
  of 0.5 with most window strokes above 0.3, and the 31.5/26.5 mm run stopped with the overlap error at both limits.
- The comparison with the measurement of Barrios et al. 2020 is not better than in 0.15.000. Throughput: 2620, 2523 and 2828 kg/h
  against 798.7, 937.2 and 1220.4 kg/h measured (+228, +169 and +132 percent; not met at the three feeds). Net power: 0.204, 0.183
  and 0.0890 kW against 0.340, 0.1656 and 0.1346 kW (-40, +10 and -34 percent; met at the middle feed only; the two net-power
  decisions that 0.15.000 counted as met are not met). Reduction ratio: 4.61, 2.32 and 1.02 against 8.60, 4.02 and 1.99 (not met).
  Of the 27 decisions of the product's case and the population balance, 1 is met, 20 are not met and 6 are not compared.
- The population balance of the laboratory jaw is evaluated on the ore of this version: reduction ratio 10.56, 5.28 and 1.64
  (none within its band; 10.41, 4.39 and 1.50 before, the middle one within it); its throughput is unchanged (547, 826 and
  877 kg/h, not met).
- Contract `dem-run` 2.0.0 (schema `chancadem.dem.run/v2`): the model of each case (contact, the two rules of the replacement,
  throw, open side, nip angle, time step), a second case with its own runs and its own group of decisions, the limits of the
  comparison as five codes each with its place in the paper, whether each decision is held out of the inputs of its case, and
  what the two rules did in each run (replacements that kept load and the energy kept, spheres broken at the failure overlap).
- The Methodology topic on the particle simulation, the framework card of the discrete element method, the architecture
  overview and the precompute guide state the model, the two cases and the result of this release.
- The mathematics of the 24 documentation pages that hold it is written in the two forms GitHub's Markdown leaves intact,
  a fenced `math` block and the dollar-backtick span: 374 formulas, their tokens unchanged. Read through GitHub's Markdown
  API, 15 of the pages had formulas that reached the renderer changed or were not taken as mathematics (a thin space
  arriving as a comma, a row break as one backslash); none has now.
- Twelve other notebooks are re-executed on the bake of this release (the release label they print and the readiness line
  of the particle document, which counts six runs), and the committed outputs of the 52 notebooks equal a fresh run.
- The measured resources are those of this release (`docs/design/measured-resources.md`, the Resources table of the design
  document, the report's table): the bake 22.8 min and the HP500 step alone 22.5 min on a workstation with no other job, the
  Python suite 16.8 min for 1976 tests, the web unit tests 7.0 s for 960. New in the record: the six particle runs from no
  stored run, three at a time, took 2.9 hours with a peak of 600 MB and wrote a document and three replay files equal, byte
  for byte, to the committed ones.
- Template 0.15.016 adopted (from 0.15.015): its content guard refuses a control character in tracked text. It found four
  here: two backspaces in a test of the Particles view, where the word boundaries of a pattern had been written through a
  shell, so the pattern matched nothing and the test held nothing (it holds its rule now), and two raw bytes in a test of
  the pipeline. The shell stays at 0.26.3: the template release checks the executive brief against the schema of that
  shell, and the next shell changes the schema.
- The replay's x range is two gapes on each side of the opening (one before): a discharged fragment of the 63/52 mm run is
  107 mm beyond the fixed plate below the plates' bottom edge, in free flight to the discharge level. Nothing is clipped.

### Added

- A second case of the particle simulation, named a calibration wherever it appears and judged apart: the open side read from the
  top size of the measured product (13.2 mm, a throw of 5.7 mm), nothing else changed. At the 16/13.2 mm feed its throughput and
  its net power are within their bands (1144 kg/h, -6 percent; 0.104 kW, -23 percent); at the 31.5/26.5 mm feed the throughput is
  65 percent above the measurement and the net power within its band, not resolved; its reduction ratio reads the observation it
  was calibrated on and is not held out. Its 63/52 mm run does not complete: it stalls with three feed-size spheres bridged at
  the throat of the chamber, level with the pivot of the swing plate, where the plate hardly moves, and none inside the
  crushing chamber (measured by the package's study, which finds the same in its other two stalled runs, their spheres in
  the feed hopper and at the throat; a defect of the package's feed model, backlog BL-041), so the document's state is
  `partial` and that run has no decision.
- The Particles view draws the second case beside the product's case in the three comparison charts, the size distribution and
  the per-stroke series, with a card of the model of each case, the calibration's decisions in a table of their own and the list
  of what the comparison cannot settle with its sources.
- Particles view, every side by its shape: in the three comparison charts the measurement is a square, the particle simulation
  a disc, the population balance a triangle, the calibration a ring and the paper's own simulation a diamond (a run that
  stopped carries a bar or a cross), and in the size distribution every curve has its own line pattern, in the plot and in the
  key, so nothing is told apart by colour alone. The shell's chart is handed the measurement alone and the view draws the
  rest, because the shell's chart leaves a series with its own positions out of its summary and cannot omit its key or give
  a series a glyph (known shell defect 74, CAOS_APP_SHELL#244; backlog BL-042).
- Particles view, for a keyboard and a screen reader: every chart is reachable; under the crosshair the chart's own line
  reads the measurement and a line of fixed height under the chart reads every other side at that feed class or sieve, so
  a reading never resizes a plot; each chart has a table with a row per feed class or sieve and a column per side, with
  the reason where a side states no value, and what the shell says of its one series is true of it.
- Particles view, zoom is off on its four charts and each says why: the shell's chart re-ranges its vertical axis on a
  zoom and publishes only its horizontal range, so the marks and curves the view draws over it could not follow
  (known shell defect 75, CAOS_APP_SHELL#245). The view's browser check hovers, presses keys, drags, double clicks and
  wheels every chart before it measures.
- Particles view: the model card says what the calibration read from the jaw and where (the document's own source), a
  document baked by another version than the build is said to be stale, and a decision that is not met and not resolved
  says so wherever it is read.
- The technical report covers the release: the laboratory-jaw sections rewritten for the two cases, the study of the
  package (thirteen runs, one change at a time) and the spheres the three stalled runs still held, with every number of
  the comparison generated from the document, the study record and the archived document of the runs of 0.15.000; a
  reader other than its writer read it again after every round of changes, until that reader accepted it, before its Zenodo
  version. It is deposited as version 0.16.000 (https://doi.org/10.5281/zenodo.24762486), published after CI had run on the
  release code; the committed PDF is the deposited file. The report prints the contract `case-index` as 2.0.0, which
  closes the erratum of the deposited 0.15.000.
- The notebooks of the particle topic (`09-discrete-element`, three in English and three in Spanish) are rewritten for
  this release: the first reads the document of the two cases, the second teaches the method as `crushdem` 0.7.0 runs it
  (the contact of the single-particle curve, the two rules of the replacement, a live sweep of the overlap limit and where
  the method breaks), the third sets the three answers for one jaw side by side with the calibration apart. Each was read
  by a reader other than its writer until it passed.
- A guard of how the pages write mathematics, `scripts/check_docs_math.py`, with a fixer (`--fix`), run by CI, and a test
  that parses every formula of the pages with KaTeX (`frontend/src/docs-math.test.ts`); requirements RM-001 to RM-015.
  The guard is the one written for another CAOS product, with this repository's manuscripts as the source of the macros
  it refuses and every tracked Markdown page outside `notebooks/` as its pages.

### Fixed

- Particles view, the three comparison charts stand on one zero line: the note of a chart without a value has its own slot of
  equal height under the three (BL-036).
- Particles view, the leader of the P80 callout ends on the drawn product of the frame when the frame holds one (BL-037).
- Particles view, the labels of the closed and the open side in the size distribution stand where they cover no curve and no
  measured sieve (on the other side of their line, or as the number alone, where a curve would cover them); on a phone the
  model card no longer scrolls sideways and the distribution's key stands under its chart.
- The sentence the document carries about its bands names no requirement id.
- Documents: the precompute guide and two architecture pages said that the bake takes about 5 seconds and writes two HP500
  documents; it takes about 23 minutes, nearly all of it the sampler of the Bayesian calibration, and writes four. The
  catalog's description of the fixture tree names the four and the particle document with its replay files.
- The report's tables set the text of their narrow columns ragged right and the report loads microtype: its build has no
  loose line, no overfull box and no warning (843 loose lines before, most of them in the generated tables of the contracts'
  fields).

## [0.15.000] · 2026-11-24

### Added

- The discrete element method is a method the product runs. The bake command `data-pipeline/run.py dem` runs the laboratory jaw crusher
  of Barrios et al. 2020 (https://doi.org/10.3390/min10080717, CC BY 4.0) at the three operating points of that paper that have a
  measured throughput, net power and product (the feed classes 63/52, 31.5/26.5 and 16/13.2 mm at 6.0 Hz and a 7.5 mm closed side,
  6 kg batches, seed 1) through the published package `crushdem` 0.6.0, and writes the document of the new catalog row `dem-run`
  1.1.1 (`data/derived/dem/jaw-lab.json`): the measurement, the particle simulation and the population balance at each point, nine
  verdicts per point against bands set before any run (throughput 10 percent, net power 30 percent, reduction ratio 15 percent), the
  source paper's own simulated values as context that no verdict uses, and one replay file of particle frames per point (16-bit
  spheres, thinned to 1.5 MB). The product holds no particle engine of its own. A run that does not complete is recorded as the
  package leaves it, with no window statistic and every verdict that needs one `not compared`; the document's state is then
  `partial` and readiness names the points.
- The result, stated as it is: of 27 verdicts 3 are met, 13 are not met and 11 are not compared. The particle simulation completes
  at the coarse and the fine feed and stops with the package's overlap error at the middle feed. Where it completes, its net power
  is inside the band (0.301 kW against the measured 0.34 kW, and 0.111 kW against 0.135 kW, the second not resolved by the
  package's own rule) and its throughput and reduction ratio are not (2167 kg/h against 799 kg/h, 2464 kg/h against 1220 kg/h; 4.17
  against 8.60, 1.02 against 1.99). The population balance, with nothing fitted to the jaw, is outside the throughput band at the
  three feeds (31.5, 11.8 and 28.2 percent low) and inside the reduction-ratio band at the middle feed only; it states no power,
  because no work index of the ore is published.
- A laboratory-jaw module of the Python engine (`pipeline/model/crusher/labjaw.py`): the jaw capacity model of Sastri (1994) held
  to its Table 2, the first estimate of the classification parameters (Donovan 2003) with the ranges King (2000) gives for Symons
  cone crushers as a sensitivity band, a narrow feed class evaluated through the engine's own breakage and Whiten solve, Bond's
  energy per unit of work index, and the link from the ore's fracture energies to A times b. No plant machine, learned-model
  encoding or TypeScript engine changes.
- The view `Particle simulation` in the App's Validation group: the replay of the selected feed as the stage (the section of the
  jaw cropped to the spheres, the crushing zone magnified as the main drawing, the spheres coloured by size class, the swing plate
  interpolated between the stored frames, three callouts read from the document), a stroke cursor that moves the replay and the two
  per-stroke charts together, the three feeds on shared axes for throughput, net power and product P80 with the measurement's band,
  the simulation's standard error, the population balance's spread and the paper's own simulated values as context, the product
  size distribution, the table of the nine verdicts of the feed under the document's counts, and the sources quoted from the
  document. A side with no value is never drawn as a mark, a verdict that is not met or not compared is never worded as agreement,
  and the view says the readiness reason when the document is missing, stale or partial.
- The notebook set gains its ninth topic, `09-discrete-element`, three notebooks in English and in Spanish (26 per language):
  `01-particles-in-a-laboratory-jaw`, `02-particle-replacement-breakage-step-by-step` and `03-three-answers-for-one-jaw`. The live
  runs are small (at most 1 kg, a few strokes); the full-size runs are read from the committed document.
- The Methodology gains a topic on the particle simulation and the comparison on the laboratory jaw (English and Spanish), with the
  result read from the document and the package's own disclosure of its ore choices; the framework card on the discrete element
  method is rewritten as the method the product runs, a card on the jaw capacity model is added, and the Implementation page lists
  the stage, the package and the contract.
- The technical report covers the release: the method sections on the discrete element method with particle replacement and on the
  laboratory-jaw evaluation of the population balance, the data source and the contract `dem-run`, the protocol, the results with
  the 27 decisions, the validation, the discussion and the limitations. Its title is now "ChancaDEM: A Crusher-Comminution Studio,
  a Held-Out Evaluation of Cone-Crusher Models on Ten Industrial Surveys, and a Comparison of a Particle Simulation and a
  Population Balance with Laboratory Jaw Measurements" (`product.json` and the README carry it).
- Gates: the readiness states of `dem-run` (missing, stale, partial, available); a units domain for the laboratory machine, held in
  the bake and in `scripts/check_artifacts.py`, which also checks each replay file's bytes and sha256 digest; the feature `dem`
  (DM-001 to DM-018) with an adversarial test per requirement; a browser check of the view's layout on the built site
  (`frontend/src/views/dem.browser.mjs`, run by `npm run check:story` with the story checks), whose rules are tested on planted
  measurements.

### Changed

- The raw run records of the particle simulation are kept outside the repository (`--runs`, or `CAOS_DATA_ROOT/chancadem/dem-runs`),
  keyed by the point, the settings, the package version and the bytes of the installed package, so a later bake of the same inputs
  does not run the simulation again (about 70 minutes in three processes). The simulation never runs in CI or in the
  browser.
- Known erratum of the deposited technical report 0.15.000 (https://doi.org/10.5281/zenodo.24491438): it prints the contract
  `case-index` as version 1.1.0 (its Sections 4 and 5, the table of contracts and the appendix table of the contract's fields). The
  release's catalog gives 2.0.0 for the same schema; the step was recorded as minor until the contract-version gate, run against the
  previous release, classed the changed pattern as breaking. The report's sources carry the correction for its next version, and the
  committed PDF stays the deposited build.
- The case-index contract steps to 2.0.0: the `files` pattern admits `.bin` (a document may now name a path that a consumer
  validating against 1.0 refuses, so the step is major), and the index lists the replay files the
  particle-simulation document names, so the build copies them to `public/data/dem/`.
- Own pins moved to their current release: torch 2.15.0, onnx 1.23.2, onnxruntime 1.32.0 (Python), onnxruntime-web 1.31.1, three
  0.187.0 and @types/three 0.187.0 (web); the committed models load and answer unchanged in both runtimes, and a retraining on the
  new pins reproduces every held-out metric. New pins of the bake: `crushdem[jit]` 0.6.0, `numba` 0.68.1, `llvmlite` 0.50.0.
- The sentences that called the discrete element method a frontier the product only cites are rewritten (Methodology, Introduction,
  README, the design document's non-goals); `product.json` names `crushdem` as the product's method package.
- The Spanish readiness sentence of a partial particle-simulation document reads right for any count of runs.
- Template 0.15.015 and shell 0.26.3 adopted (from 0.15.014 and 0.26.2): the story check serves its own preview at the configured
  mount, and the shell brings the configurable Focus stage, view state restored from the URL, stage geometry from the layout box and
  callouts drawn once measured.

### Fixed

- The shared engine reference has 124 operating points (`tests/fixtures/engine-reference.json`, since 0.12.000); the Introduction,
  the Implementation page, the live-lane page of the architecture documents and the framework card on the engine still said 121.
  A test now holds the count the pages state to the fixture. The largest relative difference between the two engines over the
  124 points, measured again, is 2.3e-12.
- The Introduction's technical view links the concept DOI of every manuscript the product declares: the theory and virtual-plant
  study of CrusherBayes (10.5281/zenodo.24395171) was missing beside the report and the first manuscript. A test holds the links
  to `product.json`.

## [0.14.000] · 2026-11-20

### Added

- The theory and virtual-plant study of CrusherBayes (`manuscripts/crusherbayes-theory/`): why ten surveys cannot separate the
  calibration from the setting-only line, answered in closed form and on virtual plants with known truths. Given the scalars, the
  predictive mean is least squares on the discrepancy regressors shrunk toward the engine's plane plus the engine's departure from
  it, and its expected squared error is exact (a theorem, three corollaries, a fixed-design decomposition into a shrinkage gain that
  fades and a curvature gain that persists, the crossing size against the line, the relation of the Kennedy and O'Hagan, orthogonal
  and scaled discrepancy priors, an information ceiling and a contraction floor for the capacity base). The harness (`sim/`, 18
  tests, the closed forms checked against `pipeline.hp500.crusherbayes`) ran 176 cells of 1,900 replicates (largest theory-versus-
  simulation |z| 3.17 of 832), a design study by expected information gain, the identifiability analysis, the analysis of the
  discrepancy scale and the band coverage, and a simulation-based calibration and verification of the sampler: the ranks of 96
  posteriors show no departure from uniformity for any parameter or the likelihood (a test whose reach the study measures), the sampler's risk is never above the linearized predictor's
  beyond Monte Carlo error on the three verification cells, and its 80% band covers 0.77 at ten surveys against 0.81 for the band
  with the true scalars and noise scale (the summary also records the paired coverage and width). The manuscript is a
  new Zenodo record; figures, tables and every number of its text are written by `figures/make_figs.py` from the committed summaries.
- Notebook `08-crusherbayes/04-when-the-engine-beats-a-regression` (en, es), level 4: the predictive given the scalars against
  `_Problem.predict`, the engine's departure from the plane on the ten surveys, the exact risk on a virtual plant and the sign change of
  the curvature gain, the curved capacity, the risk-optimal discrepancy scale, the information ceiling, where the method breaks and
  how to use it on one's own surveys.

### Changed

- Template 0.15.014 and shell 0.26.2 adopted (from 0.15.012 and 0.26.0): chart readouts wrap and keep the keyboard crosshair, the
  gate reaches its own server with no proxy (shell known defects 45, 69, 70); the workflow refuses a stamped stage input only inside a
  promoted folder (RP-030); the notebook runner's check copies `manuscripts/` (NB-092, found by the new notebook); the manuscript
  check measures an abstract as it prints (a value written with empty braces is a word).
- The CrusherBayes manuscript's abstract trimmed from 251 to 247 words, under the 250-word ceiling the corrected counter measures, a paragraph
  citing the theory study added, and its release set to 0.14.000; the technical report cites the theory study in its CrusherBayes
  section and names the shell and template it is built on.

### Fixed

- The full Python suite on the release head: the notebook gates count notebook 08-04 (23 notebooks per language, the level
  table and the mirror plant), the adversarial notebook copy carries `manuscripts/` (the notebook reads the theory study's
  summaries, as the notebook runner copies them since NB-092), and the contract fixtures are regenerated by
  `data-pipeline/run.py fixtures` (0.13.000 to 0.14.000 version stamps only).

## [0.13.000] · 2026-11-08

### Added

- The showcase of ADR-0082 (requirements SH-001 to SH-010). The circuit view: the three-stage crushing circuit as a flowsheet, each
  stage named by its machine, the selected case's streams labelled with throughput, F80, P80, power and setting from its manifest and
  committed trace, the flow moving at a speed proportional to the throughput and still under reduced motion; selecting another stage
  loads its first case. The population-balance view: the Whiten solve as its Neumann series, computed from the live engine's B, C and
  f, drawn pass by pass on the size-distribution axes against the closed form (equal to 1e-9 after as many passes as size classes),
  with the residual and the mass sent back per class. The campaign view: P80 against operating hours at the reader's drift rate,
  the target crossed, the 45 h reference line and the now line; no drift rate is set or asserted by the product. The comparison
  view: the held-out MAPE of every method of the HP500 validation and of CrusherBayes for throughput and power, the ten per-survey
  errors beside each method, the predictive bands, and the method with the lowest held-out error marked as recommended with its
  reason.
- The guided story at `/story/measure`, `/story/inside`, `/story/solve`, `/story/compare` and `/story/operate`, on the shell's story
  frame: each headline a number read from the committed documents or computed by the live engine from them, the missing state with
  its reason when a document is absent, three anchored callouts with value, unit and source on every stage, deep links, the keys,
  play and pause, and an exit to the App on the step's case and group.
- Linked selection on the shell's linked-view store: a size class, a stream, a stage, a method, the pass count and the hours cursor
  shown by every view of the catalog row that reads them, both ways.
- `src/pages/story.browser.mjs`, run by `npm run check:story` after the base's story check: the product's own browser checks of the
  story (callouts, exits, the pause on a key press, the two-way selection, the survey scrubber, reduced motion).
- Contract `hp500-comparison` 1.0.0 (`data/derived/hp500/comparison.json`, written by `data-pipeline/pipeline/hp500/comparison.py`,
  `python data-pipeline/run.py comparison` or within `hp500` and `all`): per target, the recommended method, the runner-up and the paired
  difference of every method against the recommended one over the ten surveys, with its 95 percent bootstrap interval (the CrusherBayes
  manuscript's resampling: its power row against the setting-only line equals the manuscript's 1.54 points, -1.11 to 4.10), its wins
  and p_better; readiness says missing when it is absent and stale when its engine version differs; schema, fixture, catalog row,
  producer tests and the web's descriptor test (CT-043, CT-044).
- The comparison view and the Compare step open on the runner-up, draw its paired gap to the recommended method as an interval mark,
  make that gap the third callout and say in the takeaway how sure the ranking is with ten surveys (on power, the setting-only line
  is 1.26 points below the free-form fit, interval -1.91 to 5.27, lower on 5 of 10 surveys: ten surveys do not settle the ranking)
  (SH-009, SH-011).
- The Measure step draws the ten surveys' feed rates on its stage, linked to the survey scrubber, so 813 to 1,639 t/h is readable at
  its opening state (SH-013).

### Changed

- The App's groups are System (the circuit, then the chamber: the 3D cutaway beside the section with its callouts), Product (the size
  distribution with its callouts and the classification curve, then the population balance), Performance (the campaign first),
  Learned and Validation (the methods compared first), with the Context tab: six tabs, each group opening on one stage; the rail is
  184 px and the tab rows compact so the stage keeps 60 percent of the screen.
- Every reader-facing name of a method is its name, in both languages (the calibrated backbone, the bounded residual, the free-form
  fit, the setting-only line), never its ladder id; the documents' keys are unchanged.
- The Implementation and Methodology pages describe the App's views and the story; the App's architecture figure names the System
  group and the story.
- The base: CAOS_PRODUCT_TEMPLATE 0.15.005 (from 0.14.001) and `@fasl-work/caos-app-shell` 0.25.0 (from 0.19.9), each pinned exactly.
  The story steps are declared in `product.json` (`showcase.story_routes`) and the base's gate, story check and route pages read
  them; the local workflow keeps its environments outside the repository; the internal-names guard fails a method's ladder id
  anywhere a reader sees it and passes the keys of the committed documents; the base tests under `frontend/src` are taken verbatim; a stage is validated without the documents of a contract the
  product declares missing or in training, and the build reads a case's manifest from `manifest_path` or `path`. The shell shows
  every callout's state as a word with a glyph, measures the story's callout geometry at every size, theme and language, lays out
  header callouts on their measured heights in the order of their anchors (0.24.0), and keeps a chart's readout still when the page
  scrolls under a resting pointer (0.25.0).
  The shell brings the story frame, the anchored callouts, the linked-view store and gates G6, G18 and G21, and keeps the story's
  step row at its height under a tall panel.
- The base moved on to CAOS_PRODUCT_TEMPLATE 0.15.012 and `@fasl-work/caos-app-shell` 0.26.0, each pinned exactly. Taken from the
  template: the local workflow refuses a version-stamped stage input before the generation (the two source tables pass), checks
  each staged `engine_version` and `product_version` against `VERSION` (`stage_engine_versions` empty: every derived document stamps
  0.13.000) and admits the shipped checkout and a stage through the declared readiness provider (0.15.010); the manuscript gate
  measures the abstract (0.15.011: the report's is 299 words, the CrusherBayes manuscript's within 150 to 250); the readiness
  admission tests judge a product with a provider (0.15.012, found here: five tests of 0.15.010 failed verbatim on this product's
  provider) and the story check launches its browser without a proxy. Taken from the shell: the callout
  band reported only for a settled layout, the callout value on its own row, the natural PlotCard header, a fitted CardDeck as a
  row and one number formatter per locale. Removed: the product's hold of the band (`nextBand` kept the larger band of an A, B, A
  swing of reports, 5d28228); every callout host now reads the band the shell settles, still bounded so the drawing keeps 160 px.
  Measured without the hold on the 0.26.0 build: 144 three-second windows (the five App views and the five story steps at 390 x 844
  and 1280 x 800, en and es, dark and light, each opened and each chart zoomed by keyboard and wheel) with no band swing, no band
  still moving in its last 1.5 s and no React update-limit warning. The Spanish NIP ANGLE eyebrow reads ÁNGULO DE NIP again (it was
  cut to NIP when the value shared its row). The vertical flowsheet sets the active stage's CSS beside its box: under the taller
  cards the phone drawing keeps about 200 px, and the gate's wide-font pass at 390 x 844 in Spanish found the CSS label pushed out of
  its 46 px box onto the product stream's P80 label (G10, 4 findings).
- The release generation (`scripts/local/02_generate-data --release`) trains the learned models (`data-pipeline/run.py models`)
  before the bake, so every stamped document of a release carries its version; the models and their metrics are no longer
  carried into the stage as inputs (the 0.13.000 bake refused a carried `model-metrics.json` of 0.12.001 as mixed).
- The technical report covers the paired comparison contract, the paired differences against the recommended method, the
  drift response as the secant over the drawn range with the cause of its bend, and the App's six views and guided story;
  its tables, macros and figures are regenerated from the 0.13.000 bake.
- Every field of the thirteen JSON schemas carries a description that ends with its unit in brackets, transcribed from its producer;
  a patch version each, with its History row and the lock (params-record, hp500-survey, case-index, hp500-backbone,
  hp500-crusherbayes, hp500-comparison, surrogate-model, anomaly-model, model-metrics and readiness 1.0.1, case-manifest 1.1.1,
  trace 1.0.2, hp500-loo 1.2.1); no field, type, bound or requirement changed, and the readiness document is recomputed from the
  catalog. The technical report's appendix tables list every field down to its leaves (through `$ref`, `$defs`, `allOf`, `items`
  and maps, a shared structure once), with its unit and its meaning.

### Fixed

- The campaign views on a refused case. Where the engine gives no valid P80 at any opening of the drawn range (the control cases CI1,
  a setting above the feed's top size, CP1, a pass-through, and the flagged survey HP500-03), the view of P80 as the setting drifts
  open draws no chart and declares the absence with its reason (`data-state="unavailable"`, ADR-0080 decision 3); before, it drew
  an empty interactive frame whose crosshair had no point to step to (G20 of the gate on shell 0.26.0, which starts its keyboard
  check at Home). SH-010 states the rule.
- The App's recommendation in the method comparison names the population it ranks: the lowest held-out error of the methods that refit
  every fitted quantity in each fold (the second reading's N3; the engine at its shipped constants fits nothing to the surveys and is
  not ranked).
- The implementation page's contract table and the generated contract types follow the catalog's patch versions and field
  descriptions (`contract-rows.ts`; `contract.gen.ts`, doc comments only).
- The third reading's fixes. Notebook 05-real-surveys/02 (en, es) no longer calls its throughput error in sample: the power numbers
  are, and the 11.55 percent fits nothing to the surveys without being a held-out test; notebooks 05-real-surveys/01 and
  06-crushercal/04 say the same without a contradiction. The ranked population is the methods of the comparison document, all of
  which refit in each fold (the per-fold refit of Rocha et al. is scored by the report's script); the CrusherBayes manuscript names
  the bare Bond draw among the rows whose constants were fitted on the surveys, does not call every row of its comparison figure and
  paired table held out, and defines the comparison it cites.
- On a phone the App's chart hosts keep their callout band plus 18rem for the drawing: with shell 0.26.0's taller cards the
  comparison's plot was 43 px tall with one tick, so its anchors had no scale to land on (`check:story`).
- The product's browser checks launch Chromium without a proxy: they talk only to a loopback server, and on a machine that
  auto-detects its proxy the first request of each new browser context waited about 21 s, past the 30 s navigation limit under load.
- The technical report after its second reading. The view of P80 against operating hours is named by what it draws and where it
  sits (the first view of the Performance group), and the figure of hours against the drift rate is the App's "Hours by drift" view; the room R (the training range
  of the setting above the current setting, the reference of the margin's state) and the drawn range min(2 Delta s, R) are kept
  apart; the agreement of the report's bootstrap with the comparison document is stated by its measured bounds (0.35 points at an
  interval end, 0.009 in a point difference) and the details that differ are the two that do; the surveys at which an interval
  would exclude zero are derived in the text and given as a range (64 to 82 for the free-form fit, 29 to 30 for CrusherBayes); the
  K2 crossing is described in the direction the setting opens; the slope panel of Figure 12 marks the K1 crossing and the local
  slope; section 7 says which predictions the bootstrap recomputes; the System group names its third view, the nip angle; the
  Resources table names the four HP500 documents and the paired comparison; the measurement date is set in text.

- The shell pin test reads 0.25.0, the version the product pins.
- The 0.13.000 visualization review's findings on numbers and words. The Operate headline stated the local slope over the first
  0.5 mm (0.267 mm per mm) as the drift response; it now states the drift drawn on the stage ("P80 reaches the 35.8 mm target after
  22 mm of setting drift" on survey 1), and the P80-per-mm callout is the secant of the drawn curve (0.148). The Methodology names the
  cause of the bend: the escape size K1 of the calibrated classification crosses the 38.05 mm mid-size of a class at a setting of
  54.77 mm. The Compare headline stated a mean error as a bound; it now says "on average" ("en promedio") (SH-010, SH-011).
- The exits keep the step's state: Look inside opens the chamber, Solve the population balance and Operate the campaign with the
  story's target; the App and the story open the target by one rule, the case's P80 plus 10 percent, where the App rounded the
  P80 (SH-006, SH-010).
- The measured and the model F80 are told apart: a real survey's F80 is labelled measured in the Measure step, the case tables and the
  rail, and the engine's F80 in the size distribution and the Look inside panel is labelled the model's, reconstructed from the
  measured feed (SH-012).
- Solve and the population-balance view open at the pass the Solve headline names (6 on survey 1) instead of pass 1 and pass 28;
  one pass is singular; the second quantity beside the residual is the mass sent back at the pass; a round-off residual reads below
  machine precision; the Spanish drift axis reads "Desplazamiento de la abertura" (SH-013, SH-014).
- The 0.13.000 visualization review's findings on geometry, motion and visuals. The chart callouts' leaders end on the points they
  name at every size and with the reduced-motion preference: each anchor is the point on the scale uPlot rendered, measured in the
  callout layer's own pixels and re-measured after every render, where the band that moved the chart without resizing it left the
  anchors 46 px off at 390 px (SH-015). A story step change is staged: the subject changes first (Solve plays its passes up to the
  headline's pass, Compare grows the methods' dots one by one, Operate draws the drift curve out to the crossing, Measure and Look
  inside move their drawing in), then the subject is highlighted, the callouts enter one at a time and the panel builds with its
  numbers counting; under reduced motion the first frame is the final one (SH-016). No callout eyebrow or value is cut at 390 or
  1280 px in either language: shorter eyebrows and units, with the speed, the interval and the machine-precision note in the source
  (SH-017). The chamber section draws the nip angle at the engine's value with the grip limit as a second wedge, and the NIP ANGLE
  callout is anchored inside it (SH-018). The 3D chamber names its mantle, concave, gap and feed, each selectable by its label or a
  click, linked both ways to the section and its callouts, on a ground with soft shadows lit by the shell's scene environment of the
  theme (SH-019). The population balance and the comparison open on one chart, their secondary charts a second view; the comparison
  numbers its methods below 640 px and its method buttons wrap; the chamber's table header is whole; a story panel that scrolls shows
  a "more below" cue; the Spanish Compare headline keeps "reservado" (SH-020, SH-011).
- The views reserve the callout band the shell measures
  (`onLayout({ bandHeight })`) instead of the nominal card sizes, so no two callout cards overlap and no two leaders cross at 390
  and 1280 px in either language (M1, M3; SH-021). The story's staged entry keeps its state in a provider of its own, so a step of
  the entry re-renders only what reads it. On a phone the story stage is 800 px tall and a story chart keeps 34rem, so the
  taller cards of 0.24.0 leave the plot its room; the comparison's reason and certainty open the docked panel's note.
- `src/views/showcase.browser.mjs`, run by `npm run check:story`: the drawings measured in a browser (each chart leader within 4 px of
  the drawn ink at 390 and 1280 px with and without reduced motion, the frame sequence of every step change, cut eyebrows and values,
  touching method labels, one chart per view, the table header, the panel's scroll cue, the 3D parts selected both ways).
- The findings of the 0.13.000 visualization re-check (N1 to N9, the rest of B3 and M7, M9's browser check). The drift margin's
  state follows its meaning: alarm only at or past the target, warning under a quarter of the setting's remaining training range,
  normal otherwise (HP500 survey 1, 22 mm of 36 mm: normal; S01, 3.21 mm of 58 mm: warning; SH-010). The story's Compare stage opens
  its note with the certainty sentence of the App's takeaway (the interval includes zero, so ten surveys do not settle the ranking),
  and the paired gap's 95 percent interval is a bracket in a colour of its own beside the selected method's dot with its end values
  (SH-009). A callout band never takes more than its host's height less 160 px, and a swing through a band reported while the layer
  had collapsed (a full-page capture, a viewport resize) holds the band that leaves the chart its room, so a chart at 390 px is never
  left without its canvas. The phone story stage is the viewport less the header above it, its chart's host fitted to the free
  height, and the Operate controls and the Compare target switch moved to the docked panel, so no lane pill covers the target and
  the plot keeps its height. The staged entry is hidden from the render that mounts the step: no frame shows the final card before
  the entry. SENT BACK is the mass sent back over the passes so far (45.4 percent of the feed at HP500 survey 1's opening pass, never
  a vacuous 0), every MAPE has one decimal (the Compare headline 12.8%, SELECTED 14.0), and the chamber table gives the grip limit
  with two decimals (38.58). The browser checks measure each chart leader against the point it names on the scales uPlot rendered
  (its axes' tick labels), never against any drawn pixel, and catch a planted 16 px miss; they add 20 fresh loads per language of
  App V4 and the story's Compare at 390 px each with a full-page capture, the pills over a card's controls, the certainty clause on
  the stage, every frame of a step change before its entry, and the 3D parts and their callouts selected both ways at 1280 and
  390 px.
- The full Python suite passes on the release head. The `hp500-comparison` contract has its lesson in notebook 03 of topic 08
  (en and es): the paired difference against the recommended method with its equations, one 95 percent interval recomputed from
  the held-out predictions and tied to the document, how far ten surveys back the recommendation (dropping one survey changes the
  throughput recommendation in 8 of 10 cases), the readiness reason when the document is absent, and `notebooks/coverage.json`
  maps the contract to it. The readiness-provider tests build their stage as `scripts/local/workflow.py` `generate()` does (VERSION,
  the contract catalog, the source tables), with a new plant that a stage stamped with another version is refused. The provider
  tree is regenerated by `data-pipeline/run.py fixtures` (version stamps only). The gate-runner plant expects the base runner's
  current refusal and still proves that no gate runs, naming every story step product.json declares.
- The CrusherBayes manuscript, version 0.02 (`product.json`), after the second reader's review. The published throughput
  model of Rocha et al. 2024 is run on the ten surveys (`manuscripts/crusherbayes/figures/rocha_published.py`, importing the
  technical report's implementation; its test reproduces the fit the paper prints, 0.228 against 0.23), as published
  (10.62 percent, its one fitted number set on survey 10) and with its fitting parameter refit in each fold (14.65 percent),
  in the comparison and paired tables: a tie with CrusherBayes on throughput (1.38 points, interval -5.81 to 7.93). Their power
  model is not run: the paper prints neither the size distribution of each survey nor the drop-weight energy above t10 = 30
  percent, which nine of the ten surveys exceed. The text states what Duarte et al. 2021 validated held out and what the
  method adds, cites the calibration-identifiability works (Arendt, Apley and Chen 2012; Tuo and Wu 2015; Plumlee 2017;
  Bhonsale, Stokbroekx and Van Impe 2020), restates the engine-based power models as no better than the constant mean with
  their paired intervals, says on throughput that the engine at its shipped constants fits nothing to the surveys, and prints
  the SHA-256 of the 0.13.000 `crusherbayes.json`; the SDD's CrusherBayes entry names the same closest work.
- The throughput backbone's 11.55 percent is no longer called in sample. It is the engine at its shipped constants, whose
  base-case capacity of 647 t/h Rocha et al. take from a Bruno simulation, so nothing of it is fitted to the surveys; the
  in-sample figure is the capacity base fitted on all ten surveys, 10.95 percent (the leaky fold). The technical report says so
  in its six places and compares the held-out 12.09 percent with 10.95; the producer's `tph_parity` note, the `hp500-loo`
  descriptions (version 1.2.2: `tph_parity`, each row of `power_parity` with what was fitted where, `scores.rmse` in the unit
  of the target it scores), the SDD's CrusherCal paragraph with its test, and notebook 04 of topic 06 (en and es, re-executed:
  the ledger prints 10.95 in sample and 11.55 at the shipped constants) carry the same labels. The `trace` description of
  `summary.regime` (version 1.0.3) names the values the engine assigns and says trickle is never assigned. The same label
  is corrected in the framework cards 08 and 16, in notebooks 05-real-surveys/01 (markdown), 06-crushercal/03 and
  08-crusherbayes/02 (en and es; the last two re-executed, the shipped engine's printed line now says nothing is fitted to
  the surveys), in the comment above `tph_parity` in `loo.py`, and in the provider tree (`data-pipeline/run.py fixtures`:
  the `tph_parity` note, and the readiness fixture's catalog digest and contract versions).
- The ranking of the paired comparison is stated with its population: it ranks the methods that refit every fitted quantity
  in each fold (the strict rows of `hp500-loo` and CrusherBayes); the engine at its shipped constants (11.55 percent) and
  the published model of Rocha et al. (10.62 percent) fit nothing in the folds, are not ranked, and both tie with CrusherBayes
  (CrusherBayes minus each, +0.45 points, -3.44 to 4.49, and +1.38, -5.81 to 7.93), in the report's data section, its
  results and notebook 03 of topic 08 (en and es). The CrusherBayes manuscript names the engine at its shipped constants
  among the throughput ties (Introduction, Results, Conclusions), qualifies the two caption headings whose rows include the
  published model of Rocha et al., says Plumlee's orthogonal prior is built to mitigate the confounding, and derives that the
  printed lambda of 0.84 reproduces survey 10 exactly at a work index of 7.8 kWh/t (0.858 at the blend's 9.0).

## [0.12.001] · 2026-11-02

### Fixed

- The App's case context printed the source's DOI URL and licence twice, and the licence with a decimal point on the Spanish
  page: the citation now drops what the paragraph prints beside it, and the licence reads in the reader's language.

## [0.12.000] · 2026-10-31

### Added

- CrusherBayes, the method this product proposes: a Bayesian calibration of the engine's fitted scalars with a structural
  discrepancy term per target (Kennedy and O'Hagan 2001), sampled with the differential-evolution moves of ter Braak 2006 and ter
  Braak and Vrugt 2008, held out survey by survey on the ten HP500 surveys. Held out it reaches 12.00 percent on throughput and
  14.31 percent on power, with coverage 0.80 and 0.90; it does not beat the setting-only line on power (12.78 percent). The surveys
  identify the capacity base, the noise and the setting slopes of the discrepancy, not K1, K2, K3 or the t10 shift.
- B-lin, the line of power on the closed-side setting alone, and Morrell's size-specific energy with its fitted index and no-load
  power stated as fitted, on the same protocol. Contracts hp500-loo 1.2.0 and hp500-crusherbayes 1.0.0.
- The Benchmark rows, the CrusherBayes section, the Morrell and CrusherBayes Methodology topics and the report and preprint DOIs on
  the Introduction; framework cards 18 and 19.
- Notebooks: Morrell against Bond, and a CrusherBayes topic of three notebooks, in English and Spanish (44 notebooks in all).
- The technical report at 0.12.000 and the CrusherBayes preprint on Zenodo; the README names the three records of the app.

### Changed

- Template 0.14.001 and shell 0.19.9. The tier names are internal: notebook sections, the app and the README name each method.
- The nip-angle label sits under the apex, clear of the particle's arrow.

## [0.11.000] · 2026-10-27

### Added

- The Performance group has a fifth sub-view, Campaign (BL-004): for the selected case it plots the operating hours until
  the product's P80 leaves a target as the closed-side setting drifts open with liner wear, against the drift rate of the
  setting (log axis, 0.01 to 1 mm/h), with the P80 target as a control (default: the case's P80 plus 10 percent) and the
  45 h re-set interval of one plant (Ma et al. 2016) as the only reference line. The product models no wear and asserts no
  wear rate: the drift rate is the reader's to measure, and the view says so in both languages.
- Two engine functions on both sides, held equal by a shared table of 45 rows to 1e-6 mm: `css_at_p80_target` (the setting
  at which the engine's P80 reaches a target; none when the point is invalid, the target is never reached or P80 is not
  monotone) and `hours_to_target`.
- A framework card for the campaign view (M13), the Methodology and Implementation text, and the SDD method-ladder line.
- The synthetic secondary-cone (`cone-sec`) cases of the App now show a band on the throughput and power charts: at least the
  relative half-width of CrusherCal's held-out 80 percent band (`uq.band_rel_pct`, read at run time from `hp500/loo.json`),
  labelled in both languages as a lower bound from the calibrated model family. The other machine types show no band and say
  that no measured data exist for them; a missing document gives no band and the readiness message (BL-017, completes BL-005).
- Methodology, Experiments, Benchmark, the CrusherCal card and the SDD state the new band and its limit.

### Changed

- The engine, in Python and in TypeScript, now warns with two stable codes that never make a point invalid: `css_below_vendor_minimum`
  (a closed-side setting below the vendor minimum of the machine type: secondary cone 16 mm, tertiary and short-head cone 6 mm, jaw
  40 mm; no bound for the gyratory, no source found) and `reduction_ratio_above_typical` (F80/P80 above the typical ceiling of one
  stage: secondary cone 5, tertiary and short-head cone, jaw and gyratory 4). The constants cite the Metso HP application guide, the
  Metso C Series brochure and Metso Basics in Minerals Processing. A secondary cone at 1 mm with an F80 of 126 mm, reported valid and
  unflagged before, now carries both codes and stays valid.
- Contract `case-manifest` 1.1.0 (minor): the two codes join the `flags` enum. Seven of the 17 synthetic cases gain a code (S06 both;
  CK1, S05, T01, T02, H01 and H02 the ratio code); the ten HP500 surveys gain none. The bilingual flag texts name each bound and its source.
- CK1 is relabelled "Absolute-number control, HP-class cone": the product's absolute anchor is the calibrated HP500 lane (Rocha et al.
  2024), and Duarte et al. 2021 cannot serve because it gives no throw, speed, ore properties or power and its size data are plots only.
- The notebooks 01-02 and 03-02, in both languages, count the two advisory warnings apart from the refusals and print the
  bounds and the reduction ratio they quote from the engine's own tables; reviewed again before the release.

## [0.10.000] · 2026-10-27

### Changed - the product re-instantiated on CAOS_PRODUCT_TEMPLATE 0.11.005 and the shared shell 0.19.3

- The repository is an instance of the product template 0.11.005 (`.template-version`, `product.json`): its pipeline, its data
  contracts and the contract catalog, the lanes and the lane gate, the readiness document, the documentation tree, the
  notebooks, the guards and the measured gate. The shell is pinned exactly at 0.19.3 (it was the range `^0.3.0`).
- The canonical engine is a Python port of the shipped TypeScript engine (`data-pipeline/pipeline/model/crusher/`); the two are
  held to each other by one committed reference of operating points (`tests/fixtures/engine-reference.json`), checked on both
  sides. The Node bridges that ran the TypeScript engine offline are retired.
- The HP500 real lane runs on the Python engine: the ten surveys of Rocha et al. 2024 are a contract of their own
  (`data/examples/hp500-surveys.csv`), and the calibrated backbone and CrusherCal are rebuilt from it with the same numbers.
- The surrogate and the anomaly autoencoder are retrained on a Latin-hypercube sweep of the Python engine and evaluated held out
  through the shipped ONNX graphs (`data/derived/model-metrics.json`).
- The offline pipeline is ChancaDEM's own on the template's structure: contract 1 for the crusher operating point
  (`data/examples/params.csv`, 17 cases), 27 cases (17 authored circuit cases and the 10 measured HP500 surveys) each with a
  bilingual title, band, context and numeric expected ranges that fail the bake, and the bake of contract 2 (index, manifests
  with trace sha256, traces with the capacity and setting sweeps) with the measured lane gate. `run.py` commands: `all` (the
  release bake, never trains), `<case>`, `readiness`, `hp500`, `models` (train then evaluate), `fixtures`.

### Added

- The executive view of the Introduction: crushing and comminution as an industry problem in copper mining, with sector figures
  read at their sources and three illustrations, the landing of the site.
- The App as a case workbench with Focus: groups Chamber (with a 3D chamber view framed per machine), Product, Performance,
  Learned, Validation and Context over the 27 cases and their variants.
- The documentation pages rewritten for this product: Introduction (technical view), Methodology, Implementation (with the
  architecture diagrams), Experiments and Benchmark; the wiki of framework cards under `docs/frameworks/`.
- Contracts: twelve catalog rows with their schemas, providers, tests on both sides and a declared missing-data behavior.
- Two units gates (CAOS_MANAGE `conventions/units-gate.md`): CONTRACT 3 at run time and over the shipped artifacts
  (`pipeline/core/unit_gate.py`, run by the bake and by `scripts/check_artifacts.py`), and CONTRACT 3b at author time
  (`scripts/check_unit_constants.py` with the reviewed `scripts/.unit_constants_allow.json`).
- `pipeline/oracles.py` (Rosin-Rammler, Bond energy and power, mass closure) with its tests, and the coverage matrix of the 27
  cases in `docs/cases/README.md`.
- Public pipeline functions for the steps the notebooks teach: `pipeline.hp500.loo` (`fold_indices`, `fit_capacity_base`,
  `predict_capacity`, `fit_freeform`, `predict_freeform`, `fit_residual`, `fit_power_form`, `mape`, `r2`, `stats`,
  `predictive_band`, `nested_band_coverage`), `pipeline.stages.evaluate` (`r2_mape`, `monotonicity_check`, `planted_points`),
  `pipeline.stages.train` (`target_vector`) and `pipeline.model.crusher.whiten` (`assemble_chamber`, `replacement_walk`).
- The notebooks: 18 per language in seven topics, worked lessons that run the product's methods through those public functions,
  reviewed against the notebook bar by a reviewer other than their writer; the README states the repository by areas.

### Changed

- The learned models answer only where they apply. Both model contracts record the training ranges (`training.input_ranges`),
  and one rule decides in `pipeline.model.bundles.applicability` and `frontend/src/lib/ort.ts`: a model applies when the point
  is not calibrated and every continuous input lies inside its machine's range; otherwise the slot's baseline answers (the
  engine, the envelope gate), labelled with the reason, in both languages. A shared table of 155 points gives the same verdicts
  on both sides. The Benchmark no longer grades the surrogate on the measured surveys.
- CrusherCal's 80 percent band is measured out of sample too (contract `hp500-loo` 1.1.0): beside the in-sample coverage (0.90
  on throughput, sigma from the same ten residuals) the nested coverage takes each survey's sigma from the other nine (0.80 on
  throughput, 0.90 on power). Every page and card says which coverage each figure is.
- The design document's BS-1 states what is measured (held-out MAPE 12.09 percent, in sample 11.55, constant mean 18.29) and
  no longer claims a band of the paper, for which the repository holds no source.

### Removed

- The template's epidemic example (model, stages, cases, data, tests), the dormant Pyodide entrypoint, the work-in-progress 2-D
  DEM tracer (the DEM is the documented frontier on the Methodology page), the Node sweep bridges and the 0.09.003 root
  documents (scaler, autoencoder scaler and threshold, surrogate metrics, case results).

### Fixed

- The envelope gate tests the F80 the feed declares (the untruncated Rosin-Rammler value) for the calibrated support, not the F80
  read on the 256 mm grid, on both engines; a calibrated point with a declared F80 of 180 mm is flagged `f80_outside_calibrated`.
- The version surfaces agree (VERSION, CHANGELOG, the manifests, the tag), closing issue #44; the tests read the version from
  VERSION.
- The executive view states the digital-twin adoption in processing as its source shows it (28 percent), does not claim the
  product models liner wear, and its Spanish carries the same content as its English.
- The shell scripts are executable; the attribution states the real data the product uses.

## [0.09.003] · 2026-08-25

### Fixed

- Give the content routes real files, so a shared link answers 200
- Cap the App-route notes and the caption blocks the paragraph rule could not reach
- Cap the reading measure on the content routes
- fix: remove the last lab-name residue from scripts and docs
- fix(guards): untrack the sweep .jsonl outputs
- refactor: a product declares no package of its own

## [0.09.002] · 2026-07-31

### Fixed - the docs routes were clipping content with no way to reach it

The ADR-0071 UI floor put `height: 100dvh; overflow: hidden` on the WHOLE shell. That is correct for the
workbench route, where the instrument should own the viewport, and wrong for the prose routes, which are
legitimately taller than the screen: `overflow: hidden` deleted the overflow instead of scrolling it, and no
inner scroller existed to recover it. Measured on production at 1600x900: /experiments hid 255px and /benchmark hid 3700px. No user gesture reached
that content - mouse wheel and the End key both left `scrollY` at 0.

ADR-0071 rule 1 says scrolling belongs INSIDE the container that owns long content. The floor had implemented
the "not on the document" half and skipped the "inside the container" half.

`main.page:has(> .page-body:not(.<app-layout>)) { overflow-y: auto; min-height: 0 }` gives the prose routes
their own scroll while leaving the workbench route locked. Fixed at source in
`tools/ui-floor/apply_ui_floor.py` (now v2) so it cannot be reapplied wrong, and the reachability gate now
sweeps EVERY route: its previous single-route check passed because the two document-scroll equalities it
asserted are TRUE BECAUSE the shell clips. A page that hides what did not fit satisfies them.

## [0.09.001] · 2026-07-31

### Fixed
- Focus deep links answered **HTTP 404**. GitHub Pages serves `404.html` for an unknown path, so
  `/focus/gyratory` LOADED through the SPA fallback while reporting 404. ADR-0070 requires the focus route
  to be shareable, and a shared link that reports 404 is a real gap: link checkers, chat unfurls and
  anything reading the status code see a broken URL. `prerender-focus.mjs` now materializes a real
  `index.html` per machine at build time, parsing the ids from `physics/types.ts` so a new crusher gets a
  shareable URL for free.

## [0.09.000] · 2026-07-31

### Fixed - the layout was clipping content with no way to reach it

Measured on production at 1600x900: `.app-shell` was 900px tall with `overflow: hidden` while its content
was **1033px**, and both grid columns were **960px tall inside a 773px row**. TEN controls were clipped
and unreachable: speed, rock size, Fracture on, Reset view, apply, Target P80 and the Mass balance tab.

The ADR-0071 floor had been applied to the SHELL but never to the inner containers, which is worse than
not applying it: `.tz-layout` stayed `display: grid` with `align-items: start`, so both columns sized to
their CONTENT and the shell's `overflow: hidden` then hid whatever did not fit. "No scrollbar" was being
read as "everything fits". It meant the page was hiding what did not.

- Grid rows are `minmax(0, 1fr)` with `align-items: stretch`, so the columns are sized by the ROW.
- `Chamber3D` no longer sizes itself with `clamp(460px, 74vh, 900px)`. A viewport-relative height ignores
  the panel it is placed in: 74vh is 666px on a 900px screen, forced into a 555px tab panel. It now fills
  its parent when asked to.
- Every container fits exactly: shell 900/900, rail 741/741, tab panel 555/555. **0 unreachable elements.**

### Changed - tabs regularized per ADR-0071, and the rail is sectioned

- Eleven flat tabs wrapped onto a second row. They are now FIVE groups on ONE 45px row (Chamber, Product,
  Performance, Balance, Learned), with the sub-views revealed on hover from the same tab.
- The rail held 1036px of stacked cards in 741px, so a NAVIGATION panel had to be scrolled before anything
  could be touched. Split into Setup and Operate; each fits.
- Machine is a dropdown, not five wrapping chips, matching the Case control above it.
- The camera fits on whichever FOV half-angle binds. Using the vertical FOV alone on a 1206x480 panel left
  the chamber a small object in a field of white.

### Added - ADR-0070 focus mode

A full-viewport view of the SELECTED crusher: stage at 80% of the viewport, the operating state named in
one plain sentence, KPIs as a HUD rather than cards, and a visible return. Reachable from a control in the
App rail, carrying the selected machine, so it is not an orphan route.

### Verification

`_tz-gate.mjs` 10/10 and `_reach.mjs`, both driving the browser: one tab row, hover menus, every rail and
tab control hit-tested with `elementFromPoint`, focus stage share, and zero clipped-and-unreachable
elements. The first focus attempt shipped a stage where the canvas collapsed to zero height and the chrome
piled over the HUD, because the component root was not a flex column; that is what looking at the render
caught and a passing route test would not have.

## [0.08.001] · 2026-07-30

### Fixed
- **Version coherence.** `conventions/versioning.md` requires `VERSION`, the manifests, the CHANGELOG and
  the git tag to move together on every release; they had drifted apart here (VERSION 0.06.000, frontend 0.8.0 and pipeline 0.6.0 all disagreeing, with the latest tag at v0.08.000). A line-wide sweep on
  2026-07-30 found 79 tags across 9 CAOS repos pointing at commits that declare a different version, the
  result of releases being tagged and deployed without a bump. The user-visible cost is that the app footer
  reads its version from a manifest, so a deployed app reported a version older than the release it was
  running, and the tag stopped being usable to answer "what is live right now".
- Every version source in this repo now declares the same number. Historical tags are left untouched: a
  published tag is the accurate record of a release that happened, so the drift is fixed by moving the files
  forward, never by rewriting or deleting the tag.
- Guarded going forward by `tools/version-audit/check_version_coherence.py` in CAOS_MANAGE, which fails when
  the manifests disagree with each other, with the CHANGELOG, or when the declared version is behind the
  latest tag.

## [0.08.000], 2026-07-11

### Changed (physics fidelity: eccentric throw)
- Corrected the direction of eccentric THROW on product size. The engine previously routed throw through the
  per-nip specific energy (`more stroke => finer`), which INVERTED the crusher literature. Throw now acts through
  the Whiten classification window: K2 (the always-broken threshold) tracks the open-side gap OSS = CSS + throw,
  so a larger throw opens the chamber wider, larger particles escape in the open phase, and the product is
  COARSER at fixed CSS with a higher capacity and a lower reduction ratio. This is the Evertsson 1999
  (doi:10.1016/S0892-6875(99)00136-3) / Andersen and Napier-Munn 1988 direction. Verified: at CSS 32 mm on the
  cone-sec, throw 16 to 50 mm moves P80 25.0 to 31.7 mm (coarser) and capacity 547 to 780 t/h.
- The per-nip breakage energy Ecs is now driven by the gyration rate and the machine DESIGN stroke (a per-machine
  reference in the new `physics/machines.ts`), not the live throw, so throw coarsens via classification rather
  than wrongly fining via energy. The classification throw term is centered on the design throw, so the reference
  cases and the calibrated lane are unchanged (S01 P80 stays 27.70 mm, bit-identical).
- The calibrated HP500 (Real) lane is untouched: `t10Calibrated` and `hp500Params` have no throw term (Rocha et
  al. did not vary throw), so the held-out LOO benchmark and the backbone are byte-identical.
- Surrogate + denoising-AE re-baked on the corrected engine (independent LHS held-out): P80 R2 0.995, t/h R2
  0.998, monotone-vs-CSS preserved, so the ONNX still honestly emulates the engine.
- Methodology (Classification) + the docs Whiten-engine card now state K2 tracks OSS = CSS + throw (throw
  coarsens); added the verified Evertsson 1999 flow-model reference.

## [0.07.002], 2026-07-11

### Changed
- 3D chamber now fills the available workbench height instead of a fixed 360px box: the mount uses a responsive
  `clamp(460px, 74vh, 900px)` and the renderer reads the actual rendered height, staying in sync on window
  resize (the ResizeObserver now tracks height as well as width). The bottom viz controls are compact, so the
  view is far larger on a normal screen. The fit-all camera already accounts for aspect/fov, so centering is
  preserved at the taller size.

## [0.07.001], 2026-07-11

### Fixed
- Reference integrity (ADR-0017 §4): every on-page citation now carries a real, checkable `doi` or `url`. The
  nine pre-DOI references that previously rendered as bare, non-clickable text now link to an authoritative open
  archive (Whiten 1972 on SAIMM; Evertsson 2000 on Chalmers Research; Bond 1952 on OneMine; Rosin & Rammler 1933
  on CiNii) or an authoritative catalog record (Napier-Munn 1996, Austin 1984 on WorldCat). Andersen & Napier-Munn
  1988 links to its Semantic Scholar record.
- Corrected a conflated Karra reference: the vibrating-screen title (Karra 1979, CIM Bulletin) was wrongly merged
  with the 1982 IMPC venue. The engine uses the cone-crusher capacity paper, now cited correctly as Karra (1982),
  "A process performance model for cone crushers", 14th IMPC.
- Corrected the Evertsson (2000) thesis ISBN checksum digit (91-7197-856-7 became 91-7197-856-9, per the Chalmers
  record).
- `docs/` wiki references are now clickable: DOIs render as `doi.org` links (in the reference lists and inline
  prose) and the pre-DOI works carry their open-archive/catalog links, matching the app.

### Note
- Two genuinely print-only society papers (Narayanan & Whiten 1988, Trans. IMM Sec. C; Karra 1982, 14th IMPC)
  have no open landing page and are explicitly marked as such in the citation text (never a fabricated link);
  their method is corroborated by linked references (Napier-Munn 1996, Tavares 2022).

## [0.07.000], 2026-07-10

### Changed
- 3D chamber viz upgrade: the camera now FITS + centers the chamber (cone/gyratory revolution and jaw), and the
  point-of-view PERSISTS across operating-point/machine/theme changes (only Reset view re-fits), so orbiting is
  no longer lost on every option change.
- Rocks are now low-poly instanced meshes coloured by size; on crossing the break zone a rock shrinks and, with
  Fracture on, SHATTERS into scattering shards, so the crushing reads visually.

### Added
- Bottom viz controls under the 3D chamber: animation speed (0.25-4x), rock size (0.5-2.5x), Fracture on/off,
  Reset view.
- Autoplay on load (usePausedViz autoStart) for visual impact; the rAF still halts on a hidden tab (ADR-0059).

## [0.06.000], 2026-07-07

### Added
- **CrusherCal: a leave-one-survey-out (LOO) validation of the calibrated HP500 backbone, with honest results.**
  The novel-beyond-SOTA contribution is methodological, held-out (LOO) parity + calibrated uncertainty on OPEN
  industrial data, running live in the browser. It is NOT a claim of lower error than the DEM / phenomenological
  SOTA, and every number is computed from the 10 real Rocha et al. 2024 surveys (none asserted).
  - New offline validator `data-pipeline/pipeline/hp500/loo.py` (numpy-only, deterministic, seeded) grades three
    models on identical LOO folds for the measured targets t/h and kW (P80 is a model output, reported as
    self-consistency): M0 calibrated backbone (global scalars refit per fold), M1 backbone + bounded ridge
    residual (the CrusherCal proposal), M2 free-form OLS (the overfit strawman). Strict AND leaky folds expose the
    optimism gap; negative controls (label-shuffle, constant-mean) and an 80% predictive-interval coverage check
    are included. Traces committed to `data/derived/hp500/loo.json`.
  - New Node bridge `data-pipeline/pipeline/sweep/bake_hp500.mjs` runs the SAME live TypeScript engine on the 10
    surveys and writes `data/derived/hp500/backbone.json` (the physics stays the single source of truth). Wired
    into `pipeline.pipeline` (light lane rebuilds the LOO from the committed backbone; `--retrain` re-bridges).
  - Tests `tests/test_hp500_loo.py`: determinism, the label-shuffle control not beating the backbone, the t/h
    backbone beating the constant-mean baseline, and the leaky-vs-strict overfitting gap being exposed.
- **Benchmark: real power-parity + LOO parity panels (live).** New `PowerParity` and `LooParity` views read the
  committed traces and render measured-vs-modeled scatters with the honest metrics and the pre-registered null.
- **Prediction bands on the App gauges (Real lane).** t/h and kW gauges show the LOO-derived 80% predictive
  interval; the null on the residual net is stated in-panel (we ship the backbone + empirical band, not an
  overfit residual).
- **Envelope gate (negative control).** `frontend/src/physics/envelope.ts` flags implausible / out-of-validated
  inputs (f80 < CSS, CSS <= 0, negative feed, f80 outside the calibrated [47,140] mm on the real lane) so a view
  says "out of validated envelope" instead of emitting a confident number.
- **Deeper docs + Methodology.** New Methodology sub-tabs (DEM / SOTA landscape; Calibration & UQ) with the
  term-by-term math and verified DOIs; new `docs/frameworks/07_dem_pbm_landscape`, `08_calibration_validation`,
  `09_power_model` wiki units; new theme-aware SVGs; new verified citations (Cleary/Delaney/Quist/Johansson/Koh
  DEM + surrogate SOTA, Rocha 2024).

### Results (held-out, honest, from the 10 surveys)
- **t/h (genuine at-bar win):** the calibrated Evertsson capacity backbone reproduces the measured throughput at
  ~12% strict-LOO MAPE (within the paper's ~15% band), beating the constant-mean baseline (~18%) and passing the
  label-shuffle control. Real calibrated-capacity skill.
- **kW (honest negative):** the classical Bond draw computed by the engine is nearly flat (~196 to 237 kW) and
  carries little information about the measured 187 to 355 kW spread, so the backbone (~26% MAPE) is no better than
  predicting the survey mean (~24%). The engine's `Pc = 1.30*Pd + 110` (the paper form on our Bond Pd) is a
  miscalibration (~48%) because the paper's Pd is a size-specific net power, not the classical Bond draw. The
  dossier's "removes the Bond ~2x overprediction" premise is NOT supported by the engine and is reported as a
  corrected finding; no 2x-removal is claimed.
- **M1 residual (pre-registered null):** the bounded residual does not beat the backbone out-of-sample (t/h ~13%
  vs ~12%; kW marginal), and its leaky-vs-strict gap confirms overfitting at n=10. We ship the backbone with
  empirical uncertainty bands, not an overfit residual ONNX, and say so in-app.

## [0.05.000], 2026-07-07

### Added
- **The Synthetic | Real Source lane on real HP500 data.** A first-level Source selector at the top of the App
  sidebar switches the workbench between the synthetic simulator and a real industrial artifact. Real sample =
  10 surveys of a Metso HP500 secondary cone crusher at Minas Rio (Anglo American), itabirite iron ore, from
  Rocha, Campos, Silva & Tavares, Minerals 2024, 14(9), 919 (DOI 10.3390/min14090919, CC BY 4.0). In Real mode
  the sim sliders disable, a survey picker (#1 to #10) appears, and the exact same pure-TypeScript engine runs
  on the survey's MEASURED closed-side setting and feed f80.
  - New `frontend/src/data/real/hp500-minasrio.ts`: the 10 survey rows (Table A1, verbatim), the source
    provenance, the itabirite drop-weight A,b / Bond Wi bands (Table 1), and the Rosin-Rammler f80 to x63 feed
    reconstruction (documented assumption).
  - The `cone-sec` machine is now calibrated to the Andersen-Whiten fit of those surveys (Table 5): the Whiten
    classification is linear in CSS AND f80 (`K1 = 0.23·CSS + 0.30·f80`, `K2 = 12 + 0.55·CSS + 0.40·f80`,
    `K3 = 2.3`), t10 = `64 - 0.12·CSS - 0.23·f80`, the capacity base is re-anchored to the HP500 QT (about
    647 t/h so the modeled curve overlays the measured 813-1639 t/h band), and power uses the paper current-based
    model `Pc = 1.30·Pd + 110 kW`. Synthetic behaviour is unchanged (the calibrated paths activate only on the
    Real lane).
  - Every App tab is badged by provenance: gradation, gauges, capacity, breakage/t10, operating map and mass
    balance run on the real survey (REAL / CALIBRATED); the 3 geometry tabs are STRUCTURE-REAL; the ONNX
    surrogate and anomaly autoencoder are labelled SYNTHETIC-MODEL on real input (retrain is out of scope). The
    operating map overlays all 10 surveys as the real feed-rate x CSS envelope (coloured by f80), the selected
    one ringed. Each real view carries the in-panel citation. Honesty caveats stated: the full feed/product PSD
    curves are figure-only in the paper (feed is f80-reconstructed) and power is a current-based estimate.
  - On the Real lane the gauges report only MEASURED energy: the specific-energy gauge shows the real
    measured power / feed rate (about 0.13 kWh/t on survey 1), and the derived line no longer prints a
    Bond-basis "model power" (Bond's third theory overpredicts coarse crushing duty by ~2x, so a model number
    next to the real 209 kW would mislead). The faithful calibrated outputs (P80, reduction ratio) stay; the
    measured power and throughput are the real reference.

## [0.04.001], 2026-07-07

### Fixed
- Version drift: the in-app footer read `0.03.001` while the package, CHANGELOG and latest tag were at
  `0.04.000`. The shell version now derives from `frontend/package.json` (padded to the `X.XX.XXX` display
  form in `main.tsx`), so the footer can no longer drift from the manifest. Added a root `VERSION` file so
  all four sources agree.

## [0.04.000], 2026-07-04

### Changed
- **Chamber3D no longer autoplays** (no-compute-bomb rule, ADR-0059 / the feedback rule). The 3D crusher-
  chamber animation was an uncontrolled `requestAnimationFrame` loop that started on landing and ran
  forever, burning CPU on an unattended tab. It now mounts through the shared `usePausedViz` hook
  (`@fasl-work/caos-app-shell` bumped to `^0.3.0`): **default paused**, an explicit **Play/Pause** button,
  `loop: true` (the mantle gyration / jaw swing is a continuous dynamics view), and the rAF **halts when
  the tab is hidden**. A static frame is drawn on mount so the paused chamber is visible (not a blank
  canvas), and orbiting while paused still re-renders via a `controls.change` listener. Screenshot-verified:
  Play button present, 0 console errors.
- Bumped `@fasl-work/caos-app-shell` `^0.2.0` -> `^0.3.0`.

## [0.03.002], 2026-07-04

### Changed
- Content standards (ADR-0067): removed every em-dash from tracked content (replaced with commas, or
  "n/a" in table cells). No behaviour change. Added `scripts/check_content_standards.py` + wired it
  into the CI `guards` job so the repo cannot regress on em-dashes or emojis.

## [0.03.001], 2026-06-21

### Fixed
- **App design rule: the "Surrogate vs physics" parity scatter moved out of the App → into the Benchmark page.** It
  is an aggregate, case-independent view (it samples its own 54 operating points), so per the archetype rule (every
  App tab must react to the case selector; cross-case/aggregate views belong in Benchmark) it now sits under
  Benchmark §1 next to the held-out R²/MAPE table it visualizes. The App's remaining 11 tabs all react to the case
  selector + sliders. Cross-references (Experiments) updated.

## [0.03.000], 2026-06-21

Refactor onto the CAOS product-repo archetype (ADR-0057), the science core is unchanged; the repo is now a real,
contract-bounded, staged offline pipeline + a frontend SPA.

### Changed
- **`tools/` → `data-pipeline/pipeline/`**, the sweep (`sweep/gen_sweep.mjs`, the SAME TS engine, no Python
  re-port), the surrogate + denoising-AE training, and the offline 2-D DEM tracer split into the six named stages +
  `model/`. Bodies unchanged.
- **`src/` → `frontend/src/`**; `public/*.onnx` + scalers + metrics → **`data/derived/`** (the canonical artifact
  home). `frontend/copy-data.mjs` overlays them back into `public/` at build (the SPA's fetch paths are unchanged).
- The default pipeline is **numpy-only**: `python data-pipeline/run.py all` rebuilds every per-case replay trace +
  manifest from the committed `case-results.json` (the 17 cases baked by the TS engine) + `surrogate_metrics.json`.
  `--retrain` regenerates everything (Node sweep → torch train → ONNX → re-bake).

### Added
- **Two data contracts**: Contract 1 (`io/contract.py`, operating-point schema + per-machine envelopes + outlier
  policy + a PSD guard) and Contract 2 (`core/manifest.py` `chancadem.manifest/v2` + `core/trace.py`
  `chancadem.trace/v1`), with a TS mirror (`frontend/src/lib/contract.types.ts`) that fails `tsc` on drift.
- **Cases by category** (`cases/circuit_cases.py`): the 17-case circuit matrix (primary gyratory/jaw · secondary
  cone · tertiary cone/short-head · negative/invalid/calibration controls).
- The client-side **lane gate**, two venvs + per-lane requirements, cross-platform `scripts/`, `tests/`
  (contract/manifest/smoke), CI (`ci.yml`) + `deploy-pages.yml`, a `docs/` wiki (ADR-0056), and a dormant `app/`
  FastAPI + VPS deploy templates. Brand/version housekeeping (caos-trizar → caos-chancadem; 0.02 → 0.03).
- Verified running: ruff clean · pytest 9/9 · pipeline 17 cases · CONTRACT 2 OK · deterministic re-run ·
  `tsc + vite build` green · physics node tests 10/10.

## [0.02.000], 2026-06-20

The full studio: the 12-tab App workbench, the two learned ONNX models running live, and the six deepened
documentation pages.

### Added
- **Learned tier (real, honest)**: a population-balance **surrogate MLP** (9→64→64→32→10) and a **denoising
  autoencoder** (14→16→6→16→14) trained offline on a Latin-hypercube sweep of the live engine and exported to
  ONNX. Held-out (independent 2nd LHS): P80 R² 0.9975 / MAPE 3.23%, throughput 2.38%, power 4.93%; P80-vs-CSS
  monotonicity verified; PyTorch↔onnxruntime parity 6e-7. Both run live in-browser via onnxruntime-web.
- **12-tab App workbench** on a zustand store, all reactive to the case + sliders: 3D chamber (three.js,
  kinematic, orbit), 2D chamber slice + live nip, feed-vs-product gradation, value-banded gauges, capacity
  envelope (the hump), surrogate what-if (live ONNX vs engine), surrogate-vs-physics parity (live ONNX scatter),
  breakage t10 + t-family, nip-angle diagram, anomaly score (live autoencoder), operating-map heatmap (canvas),
  mass-balance Sankey + physics-asserts.
- **Decision layer**: inverse target-P80 → recommended CSS (bisection on the monotone engine), bottleneck
  diagnosis (capacity/power/nip), RAG verdict.
- **Deepened docs**: Methodology now has an SVG diagram per sub-tab; Introduction has the model-chain overview
  SVG; Benchmark loads the real held-out metrics from the committed artifact; Experiments documents the
  leakage-safe protocol.

### Fixed
- Gradation log x-axis labelled minor ticks as "null" → label decades only.
- The 2D chamber slice read as random diverging lines → rewrote as a clear concave bowl + central mantle cone.
- The t10 curve disagreed with the t-family table (Austin γ=0.62 capped t10 at ~24% and clamped φ) → γ=0.35 +
  t10 cap 0.44, so the displayed t10 matches the breakage matrix. Surrogate retrained on the corrected engine.

## [0.01.000], 2026-06-20

Initial scaffold + live physics core.

### Added
- Project scaffold on the proven shared stack (Vite + React 19 + TS, `@fasl-work/caos-app-shell`, uPlot, three,
  onnxruntime-web, zustand) with the six standard pages and SPA 404 fallback.
- **Live pure-TypeScript crusher-physics engine**: the Whiten classification–breakage population balance
  `p = (I − C)(I − B·C)⁻¹·f`, the JKMRC t10 → Austin appearance function for the breakage matrix B, the Evertsson
  reduced-form capacity hump, and Bond power. Sub-millisecond, no Pyodide.
- 10 invariant unit tests (mass closure, monotone classification, strictly-lower breakage with column-conserved
  mass, CSS↓⇒finer, the capacity hump, pass-through / invalid guards).
- 14-case matrix (cone secondary/tertiary + jaw, hardness/feed/regime spread) including a pass-through negative
  control and a CSS>F80 invalid control.
- Initial App workbench wired to the engine (case + sliders → live KPIs + feed-vs-product gradation + decision/
  validity card) and the six documentation pages (Methodology carries the full model equations).
- DOI-verified citation ledger (the adversarial research pass corrected several venues/DOIs and removed a
  phantom-author reference).

### Pending (next build stages)
- Offline `.venv` pipeline: coarse-grained reduced-N DEM tracer traces + the Latin-hypercube sweep over the
  population-balance engine.
- The two learned ONNX models (population-balance surrogate MLP + denoising-autoencoder anomaly score) + held-out
  metrics + the PyTorch↔onnxruntime-web parity test.
- The full multi-tab runtime (3D chamber replay, capacity envelope, surrogate what-if, anomaly score, operating-
  map heatmap, …) and the deepened Experiments/Benchmark pages with real plotted results.
