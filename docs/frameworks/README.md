# Frameworks and methods

The research made binding: every engine ChancaDEM depends on is pinned (`requirements-precompute.txt`,
`data-pipeline/requirements.txt`, `frontend/package.json`) and documented here. Engine cards cover what, why, install and
use; method cards cover the algorithm and its provenance, in the form: what it is, theory and equations, constants as the
code has them, where it runs, tests, what it is not, references.

## Engines

| Card | Pin | Lane |
|---|---|---|
| [Whiten / Evertsson / Bond engine, Python and TypeScript](01_whiten-engine/whiten.md) | `data-pipeline/pipeline/model/crusher/` (canonical), `frontend/src/engine/` (live port) | offline and live |
| [PyTorch](02_pytorch/pytorch.md) | `torch==2.15.0` (CPU) | offline (train) |
| [ONNX, onnxruntime, onnxruntime-web](03_onnx-onnxruntime/onnx.md) | `onnx==1.23.2`, `onnxruntime==1.32.0`, `onnxruntime-web` 1.31.1 | offline export and evaluation, live inference |
| [NumPy](04_numpy/numpy.md) | `numpy==2.4.6` | offline |

## Methods

| Card | Ladder | Provenance |
|---|---|---|
| [Feed and sieve grid](10_feed-and-sieve-grid/feed-sieve.md) | M1 | Rosin and Rammler 1933 |
| [Breakage function](11_breakage-function/breakage.md) | M2 | JKMRC t10 (Napier-Munn et al. 1996), Austin et al. 1984 |
| [Classification](12_classification/classification.md) | M3 | Whiten 1972, Andersen and Napier-Munn 1988 |
| [Whiten population balance](01_whiten-engine/whiten.md) | M4 | Whiten 1972 |
| [Capacity](13_capacity/capacity.md) | M5 | Evertsson 2000 |
| [Jaw capacity and the laboratory jaw](20_jaw-capacity-sastri/jaw-capacity.md) | M15 | Sastri 1994; King 2000 and Donovan 2003 for the classification preset |
| [Regimes and nip angle](14_regimes-and-nip-angle/regimes.md) | M6 | the engine's rules |
| [Power model](09_power_model/power-model.md) | M7 | Bond 1952; the paper's form; a documented negative |
| [HP500 calibration](16_hp500-calibration/hp500-calibration.md) | M8 | Rocha et al. 2024 |
| [Envelope gate](15_envelope-gate/envelope.md) | M9 | the engine's rules, the HP500 support |
| [Campaign view](17_campaign/campaign.md) | M13 | Ma, Fan and He 2016 (the form of a liner wear model, not its parameters) |
| [Morrell's size-specific energy and the setting-only line](18_morrell-size-specific-energy/morrell.md) | M14, B-lin | Morrell 2009 (GMSG guideline, equations B4 and B5); ordinary least squares on the setting |
| [CrusherBayes](19_crusherbayes/crusherbayes.md) | BS-2 | Kennedy and O'Hagan 2001, Goodman and Weare 2010 |
| [CrusherCal](08_calibration_validation/calibration-validation.md) | M10 | leave-one-survey-out, controls, predictive band |
| [Surrogate MLP](05_surrogate/surrogate.md) | M11 | a population-balance emulator (Koh et al. 2021 as the state of the art) |
| [Denoising autoencoder](06_denoising-ae/denoising-ae.md) | M12 | reconstruction error as an extrapolation score |
| [Particle simulation (discrete element method)](07_dem_pbm_landscape/dem-pbm.md) | M16 | `crushdem`, run offline on one laboratory jaw; Barrios et al. 2020, Tavares 2022; Cleary and Sinnott 2015, Delaney et al. 2015 and Quist and Evertsson 2016 as the literature |
| [History matching of the particle simulation](21_history-matching/history-matching.md) | M17 | Craig et al. 1997, Vernon, Goldstein and Bower 2010; Rasmussen and Williams 2006 for the emulator |
| [A breakage operator that depends on the feed](22_feed-dependent-breakage/feed-dependent-breakage.md) | none, a study with a negative result | Broadbent and Callcott 1956, Baxter et al. 2004, Bilgili and Capece 2012; the tests of Bortnowski, Ozdoba and Krol 2026 |

Real-data calibration and validation anchor: Rocha et al. 2024 (Minerals 14(9):919,
[doi:10.3390/min14090919](https://doi.org/10.3390/min14090919), CC BY 4.0), the ten HP500 surveys; Duarte et al. 2021
([doi:10.3390/min11111256](https://doi.org/10.3390/min11111256)) is a second industrial cone fit that cannot serve as an
anchor (no throw, speed, ore properties or power; size data as plots only). The citations the site shows are in
`frontend/src/content/citations/core.ts`. Two print-only society papers the earlier cards named (Narayanan and Whiten 1988,
Karra 1982) have no open landing page and are not cited; the linked works that reproduce their methods are.
