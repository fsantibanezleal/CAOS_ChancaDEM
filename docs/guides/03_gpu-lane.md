# Guide, the GPU lane (dormant)

ChancaDEM has no GPU step. `requirements-gpu.txt` holds only an include of `requirements-precompute.txt` and a comment: no
CUDA package is pinned and no driver or runtime matrix is recorded, because none is needed.

## Why it stays dormant

- The canonical crusher engine is plain Python and evaluates a case in 1.5 to 2.9 ms (the lane gate's measurement,
  2026-10-27); the 27 cases take about 5 s, and the release bake about 23 min, a sampler
  that runs on the processor.
- The two learned models are tiny (11-64-64-32-10 and 14-16-6-16-14, a few thousand parameters), trained full-batch on
  6430 points: `run.py models` (train and held-out evaluation) took 59 s on the CPU on the documenting workstation (2026-11-21), with
  `torch==2.15.0` from the CPU index and one thread.
- The browser never needs the GPU: it runs the TypeScript engine and the ONNX graphs on WASM, single-threaded.

So the models train on the CPU in minutes at most, and the committed artifacts are produced offline regardless of lane.

## When it would be activated

Only if the offline engine genuinely needs CUDA. The discrete-element simulation with breakage that the product now runs
(the package `crushdem` on a laboratory jaw, [the particle simulation card](../frameworks/07_dem_pbm_landscape/dem-pbm.md),
[guide 01](01_precompute-pipeline.md)) uses the package's numba CPU path, pinned in `requirements-precompute.txt`; the package's
CUDA path is not used, and the product's earlier 2-D DEM tracer was removed in release 0.10.000. A CUDA path would be needed for
a larger bed, such as a cone, a much larger
sweep or model, or a Monte-Carlo wrapper around the engine. Then:

1. Pin the CUDA build in `requirements-gpu.txt` (an exact `torch==...+cu...`, or the DEM engine's own package) and record
   the driver and runtime in this guide.
2. On a CUDA machine: `.venv-pipeline/bin/python -m pip install -r requirements-gpu.txt`.
3. Document the engine in `docs/frameworks/<NN>_<tool>/`, with its card in the same form as the existing ones.
4. Keep the contracts: the GPU job still writes the same documents (the catalog rows), and the committed artifacts, not the
   GPU, are what the site replays. `scripts/check_tech_matrix.py` then requires the SDD technology table to list the new
   pins.

Training and the bake stay out of CI whatever the lane (ADR-0074).
