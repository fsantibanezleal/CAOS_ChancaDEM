# Measured resources of ChancaDEM

The evidence behind the numbers of the [`SDD.md`](SDD.md) sections Resources, Lanes and Deploy driver, for release 0.17.000,
and what releases 0.21.000, 0.20.000, 0.19.000 and 0.18.000 measured again (the next four sections).

## Release 0.21.000

Release 0.21.000 adds one document to the bake: the replicates over seeds of the size-law study (`dem/seed-replicates.json`), which
the generation builds from its committed replicate, confirmation and check files in `data/examples/history-match-size-law/`
(requirement DM-070). Its particle document stays on `crushdem` 0.11.0 and is built from the stored runs of 0.20.000. Measured on
2026-12-24 with `tools/audit/measure_command.py`:

```
$ (cwd .) bash scripts/local/02_generate-data.sh --release      # models, all, dem, both history matchings and the replicates in one staged tree, then promoted
bake: exit 0, 3047 s, peak 1478 MB over the processes; 91 documents valid, the set promoted
```

The time is not comparable with the 1748 s of 0.20.000. The workstation has 8 performance and 16 efficiency cores (32 logical processors), and
the power throttling of Windows kept this bake, a process without a window, on the efficiency cores, shared with other processes. It was read as
processor time gained per second of wall time: the CrusherBayes sampler got about a sixth of a core per process, and five simulations beside it went
from 0.4 to 1.0 of a core each when the throttling was turned off for them (`SetProcessInformation`, `ProcessPowerThrottling`).

The bake ran in a separate copy of the repository, from the training of the models to the documents. Compared key by key with release
0.20.000, no number of any document changes and the `.onnx` files are the same bytes. What changes: 65 version stamps in 55 documents (45 in
40 of the bake, 20 in 15 of the contract fixtures), the source of one limit of the particle document (the paper draws its chamber
without printing the angle), the entries of the new document in the index and the readiness, and, in the readiness, the version of the
contract `dem-run` (4.0.1 to 4.0.2, a change of its description) and the digest of the catalog.

## Release 0.20.000

Release 0.20.000 adds one document to the bake: the size-law study of the history matching
(`dem/history-match-size-law.json`), which the generation builds from its six committed wave files in
`data/examples/history-match-size-law/` (requirement DM-059). Its particle document is on `crushdem` 0.11.0. Measured on
2026-12-23 with `tools/audit/measure_command.py`, beside the particle runs of the next studies on the same machine, so the time is an upper
figure:

```
$ (cwd .) bash scripts/local/02_generate-data.sh --release      # models, all, dem, both history matchings in one staged tree, then promoted
bake: exit 0, 1748 s, peak 1409 MB over the processes; 89 documents valid, the set promoted
```

A second bake of the release ran the same day in a separate copy of the repository, from the training of the models to the documents
(`02_generate-data.sh --release`, stored particle runs). Its 74 files under `data/derived` equal the committed ones byte for byte, the
`.onnx` files included; the document of the size-law study was built again there after its last run (the copy's first build held a
stand-in for it).

The nine runs on `crushdem` 0.11.0 (`.wall.json` beside each raw record): 2616, 1563 and 2757 s for `single_particle` at 63/52, 31.5/26.5 and 16/13.2 mm; 4532, 2634 and 8583 s for `open_side_from_product`; 3852, 3300 and 3211 s for `fed_at_measured_rate`;
33,047 s summed, at most five at a time with one thread each, beside the waves of the study. A session exit on
2026-12-22 stopped four of them, which ran again from the start; only their complete runs are timed. Their memory was not
monitored. Every raw record equals its 0.10.0 record in every value (`compare_records.py`, 9 pairs, no finding), and the document
they give equals that of 0.19.001 but for `package.version`. They take 8,059,319 bytes in 21 files in `<data root>/chancadem/dem-runs`.

The waves of the size-law study (`data/examples/history-match-size-law/`, `runs[].wall_s`), at most nine runs in parallel with one
thread each:

```
$ (cwd .) python.exe data-pipeline/run.py history-match --space size-law --wave N --runs <training root>/chancadem-hm-size-law --feed <feed> --jobs 9 --threads 1
```

