# Guide, run the pipeline and the environments

Everything offline runs in `.venv-pipeline`, built by the setup script; nothing here runs in CI.

## Set up

```bash
./scripts/setup.sh              # or scripts/setup.ps1: builds .venv-pipeline from requirements-precompute.txt and requirements-dev.txt
./scripts/setup.sh --notebooks  # or scripts/setup.ps1 -Notebooks: builds .venv-notebooks from notebooks/requirements.txt instead
```

`requirements-precompute.txt` pins the heavy lane (torch 2.15.0 from the CPU index, onnx, onnxruntime) and the particle
simulation (`crushdem[jit]==0.13.0`, `numba==0.68.1`, `llvmlite==0.50.0`, the published particle engine and its compiled CPU
kernels) on top of `data-pipeline/requirements.txt` (numpy). The scripts create no global install and are idempotent. The torch wheel comes from
its own index; the install line is in the [PyTorch card](../frameworks/02_pytorch/pytorch.md). On the default device the
environments are directory junctions into the venvs root; the scripts do not care.

## The bake

```bash
./scripts/precompute.sh                 # all: the 27 cases, the five HP500 documents, the study of the open jaw tests, the index, the readiness (about 23 min on the workstation, nearly all of it the CrusherBayes sampler of the HP500 step; the 27 cases alone take seconds; never trains)
./scripts/precompute.sh S01             # one case
./scripts/precompute.sh S01 --output build/smoke   # into a sandbox; tests and smoke runs must pass --output
./scripts/precompute.sh readiness       # recompute data/derived/readiness.json from the catalog, no bake
./scripts/precompute.sh hp500           # the five HP500 documents
./scripts/precompute.sh jaw-tests       # the study of the 23 open jaw tests, its index entry and readiness (about 3 to 4 minutes of one core)
./scripts/precompute.sh models          # train and evaluate the two models (the heavy lane, about a minute on the CPU)
./scripts/precompute.sh fixtures        # regenerate the provider tree docs/contracts/fixtures/data
```

### The particle simulation (hours)

```bash
python data-pipeline/run.py dem --runs <folder> --jobs 3   # in .venv-pipeline: the laboratory jaw, three cases at three points, then the document
python data-pipeline/run.py dem --runs <folder> --output <sandbox>   # the same into a sandbox
```

