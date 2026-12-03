# Measured resources of ChancaDEM

The evidence behind the numbers of the [`SDD.md`](SDD.md) sections Resources, Lanes and Deploy driver, for release 0.16.000.
Measured on 2026-12-02 on the development workstation (Windows 11, Python 3.12.15, Node 24.14.1, 32 processor threads) by
`tools/audit/measure_stages.py` of CAOS_MANAGE on `git archive` copies, each committed as one snapshot in a fresh repository
(the tests that read the repository through git run), so the working tree was never touched. Each stage ran under
`tools/audit/measure_command.py`, which reports the wall time, the peak memory of the command's whole process tree (polled every
20 ms) and the bytes of content under named folders. Three measurements:

- the web install, build and unit tests and the Python suite, on a copy of `6ae3771d0155d03d1ccebcd5bb761d3c6f02a6db`, from
  16:23 to 16:40, with `CAOS_DATA_ROOT` unset. The commits after it change the report with its table generator and its
  resources record, the changelog and the documents only;
- the training, the bake (which trains nothing and reads the trained models), the HP500 step alone and the particle document
  (`run.py dem` with the data root named in `CAOS_DATA_ROOT`, so the stage rebuilds the document and its replay files from the
  stored runs and runs no simulation, as the release bake does), on a copy of `6ae3771d0155d03d1ccebcd5bb761d3c6f02a6db`, from 17:56 to 18:42;
- the particle runs from no stored run (the section below), in the working tree at `13546a4`, whose pipeline is that of the
  release, from 14:17 to 17:12.

The load on the workstation. The second measurement ran with nothing else heavy on the machine (this work ran text edits, git, small single-threaded checks of the report's text and one reading agent; another product's session on the machine ran code edits and single-file unit tests; no simulation, suite, notebook, build or browser ran). During the first,
the release's own measured gate walked the built site in one headless browser, and one particle simulation of the third
measurement was running on one thread. The third ran under everything else this release did that afternoon: its Python suite
and the execution of its notebooks (14:17 to 14:40), browser checks of the built site (from 15:24), another product's browser
gates on the same machine, and the first measurement; its wall time is an upper figure, its memory peak is its own.

## The stages

```
$ (cwd .) python.exe data-pipeline/run.py models
models: exit 0, 37.57 s, peak 463.7 MB; data/derived/models: 59745 bytes in 5 files
$ (cwd .) python.exe data-pipeline/run.py all
bake: exit 0, 1370.78 s, peak 1486.7 MB; data/derived: 3763725 bytes in 71 files
$ (cwd .) python.exe data-pipeline/run.py hp500
hp500: exit 0, 1349.72 s, peak 1522.5 MB; data/derived/hp500: 30568 bytes in 4 files
$ (cwd .) python.exe data-pipeline/run.py dem
dem: exit 0, 1.65 s, peak 101.0 MB; data/derived/dem: 3454677 bytes in 4 files
$ (cwd frontend) npm ci
install: exit 0, 20.98 s, peak 743.9 MB; node_modules: 342780475 bytes in 11560 files
$ (cwd frontend) npm run build
build: exit 0, 8.17 s, peak 705.7 MB; dist: 22248960 bytes in 178 files
$ (cwd frontend) npm test
webtests: exit 0, 6.95 s, peak 3643.8 MB
$ (cwd .) python.exe -m pytest -p no:cacheprovider --basetemp <temp root>/pt
tests: exit 0, 1006.69 s, peak 469.9 MB
```

The Python suite: 1976 passed, 27 skipped. The web unit tests: 960 tests in 43 files. (The test command leaves out `-q`, which
the repository's `addopts` already sets: a second one hides pytest's count line.) The bake's folder holds the committed particle
document and its three replay files (3,454,677 bytes), which the bake does not write.

Against release 0.15.000, measured on 2026-11-23 and 2026-11-24 on the same workstation: the install took 93.5 s and now 21.0 s
(the package cache was warm), the build 30.6 s and now 8.2 s, the web unit tests 15.5 s for 769 tests and now 7.0 s for 960,
the Python suite 37.0 min for 1835 tests under the load of that night and now 16.8 min for 1976. The bake took 22.8 min with a
peak of 1487 MB (in 0.15.000, 72.5 min and 1426 MB under the load of that night, and 52.2 min by the log of the release bake
that ran before that measurement), the HP500 step alone 22.5 min and 1522 MB (63.2 min under load), the training 37.6 s and
464 MB (92.3 s). `data-pipeline/pipeline/hp500/`, the engine and the training code did not change between `v0.15.000` and this
release, so the shorter times are not a change of the code: this measurement had the workstation to itself, and the record
of 0.15.000 names the jobs of that release only, not what other work shared the machine. The suite gained 141 tests.