The 36 calibration runs took 130,532 s summed (605 to 9,241 s each; the longest run of a wave 7,225, 3,833, 9,241 and 4,553 s) and
the 18 held-out runs 109,701 s (the longest 26,183 s), 240,233 s in all. Their memory was not monitored; a worker held about
0.8 GB of committed memory.

## Release 0.19.000

Release 0.19.000 adds two documents to the bake: the reparameterisation document (`hp500-subspace`), which the HP500 step
now writes after the comparison document, and the history-matching document (`dem-history-match`), which the generation builds
from the six committed wave files in `data/examples/history-match/` (requirement DM-050); its particle document is on `crushdem`
0.10.0. Measured on 2026-12-13 with `tools/audit/measure_command.py`, beside other sessions' work on
the workstation, so the time is an upper figure:

```
$ (cwd .) bash scripts/local/02_generate-data.sh --release      # models, all, dem, history-match in one staged tree, then promoted
bake: exit 0, 1400.59 s, peak 1471.3 MB over the processes; 87 documents valid, the set promoted
```

Every artifact it wrote that 0.18.000 also wrote equals it but for the version stamps, except the particle document, whose only other
change is `package.version` (0.9.1 to 0.10.0), and the fixture index, which now lists the history-matching document. Two
earlier release bakes of this release were refused: the first at "Partial stage: data/derived/dem/history-match.json", because
the generation had no step that builds that document (fixed by DM-050), and the second at "readiness: stale", after 1,391 s and a
peak of 1,459.7 MB, because the history-matching command wrote its document without refreshing the readiness record (fixed under
DM-049: the command refreshes the files and the readiness of a root that holds an index).

The nine runs on `crushdem` 0.10.0 (`.wall.json` beside each raw record): 5451, 3653 and 5517 s for `single_particle` at 63/52,
31.5/26.5 and 16/13.2 mm; 8349, 5726 and 14634 s for `open_side_from_product`; 6508, 5374 and 5146 s for
`fed_at_measured_rate`; 60,358 s summed. All nine started together at about 11:43 on 2026-12-13 with `--jobs 9 --threads 1` and
the last ended at 15:47 (244 minutes of wall clock), beside the history-matching waves and other sessions' work. Their memory was
not monitored. The nine raw records with their wall-time files and the frames of the product's three runs take 8,059,316 bytes in
21 files in `<data root>/chancadem/dem-runs`. The document they give equals that of 0.18.000 field by field but for
`package.version`, and the three replay files are byte for byte those of 0.18.000.

The history-matching waves (the six committed wave files in `data/examples/history-match/`, `runs[].wall_s`) ran on the same
workstation and package with the command's defaults, nine runs in parallel with one thread each:

```
$ (cwd .) python.exe data-pipeline/run.py history-match --wave N --runs <training root>/chancadem-hm --feed <feed> --jobs 9 --threads 1
```