`run.py dem` runs the laboratory-jaw case of the package `crushdem` in three named settings, `single_particle_spring` (the
product's case: the chamber kept full to its feed opening, one layer of spheres admitted at a time), `open_side_from_product_spring`
(the second case, a calibration of the open side) and `fed_at_measured_rate_spring` (the third case, a calibration: the batch
released at the measured throughput of its feed class, so its throughput is imposed), each at the three feed classes (63/52, 31.5/26.5 and
16/13.2 mm) with the fixed seed 1: nine runs, one process per run. `--jobs` (default 3) is the number of runs that go
in parallel and `--threads` (default 1) the threads each run may use (only the 16/13.2 mm runs reach the package's threaded
kernels; the result does not depend on it); `--only <settings>/<point>` runs and stores one run and writes no document. It writes
`data/derived/dem/jaw-lab.json` (catalog row `dem-run`) and one replay file `dem/jaw-lab-<point>.frames.bin` per point (the
product's case only). It is a release operation and never runs in CI, in the tests or in `all`, which only reads the document as
the command left it. Every run keeps the account of its energy (DM-077). The
bakes before 0.22.000 ran the same three settings without the rolling spring, `single_particle`, `open_side_from_product` and
`fed_at_measured_rate`. The nine runs of the 0.20.000 bake, on `crushdem` 0.11.0, took 2616, 1563 and 2757 s of wall time for
`single_particle` at 63/52, 31.5/26.5 and 16/13.2 mm, 4532, 2634 and 8583 s for `open_side_from_product` and 3852, 3300 and
3211 s for `fed_at_measured_rate` (33047 s, about 9.2 hours, for the nine, at most five at a time with one thread each beside the
waves of the size-law study). The nine runs of the 0.19.000 bake, on `crushdem` 0.10.0, took 5451, 3653 and 5517 s of wall time for
`single_particle` at 63/52, 31.5/26.5 and 16/13.2 mm, 8349, 5726 and 14634 s for `open_side_from_product` and 6508, 5374 and
5146 s for `fed_at_measured_rate` (60358 s, about 16.8 hours, for the nine; all nine started together with `--jobs 9 --threads 1`
beside the history-matching waves and other work, and the stage took 244 minutes of wall clock). The nine runs of the 0.18.000 bake, on `crushdem` 0.9.1 and unthrottled, took 3690, 2295 and 3403 s of
wall time for `single_particle` at 63/52, 31.5/26.5 and 16/13.2 mm, 5046, 3606 and 5478 s for `open_side_from_product` and
3833, 3202 and 3092 s for `fed_at_measured_rate` (read from the `.wall.json` files beside the raw records; 33645 s, about 9.3
hours, for the nine; the nine started together, eight with `--jobs 8 --threads 1`, which ended within 84 minutes, and the
second case's fine run alone with `--threads 16`, which ended in 91 minutes, so the stage took 91 minutes of wall clock). The 0.17.000 bake's runs, four at a time
on a loaded machine, took 41001 s, about 11.4 hours;
measured again from no stored run with `--jobs 9`, the whole stage took 6.8 hours on a loaded workstation, most of it the
second case's run at the fine feed, with a peak of 1285 MB over the processes (sampled at intervals of 15 s or more from minute 43, when three runs had ended, so a lower bound;
`docs/design/measured-resources.md`);
the document holds no wall time or date, so a second bake of the same inputs writes the same bytes: that bake's raw records and
replay files equal those of the release byte for byte, and its document differs only in the release stamp `engine_version`.

The raw run records (what the package returned, with the wall times and dates removed, and the frames of the final attempt) are
kept outside the repository, in the folder of `--runs` or in `<data root>/chancadem/dem-runs` when `CAOS_DATA_ROOT` is set, and
saved the moment each run ends, before anything is encoded. A later bake loads a point's record instead of running it when the
key matches: the digest of the point, the settings, the package version and the bytes of every file of the installed package, so
a different build never matches, and a record that fails to load is run again and replaced. With neither the option nor the
variable no record is kept and every point is simulated again. A run that does not complete (the package's overlap error after
its ladder, a stall, the stroke limit) is recorded as it stopped, not repaired, and the document's state is `partial`. The bake
of 0.16.000 has one such run: the second case's 63/52 mm run stalls after 114 strokes with three feed-size spheres bridged at
the throat of the chamber, level with the pivot of the swing plate (measured by the package's study), and has no decision. The
release bake through `scripts/precompute.sh` has the stage `dem` after `all`.

**A release that changes a contract's schema version** (as `dem-run` 3.0.0 to 4.0.0 in 0.18.000) builds its document in place
before the release bake, because the provider tree `docs/contracts/fixtures/data` holds a copy of the released particle document
and `scripts/local/02_generate-data.ps1` (or `.sh`) admits a stage only when that tree validates against the new schema; the tree is an input of
the generation and is never rebuilt inside the stage. In order: `python data-pipeline/run.py dem --runs <data root>/chancadem/dem-runs`
(seconds, from the stored runs), `python data-pipeline/run.py fixtures`, then `scripts/local/02_generate-data.ps1 --release` (or `.sh`) with
`CAOS_DATA_ROOT` and `CAOS_TEMP_ROOT` set. Without the first two steps the release bake runs its 30 minutes and is refused at
`documents: INVALID`, naming the fixture copy of the document.

`scripts/precompute.ps1` is the same on Windows. Both call `data-pipeline/run.py` in `.venv-pipeline`. A bake without
`--output` writes the committed evidence in `data/derived/`: do it only as a deliberate release operation, then review
the diff. Stages and what each command does: [architecture 05](../architecture/05_precompute-pipeline.md).

### History matching of the particle simulation (a study, hours)

`python data-pipeline/run.py history-match` is the tool of the study that asks which values of the parameters of the laboratory-jaw simulation
(`crushdem` 0.10.0 or later: the fracture energy scale, the damage coefficient, the two coefficients of restitution, the rolling friction scale, the throw and the
nip angle, in the ranges of `pipeline/dem/history_match.py`) the measured throughput and net power of the laboratory jaw do not rule out
(requirements DM-035 to DM-043); `--space size-law` adds an eighth, the size exponent of the fracture energy (below). It is not part of the bake and no release depends on it. A wave is nine runs of the product's case with
the seven values replaced, run through the product's own run path; after each wave a Gaussian-process emulator of the logarithm of the
whole-run throughput and of the whole-run net power over their measured values is fitted to the runs the failed-run rule admits, and the next wave is
drawn from the points that are not implausible (an implausibility of at most 3, with the variances stated in the module).

```bash
python data-pipeline/run.py history-match --wave 1 --runs <training root>/chancadem-hm --feed 63/52 --design-only   # writes wave-01.json, runs nothing
python data-pipeline/run.py history-match --wave 1 --runs <training root>/chancadem-hm --feed 63/52 --jobs 9 --threads 1
python data-pipeline/run.py history-match --wave 2 --runs <training root>/chancadem-hm --feed 63/52 --jobs 9 --threads 1
python data-pipeline/run.py history-match --wave 1 --runs <training root>/chancadem-hm --feed 31.5/26.5   # a held-out feed: points of wave 1's region
python data-pipeline/run.py history-match --wave 1 --runs <training root>/chancadem-hm --feed 16/13.2 --jobs 9 --threads 1
```

The size-law space (requirements DM-051 to DM-053, `crushdem` 0.11.0) adds `size_exponent`, the exponent phi of the median fracture energy
E50(d) = E_inf [1 + (d0/d)^phi], on a linear scale over 1.30 to 2.30 with the released value 1.82. The upper end is the largest phi of
Tavares 2022 Table 1; below 1.30 the two coarse anchors of the ore are not fitted exactly (the amendment of 2026-12-13). The package refits
E_inf and d0 through the two coarse single-particle classes at each phi. Its waves go in a runs folder of its own: a wave file of the other
space in a folder is refused before anything is designed, run or written. The seven-parameter study stays as it is (default `--space seven`,
its folder, its wave files, its document); each study's document is built from the wave files of its own folder (below).

```bash
python data-pipeline/run.py history-match --space size-law --wave 1 --runs <training root>/chancadem-hm-size-law --design-only
python data-pipeline/run.py history-match --space size-law --wave 1 --runs <training root>/chancadem-hm-size-law --jobs 9 --threads 1
python data-pipeline/run.py history-match --space size-law --wave 1 --runs <training root>/chancadem-hm-size-law --feed 31.5/26.5
```

The runs folder holds the raw records (named by the key of the seven values, so a run that exists is loaded and never run twice) and one
JSON file per wave: `wave-NN.json` at the calibration feed (63/52 mm), `wave-NN-<feed>.json` at a held-out feed (31.5/26.5 and 16/13.2
mm). `--threads` changes only the wall time (the threaded kernels equal the serial ones bit for bit), and more than one thread pays only on an otherwise idle machine; on a loaded one the threaded kernels, which synchronise every step, stall whenever the operating system deschedules one of their threads. Measured on 2026-12-13 (wave 4 held out at 16/13.2 mm, `crushdem` 0.10.0, 32 logical processors, other processes using about 9 cores), the wall time to stroke 5 of the same points was 247 s with two runs of 16 threads (which then slowed from 64 s to 3600 s per stroke and ended at a 10-hour timeout with no run finished), 1288 s with four runs of 4 threads, 820 s with two runs of 8 threads and 233 to 273 s with nine runs of 1 thread; on a shared machine the 16/13.2 mm runs go with `--jobs 9 --threads 1` (CAOS_ChancaDEM#152). Wave 1 is a maximin Latin hypercube; a later wave takes its design from the file of the wave
before it, a held-out wave from the region of the wave of its number. A wave file states the design, every run with its status and
outputs, the share of its batch that passed and how it entered the emulator, the failed runs (recorded, never repaired), the emulator's
hyperparameters and leave-one-out diagnostics, and the share of the candidates that are not implausible under each failed-run rule (and, under the screen, the candidates the classifier rules out). Under
the rule of 2026-12-12 (the primary one from wave 3) a run that stalled or reached the stroke limit enters with its whole-run figures, as
drained when its batch passed at least 99 percent of its mass and as choked below that (its throughput is then an upper bound and the file
says so); a contact overflow is run again once with the package's `max_contacts` at 64 under a key of its own; a worker error never enters.
Under the rule `2026-12-12-choke-screen` (the primary one from wave 4) a choked run is no value of the emulators: they see the
complete and drained runs, and a least-squares Gaussian-process classifier on labels +1 (complete or drained) and -1 (choked) rules out
the candidates it predicts below 0, so the neighbourhood of a choked chamber leaves the region. Under the rule of 2026-12-08 only
completed runs enter. Running waves 1 and 2 again rewrites their files under the current rule from the
stored runs; only the run again after a contact overflow is new. When the region of a calibration wave (waves 1 to 3)
is empty under the primary rule and its emulators are fitted, the next calibration wave is still designed (DM-057, the amendment of
2026-12-22 of the methods plan): the nine points are the maximin subset of the candidates not implausible under the rule of 2026-12-12 that the
choke screen keeps (`design.method` `empty_region_fallback`, `design.fallback.source` `2026-12-12-screened`) or, when there are none, of the
1,000 candidates (1 percent) of least implausibility under the primary rule (`least_implausibility`, with the pool's largest implausibility); the
file states the pool and the counts, and the wave before it states in `next_wave.reason` which pool the next wave is drawn from. Clause 1, kill 1
and kill 3 are still read at wave 4 under the primary rule, and the held-out waves are drawn from wave 4's region under it. Any other wave drawn from
an empty region (a held-out wave, a wave after wave 4, a wave after one with no emulator) is not designed: the command says so and exits with 3,
which is the study's kill condition, not an error. The command refuses a `crushdem`
below 0.10.0 (below 0.11.0 with `--space size-law`) and prints the install line. One run of the 63/52 mm feed is about an hour; nine at a time use nine cores.

The document of the study (requirements DM-044 to DM-047, catalog row `dem-history-match`) is built from the wave files once the study
has read its verdict:

```bash
python data-pipeline/run.py history-match --document --runs data/examples/history-match            # writes data/derived/dem/history-match.json
python data-pipeline/run.py history-match --document --runs data/examples/history-match --output <root>   # <root>/dem/history-match.json
python data-pipeline/run.py history-match --document --space size-law --runs data/examples/history-match-size-law   # data/derived/dem/history-match-size-law.json
```

The wave files it reads are committed in `data/examples/history-match/` (DM-050): a study copies its analysed wave files there
from its runs folder when it reads its result, and the raw run records stay in the data root. The generation workflow builds the
document from that folder after the particle document, so `scripts/local/02_generate-data.ps1 --release` (or `.sh`) stages it with
the rest; before 0.19.000 no step built it and the release bake was refused at `Partial stage: data/derived/dem/history-match.json`.
The size-law study (eight parameters, crushdem 0.11.0) keeps its wave files in `data/examples/history-match-size-law/` (DM-059),
and the workflow builds its document after the seven-parameter one (0.20.000).

It also lists the document in the `files` of the index of the same root when that index exists (`data/derived/manifests/index.json` by default; none is
written where none exists), so the web finds it without a second bake (DM-049). The command only reads the wave files: it runs and designs nothing, writes nothing into the runs folder, names the files by file name
and gives the same bytes for the same files (about five seconds: wave 4's region is rebuilt under the primary rule, with its fixed
seeds). The document states the parameters, the measurement of each feed, every calibration wave (each run with its ratios to the
measurement, the region under each failed-run rule, the choke screen, the predicted ratios, the closest run), every held-out point
with its ratios and whether it meets the held-out condition (a choked run never does) and, against the rules written before the runs,
clause 1 (the region reaches a throughput ratio of 0.8 to 1.25 and a power ratio of 0.7 to 1.3: its survivors, `in_box` and the share of
the region), clause 2 (at both held-out feeds a throughput ratio of at most 1.5 and an energy ratio of at least 0.5, read per parameter
set), the three kills with their evidence and the result: `killed`, `accepted`, `neither` or `pending`. When a wave file from 1 to 4 or a
held-out file is absent the document is built from the others, the result is `pending` with the files named and the clauses that need
them are null; when none exists the command prints why, exits with 3 and writes nothing. Re-run it after any wave file changes and
after each release (a document of an older version reads `stale`).

The size-law study has a document of its own (requirements DM-054 to DM-056, catalog row `dem-history-match`, contract 1.1.0), built the same way
from the wave files of its own folder, and never mixed with the seven-parameter one:

```bash
python data-pipeline/run.py history-match --document --space size-law --runs <size-law wave files> --output <root>   # <root>/dem/history-match-size-law.json
```

It states the eight parameters, every reading above and, in addition, kill 4 (`verdict.kills.size_law_not_carrying`: no point meets the held-out
condition at both feeds, so the size law within its physical range does not carry the gap; it fires exactly when clause 2 is evaluated and not
met) and the edge reading (`verdict.edge`: the points meeting at both held-out feeds with their `size_exponent`, the threshold 2.25 (the upper end
2.30 less 0.05) and `at_edge`, true when every such point is at or above it). The `result` is `killed` when any of the four kills fired, else
`at_edge` (both clauses hold and the only points meeting lie at the edge of the physical range: reported as such, not as an acceptance), else
`accepted`, else `neither`, and `pending` as above. A folder of the other space is refused before anything is built or written. The index lists the
document only when it exists, and the readiness of the row reads the seven-parameter document and goes `stale` when either document was baked by
another version.

The product size of the runs is read from their stored records, which stay in the data root, once a study has its runs (requirement DM-069):

```bash
python data-pipeline/run.py history-match --products --runs <the study's folder>                      # writes products.json there
python data-pipeline/run.py history-match --products --space size-law --runs <the size-law folder>
```

The file is committed beside the wave files in `data/examples/`. No rule of the study reads it: the technical report states it beside the result.

### Replicates over seeds

A wave runs each point once, with the random draws of seed 1 (every sphere fed, its fracture energy and the fragments of every break). `seed-replicates` runs the points of an analysed wave again with other seeds and
changes nothing else (requirements DM-060 and DM-061):

```bash
python data-pipeline/run.py seed-replicates --space size-law --wave 4 --seeds 2,3 --runs <folder>                        # the three feed classes
python data-pipeline/run.py seed-replicates --space size-law --wave 4 --seeds 2,3 --runs <folder> --feed 63/52 --jobs 9   # one feed class
```

The folder holds the wave files; the runs are stored in it by key, so an interrupted command resumes when it is run again. It writes
`replicates-wave-04.json` for the 63/52 mm feed and `replicates-wave-04-<feed>.json` for the others: every point at every seed, the wave's own run
included, with its status, its entry under the wave's failed-run rule and its ratios to the measurement. It reads no verdict and changes no wave file.

A run that locks its last rocks waits 40 strokes before it is called stalled, and its whole-run figures count them. Once the study has its runs, one
command reads every such run to the last stroke that passed rock (requirement DM-079) and writes `last-passages.json` in the folder; the wave's own
runs keep their records in the folder of their study, which `--records` names. The file is committed with the others, and the document is built from it:

```bash
python data-pipeline/run.py seed-replicates --last-passages --space size-law --runs <folder> --records <the size-law folder>
```

`pipeline.dem.seed_readings.read(<folder>, <space>)` reads those files with the four calibration waves (requirement DM-062): the spread between seeds
at each feed with its interval, how many held-out readings change with the seed, the held-out condition on the geometric mean of each point's runs, and
the calibration region with that spread as the emulators' noise and as a term of the implausibility. Its outcome is `pending`, `spread_not_carrying` or
`to_confirm`; these runs never accept a point, because they chose it. The points to confirm run again with seeds nobody read (requirement DM-063):

```bash
python data-pipeline/run.py seed-replicates --space size-law --confirm --runs <folder>      # the points, both held-out feeds and seeds 4, 5 and 6 come from the rules
```

It writes `confirmation-wave-04-<feed>.json`, and the outcome becomes `confirmed` or `not_confirmed` on those runs alone. A confirmed point was never run at
the calibration feed, whose nine points are others; it runs there with the seeds 1, 2 and 3 (requirement DM-071):

```bash
python data-pipeline/run.py seed-replicates --space size-law --calibration-check --runs <folder>
```

It writes `calibration-check-wave-04.json`. Its reading, `inside` or `outside` the acceptance box, changes neither the outcome nor the acceptance.

Whether the throughput and the power of a confirmed point depend on the time step of the simulation is read by running it at both held-out feeds with
the seeds 1, 2 and 3 at half the step of the case, with the feed, breakage and discharge services keeping their interval of simulated time
(requirement DM-072):

```bash
python data-pipeline/run.py seed-replicates --space size-law --step-check --runs <folder>
```

It writes `step-check-wave-04-31.5-26.5.json` and `step-check-wave-04-16-13.2.json`; until both exist the document states no step check. A quantity
`moves` when the mean of the logarithm of its ratio at half the step differs from that of the same point, seeds and feed at the case's step by more
than both 0.05 and two standard errors of the difference, and `holds` otherwise; the reading also states whether the point still meets the held-out
condition at half the step. It changes neither the outcome nor the acceptance.

The product reads one document of all of it (requirements DM-064 to DM-066, contract `dem-seed-replicates`):

```bash
python data-pipeline/run.py seed-replicates --document --space size-law --runs <folder>                    # data/derived/dem/seed-replicates.json
python data-pipeline/run.py seed-replicates --document --space size-law --runs <folder> --output <root>    # <root>/dem/seed-replicates.json
```

It runs nothing and reads the folder only. It states the outcome, the variance between seeds at each feed, every point with each of its runs
(seed, origin, status, entry, share passed and ratios, the wave's own run included), the held-out condition on the mean, the calibration region
with and without the spread, the confirmation when it was run, the measurements, the thresholds and the names of the files. While a file is
missing the outcome is `pending` with its name. With no replicate file, or an invalid one, it exits with status 3 and writes nothing. When the root
has an index, the index lists the document and readiness states it.

The replicate files and the two confirmation files of the released study are committed in `data/examples/history-match-size-law/` beside the wave files, and the generation workflow builds the
document from them after the size-law one (requirement DM-070).

### The chamber the paper draws

The runs of the laboratory jaw in the chamber its paper draws are made apart from the product, one set after the other, each with its rules written before its first run. Two
commands bring them in (requirements DM-080 and DM-081, contract `dem-drawn-chamber`). The first reads the raw records of the sets into one compact file; it is run once, by
whoever holds the records, and its result is committed:

```bash
python data-pipeline/run.py drawn-chamber --collect <set>=<folder> [<set>=<folder> ...]    # data/examples/drawn-chamber/runs.json
```

The sets are `published_model`, `paper_friction`, `friction_from_middle_feed`, `friction_from_coarse_feed` (with its second half, `account_before_correction`) and `corrected`. The
second builds the document from that file, from `least-energy.json` beside it and from the installed package. It runs no simulation:

```bash
python data-pipeline/run.py drawn-chamber                    # data/derived/dem/drawn-chamber.json
python data-pipeline/run.py drawn-chamber --output <root>    # <root>/dem/drawn-chamber.json
```

It states both chambers in section, every run with how it ended and whether it counts, the means at each fitted friction against the acceptance box, the energy account of the corrected
runs, and the least energy that two breakage laws ask for. While a committed file is absent it exits with status 3 and writes nothing. `least-energy.json` is written by
`manuscripts/comminution-studio/figures/measure_least_energy.py`, and `--over` adds to it the same rocks broken with more energy than each needs.

### The jaw tests with a varied feed

`jaw-tests` reads `data/examples/jaw-tests.csv` (23 tests of one granite in one laboratory jaw at one setting, CC BY 4.0) and the stored predictions of a
pretrained model the product does not ship (`data/examples/jaw-tests-tabpfn.json`), runs both hold-out protocols (one test out, one mixture out) and writes
`data/derived/jaw-tests/study.json` (contract `jaw-tests-study`). `all` fits every fold with
the choices the released document stores, without a search, while the methods' code and the tests are the same; after a change of either, run `jaw-tests`. The feed-dependent breakage operator, the proposed method, did not pass
the rule written before any fit. Without the table, or with a rejected row, nothing is written; without the stored predictions the study is built without
that method and says so.

## Check

```bash
.venv-pipeline/bin/python -m pytest             # (Scripts/python.exe on Windows) the pipeline tests, sandboxed
./scripts/smoke.sh                              # contract 2 and 3 over the committed artifacts, and the engine's unit constants
.venv-pipeline/bin/python scripts/check_readiness.py
.venv-pipeline/bin/python scripts/check_contracts.py docs/contracts/catalog.md --repo-root .
```

The pipeline tests run in a sandbox that fails the session if a committed artifact changes. The site and the web tests are
in `frontend/` (`npm ci`, `npm run dev`, `npm run build`, `npm test`, `npm run gate`; `npm run dev` copies the declared
artifacts first). `scripts/dev.sh` and `scripts/dev.ps1` start the frontend (and the API only when it is activated).

## The notebook environment

`.venv-notebooks` holds the notebook stack (`notebooks/requirements.txt`, exact pins). `python scripts/run_notebooks.py
--check` executes the notebooks on copies and writes nothing; `python scripts/check_notebooks.py` checks them statically.
The notebooks themselves and their conventions are guide 08.

The run is deterministic for a seed and an operating point; see [architecture 02](../architecture/02_determinism-and-trace.md).