## The particle runs

The six runs of the particle simulation (two cases at three operating points) are not part of a release bake when their raw
records are in the data root. The release's bake ran them from 2026-11-29, 23:00, to 2026-11-30, 07:04, one thread each, two at a time beside
the runs of the package's study and other work on the machine, and wrote a wall-time file beside each raw record: 4,095, 2,507
and 6,217 s for the product's case (63/52, 31.5/26.5 and 16/13.2 mm) and 6,754, 4,329 and 14,424 s for the second case.
Their cost was measured again on 2026-12-02 from 14:17: the whole stage from no stored run, into a sandbox copy of the derived
tree in the training root, with `crushdem` 0.7.0 of the pipeline environment, under the same monitor:

```
$ (cwd .) python.exe data-pipeline/run.py dem --output <training root>/cdem-measure/derived --runs <training root>/cdem-measure/raw --jobs 3
demruns: exit 0, 10465.87 s, peak 600.0 MB
```

that is 2.91 h (174.4 min) for the six runs, three at a time, with a peak of 600 MB over the processes together. It wrote
13,107,420 bytes: the document and its three replay files (3,454,677) and the raw records with their frames and wall-time
files (9,652,743 in 15 files), which is the disk figure of this stage in the report's table. Its own
wall-time files say 1,436, 1,183 and 3,207 s for the product's case and 2,453, 1,723 and 7,305 s for the second case.
The document and the three replay files it wrote are byte for byte the committed ones (equal sha256 digests: `jaw-lab.json`
108,005 bytes, the replay files 1,076,320, 1,182,232 and 1,088,120 bytes), so a bake from no stored run reproduces the release's
document at full size, the calibration's run at the coarse feed stalling again. The runs used `crushdem` 0.7.0 as installed from
the wheel built at the package's release commit, whose package files have the digest of the files of the wheel on PyPI
(`bbbbf3b0c60a420a...`), the digest the raw records are keyed with; both environments were then reinstalled from PyPI, with the
same digest.

## The engine time and the trace size (the lane gate)

The canonical Python engine at each case's committed parameters, after one warm-up, as the median of seven runs; the figure
reported is the median over the 27 cases and the largest:

```
27 cases: median of medians 1.19 ms, max 1.39 ms
largest trace: 4127 bytes
```

Both are far inside the lane gate's budgets (1500 ms, 256 KiB), so every case is live-eligible; the browser re-runs the
TypeScript engine, held to the Python engine by the shared reference.

## The site

`npm run build` of the clean `git archive` copy of `6ae3771` (the first measurement) writes 22,248,960 bytes in 178 files, of
which 14,848,852 bytes are the ONNX Runtime WebAssembly binary, served by the site rather than a CDN so its version is the npm
package's. The five largest JavaScript chunks: `chamber3d-fcFkNPHy.js` 590 KB; `math-vendor-BZ_bdw18.js` 259 KB;
`react-vendor-CNP3Vp4U.js` 219 KB; `index-CusRSgHQ.js` 218 KB; `Methodology-C3z2eGkB.js` 202 KB. The committed artifacts under
`data/derived/` hold 3,763,725 bytes in 71 files, of which 3,454,677 are the particle document and its replay files (2,164,725
in 0.15.000: the replay of the three runs of the product's case, which now complete). The report's site figure is measured on
that clean copy (`measure_resources.py --dist`), because a checkout whose `frontend/public` holds untracked files copies them
into its own `dist`.

## The browser checks

Not stages of the pipeline, and never run in CI; timed on the release build on 2026-12-02 for the record: the story check with
the particle view's own browser check (`npm run check:story`: 70 checks on the five story steps, 2,599 drawing checks, and
2,084 checks of the particle view on 24 pages with 672 pointer and keyboard actions) took 17.4 min; the measured shell gate
(`npm run gate`) took 69.2 min for 2,697 measured states.