The 36 calibration runs took 152,635 s summed (497 to 12,247 s each; the longest run of a wave 5,010, 6,474, 12,247 and 5,596 s)
and the 18 held-out runs 109,073 s (the longest 14,256 s), 261,708 s in all. The first held-out wave at 16/13.2 mm, run two at a
time with 16 threads each as the guide then said, ended at its 10-hour timeout and was run again with these defaults
(CAOS_ChancaDEM#152); its times are not in the files. Their memory was not monitored.

## Release 0.18.000

Release 0.18.000 changes no stage of the bake; its only change of the pipeline is the particle document on `crushdem` 0.9.1
(contract `dem-run` 4.0.1). The measurements of 0.17.000 below stand for every stage it does not change. Measured on 2026-12-08,
unthrottled (CAOS_MANAGE `tools/audit/run_unthrottled.py`), with `tools/audit/measure_command.py`:

```
$ (cwd .) python.exe scripts/local/workflow.py generate --release      # models, all, dem in one staged tree, then promoted
bake: exit 0, 1535.4 s, peak 1616.8 MB over the processes; 83 documents valid, the set promoted
```

The particle-document stage alone (`run.py dem --runs <data root>/chancadem/dem-runs`) was measured on the documents of the
runs on `crushdem` 0.9.0 (2.01 s, peak 99.9 MB) and not again on 0.9.1: it reads the stored runs and runs no simulation. The release bake wrote every artifact equal to that of 0.17.000 but for the version
stamps, except the particle document. The first release bake of this release, on `crushdem` 0.9.0, was refused at
`documents: INVALID` after 1,831 s: the provider tree still held the particle document of 0.17.000 (schema v3), and the tree is
an input of the generation; the order a schema change needs is in
[`docs/guides/01_precompute-pipeline.md`](../guides/01_precompute-pipeline.md). The runs of 0.9.0 were then replaced: its
footprint rule counted as escapes the spheres thrown sideways out of the discharge opening, and the nine runs were made again
on `crushdem` 0.9.1, which decides an escape by the enclosure of the walls.

The nine runs on `crushdem` 0.9.1 (`.wall.json` beside each raw record): 3690, 2295 and 3403 s for `single_particle` at 63/52,
31.5/26.5 and 16/13.2 mm; 5046, 3606 and 5478 s for `open_side_from_product`; 3833, 3202 and 3092 s for `fed_at_measured_rate`;
33,645 s summed. All nine started together at 02:44 on 2026-12-08: eight ran with `--jobs 8 --threads 1` and ended within 5,046 s
(84 minutes), and the second case's fine run ran as a command of its own with `--threads 16` and ended after 5,478 s (91
minutes), so the stage took 91 minutes of wall clock. Their memory was not monitored. The nine raw records with their wall-time
files and the frames of the product's three runs take 8,059,320 bytes in 21 files in `<data root>/chancadem/dem-runs`. The
three replay files equal those of 0.17.000 byte for byte: the package removes an escaped sphere as it removed it before, so the
trajectories do not change.
Measured on 2026-12-06 on the development workstation (Windows 11, Python 3.12.15, Node 24.14.1, 32 processor threads) by
`tools/audit/measure_stages.py` of CAOS_MANAGE on `git archive` copies, each committed as one snapshot in a fresh repository
(the tests that read the repository through git run), so the working tree was never touched. Each stage ran under
`tools/audit/measure_command.py`, which reports the wall time, the peak memory of the command's whole process tree (polled every
20 ms) and the bytes of content under named folders. Three measurements:

- the training, the bake (which trains nothing and reads the trained models), the HP500 step alone and the particle document
  (`run.py dem` with `--runs` naming the stored runs of the release, so the stage rebuilds the document and its replay files from
  them and runs no simulation, as the release bake does), on a copy of `25f2b7b0996127619d117136a9d5e2627390c72d`, from 18:37 to
  20:52;
- the web install, build and unit tests and the Python suite, on a copy of `2693947b7e0475b2e5569be3fb2f22132a809fa8`, from
  22:13 to 22:39, with `CAOS_DATA_ROOT` unset and `CAOS_VENVS_ROOT` set to the venvs root (the commits after it change a browser
  check, a rule module of the particle view that the site imports only for a function they leave unchanged, one added web unit
  test, the documents and the report; no file of the pipeline);
- the particle runs from no stored run (the section below), in the working tree, from 14:06 to 20:52.

The load on the workstation. Every measurement ran while the machine was shared: other sessions' jobs, and this release's own
notebook runs, browser checks and measured gate; the training, the bake and the HP500 step also ran beside the particle runs. Their
times are upper figures and their memory peaks are their own. One more cause is now known (2026-12-06, 21:10): Windows power
throttling (EcoQoS) slows a process started in the background, and an agent's shell is one; two notebook kernels ran at about 35
percent of one core with the machine at 55 percent load and at 100 percent once their throttling was turned off. The first
measurement and the particle runs ran throttled; the second ran under CAOS_MANAGE `tools/audit/run_unthrottled.py`, which keeps a
job's whole process tree unthrottled, beside the release's measured gate and story check. The figures of release 0.16.000 (2026-12-02) were measured with the workstation to
itself for the pipeline stages: the training 37.6 s, the bake 22.8 min, the HP500 step 22.5 min.

## The stages

```
$ (cwd .) python.exe data-pipeline/run.py models
models: exit 0, 77.23 s, peak 468.5 MB; data/derived/models: 59745 bytes in 5 files
$ (cwd .) python.exe data-pipeline/run.py all
bake: exit 0, 4332.65 s, peak 1543.1 MB; data/derived: 3390277 bytes in 71 files
$ (cwd .) python.exe data-pipeline/run.py hp500
hp500: exit 0, 3631.54 s, peak 1542.8 MB; data/derived/hp500: 30568 bytes in 4 files
$ (cwd .) python.exe data-pipeline/run.py dem --runs <training root>/chancadem-017/dem-runs
dem: exit 0, 6.48 s, peak 101.5 MB; data/derived/dem: 3081412 bytes in 4 files
$ (cwd frontend) npm ci
install: exit 0, 13.74 s, peak 750.6 MB; node_modules: 342783472 bytes in 11560 files
$ (cwd frontend) npm run build
build: exit 0, 13.49 s, peak 716.1 MB; dist: 21902069 bytes in 178 files
$ (cwd frontend) npm test
webtests: exit 0, 13.78 s, peak 3577.1 MB
$ (cwd .) python.exe -m pytest -p no:cacheprovider --basetemp <temp root>/pt
tests: exit 1, 1552.19 s, peak 5598.6 MB
```

The Python suite: 2115 passed, 27 skipped and 4 failed, the four tests of the notebook runner's check, which need a temp root
(`CAOS_TEMP_ROOT`) that the measurement did not set; their file, run again on the same copy with it set, passes whole (300 passed),
so the suite of the release is 2119 passed and 27 skipped. Its peak memory counts the notebook kernels those runner tests start
(at 0.16.000, with no venvs root set, they were skipped). The web unit tests: 987 tests in 44 files. The bake's folder holds the trained models and
the committed particle document with its three replay files (3,081,412 bytes), which the bake does not write: it writes 249,120
bytes. (The test command leaves out `-q`, which the repository's `addopts` already sets: a second one hides pytest's count line.)

Against release 0.16.000, measured on 2026-12-02: the training took 37.6 s and now 77.2 s, the bake 22.8 min and now 72.2 min,
the HP500 step alone 22.5 min and now 60.5 min, the install 21.0 s and now 13.7 s, the build 8.2 s and now 13.5 s, the web unit
tests 7.0 s for 960 tests and now 13.8 s for 987, the Python suite 16.8 min and now 25.9 min. `data-pipeline/pipeline/hp500/`, the engine and the training code did not change
between `v0.16.001` and this release, so the longer times are the load and the throttling of the workstation, not a change of the
code; the memory peaks of the pipeline stages moved by 1 to 4 percent (the bake 1487 and now 1543 MB). The particle document is smaller (3,454,677 bytes
in 0.16.000, 3,081,412 now): the replay files hold the runs of crushdem 0.8.0.

## The particle runs

The nine runs of the particle simulation (three cases at three operating points) are not part of a release bake when their raw
records are stored. The release's bake read the runs made on 2026-12-06 from 10:09, one thread each, four at a time beside the
runs of the package's study, which wrote a wall-time file beside each raw record: 4,283, 2,536 and 3,890 s for the product's case
(63/52, 31.5/26.5 and 16/13.2 mm), 6,587, 4,118 and 10,064 s for the second case and 4,006, 2,817 and 2,700 s for the third.
They are kept outside the repository, in `<data root>/chancadem/dem-runs`, where a bake with `CAOS_DATA_ROOT` set finds them.
Their cost was measured again the same day from 14:06: the whole stage from no stored run, into a copy of the derived tree in the
training root, nine at a time, with `crushdem` 0.8.0:

```
$ (cwd .) python.exe data-pipeline/run.py dem --runs <training root>/chancadem-017/dem-runs-2 --jobs 9 --threads 1 --output <training root>/chancadem-017/bake2-root
demruns: exit 0, 24362.33 s, peak 1285.1 MB (sampled at intervals of 15 s or more from minute 43)
```

that is 6.77 h (406.0 min) for the nine runs, most of it the second case's run at the fine feed, which ran alone for its last
hours. The command ran before the monitor: its memory was sampled at intervals of 15 s or more (15.0 to 36.4 s, median 21.5 s)
by a second process from 14:48 (minute 43, when the nine runs had all started and three had ended) to the end, with a peak of
1285 MB over the processes together at about minute 107, when one run was still simulating; the first 43 minutes, with nine runs
at once, are not sampled, so the peak is a lower bound. It
wrote 11,143,752 bytes in 26 files: the document, its three replay files and the readiness document (3,084,587 in 5 files) and the
raw records with their frames and wall-time files (8,059,165 in 21 files), which is the disk figure of this stage in the report's
table. Its own wall-time files say 2,698, 1,522 and 3,026 s for the product's case, 3,935, 2,599 and 24,359 s for the second case
and 3,092, 2,385 and 2,340 s for the third.

The nine raw records and the three frame files it wrote are byte for byte those the release bake read, and so are the three replay
files (equal sha256 digests: the replay files 1,180,344, 917,416 and 836,200 bytes). The document `jaw-lab.json` (147,452 bytes)
differs from the committed one in one field, `engine_version`, 0.16.001 against 0.17.000: the runs started before the version of
the release was set. A bake from no stored run therefore reproduces the release's document at full size, all nine runs complete.
The runs used `crushdem` 0.8.0 installed from the wheel built at the package's release commit; the files of that installation equal
those of the wheel on PyPI (sha256 of the wheel `72b5d06b1ef86acf...`), and the pipeline and notebook environments were then
reinstalled from PyPI.

## The engine time and the trace size (the lane gate)

The canonical Python engine at each case's committed parameters, after one warm-up, as the median of seven runs; the figure
reported is the median over the 27 cases and the largest:

```
27 cases: median of medians 1.43 ms, max 1.84 ms
largest trace: 4127 bytes
```

Measured by `manuscripts/comminution-studio/figures/measure_resources.py` on 2026-12-06 at 22:40, unthrottled, while the
release's measured gate ran (1.19 and 1.39 ms at 0.16.000 with the workstation to itself). Both are far inside the lane gate's
budgets (1500 ms, 256 KiB), so every case is live-eligible; the browser re-runs the TypeScript engine, held to the Python engine by
the shared reference.

## The site

`npm run build` of the clean `git archive` copy of `2693947` (the second measurement) writes 21,902,069 bytes in 178 files, of
which 14,848,852 bytes are the ONNX Runtime WebAssembly binary, served by the site rather than a CDN so its version is the npm
package's. The five largest JavaScript chunks: `chamber3d-CqH608a-.js` 590 KB; `math-vendor-BZ_bdw18.js` 259 KB;
`index-CqqJyD_c.js` 219 KB; `react-vendor-CNP3Vp4U.js` 219 KB; `Methodology-DB6zMbQe.js` 209 KB. The committed artifacts under
`data/derived/` hold 3,390,277 bytes in 71 files, of which 3,081,412 are the particle document and its replay files (3,454,677
in 0.16.000, the six runs of crushdem 0.7.0; now the nine runs of crushdem 0.8.0). The report's site figure is measured on
that clean copy (`measure_resources.py --dist`), because a checkout whose `frontend/public` holds untracked files copies them
into its own `dist`.

## The browser checks

Not stages of the pipeline, and never run in CI; timed on the release build on 2026-12-06 for the record, both unthrottled
(`tools/audit/run_unthrottled.py`) and run side by side on the shared workstation, so their times are upper figures. The story
check with the particle view's own browser check (`npm run check:story`: 70 checks on the five story steps, 2,661 drawing checks
with the worst anchor at 1.2 px, and the particle view's layout on 24 measured pages) took 1,116 s (18.6 min). The measured
shell gate (`npm run gate`) passed 2,697 measured states with no failure in 4,240 s (70.7 min); it prints 327 waivers, the charts
whose zoom is off because the shell re-ranges the y axis on a zoom of x (shell known defect 75), each with its reason on the
page. At 0.16.000 (2026-12-02) the story check took 17.4 min and the gate 69.2 min for 2,697 states.
