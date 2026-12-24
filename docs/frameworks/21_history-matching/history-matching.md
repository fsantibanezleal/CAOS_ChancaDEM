# Method, history matching of the particle simulation (M17)

## What it is

The particle simulation of the laboratory jaw ([card 07](../07_dem_pbm_landscape/dem-pbm.md)) passes 2.2 to 3.3 times the
measured throughput, and no test of the paper measures the settings that decide its work per kilogram. History matching asks
which values of those settings the measured throughput and net power do **not** rule out. It names no best value: it removes
what cannot be right, wave after wave, and what is left is then tried at two feeds that took no part in the search.

Two studies were made with one tool, `python data-pipeline/run.py history-match`:

| Study | Space | Package | Document |
|---|---|---|---|
| Seven settings | the scale of the fracture energy, the damage coefficient, two coefficients of restitution, the scale of the rolling friction, the throw and the nip angle | `crushdem` 0.10.0 | `data/derived/dem/history-match.json` |
| Size law | the same seven and the exponent of the size law of the fracture energy | `crushdem` 0.11.0 | `data/derived/dem/history-match-size-law.json` |

Both documents follow the catalog row `dem-history-match` and are shown in the Particle simulation tab of the App.

## Theory and equations

**Outputs.** A run at the 63/52 mm feed gives the logarithm of the ratio of its whole-run throughput $`Q`$ and net power $`W`$ to the
measurement. $`T`$, $`P`$ and $`E`$ are the ratios of the throughput, the net power and the energy per kilogram:

```math
z_1 = \ln\frac{Q}{Q^{\mathrm m}},\qquad z_2 = \ln\frac{W}{W^{\mathrm m}},\qquad T = e^{z_1},\quad P = e^{z_2},\quad E = \frac{P}{T}
```

**Emulator.** One run takes about an hour, and a region is read on 100,000 candidates, so a Gaussian process stands in for the
simulation (Rasmussen and Williams 2006): a squared-exponential kernel with one length scale per setting on the unit cube, a constant
mean and a fitted noise, by maximum likelihood. Its leave-one-out errors are reported with every wave.

**Implausibility.** The distance of the emulated mean from the measurement, in standard deviations of everything that is uncertain
(Craig et al. 1997; Vernon, Goldstein and Bower 2010):

```math
I_j(\mathbf x) = \frac{\lvert \mu_j(\mathbf x) \rvert}{\sqrt{s_j^2(\mathbf x) + v_{\mathrm{obs},j} + v_{\mathrm{disc},j}}},\qquad \max_j I_j(\mathbf x) \le 3 \iff \mathbf x\ \text{is not implausible}
```

$`s_j^2`$ is the variance of the emulator, $`v_{\mathrm{obs}}`$ the noise of the measurement and $`v_{\mathrm{disc}}`$ the discrepancy
of the model, set before any run to $`0.10^2`$ for the throughput and $`0.15^2`$ for the net power. The cutoff of 3 is the three-sigma
rule of Pukelsheim (1994).

**Choke screen.** When the chamber fills and the run never passes its batch, its throughput says how far it got before it was
stopped. Such a run is never a value of an emulator. It teaches a classifier instead: a second Gaussian process on the labels
+1 (the batch passed) and -1 (the chamber choked) rules out a candidate where its mean is below 0.

**Waves.** Wave 1 is a maximin Latin hypercube of nine points. Each later wave is a maximin subset of nine points of the region the
wave before it left. After four waves the nine points of the last region are run at 31.5/26.5 mm and at 16/13.2 mm.

**The size law.** The second study varies the exponent $`\varphi`$ of the median fracture energy of Tavares (2022), from 1.30 to 2.30:

```math
E_{50}(d) = s\,E_\infty(\varphi)\left[1 + \left(\frac{d_0(\varphi)}{d}\right)^{\varphi}\right]
```

The package refits $`E_\infty`$ and $`d_0`$ through the two coarse single-particle classes at each $`\varphi`$, so the exponent moves
mainly the strength of the small sizes; $`s`$ scales every size alike. If a region of waves 1 to 3 is empty, the next wave is
drawn from a wider pool, written in the wave file (guide [01](../../guides/01_precompute-pipeline.md)).

## The rule, written before the runs

- **Clause 1**: at least one candidate of the last region has emulated ratios inside $`0.8 \le T \le 1.25`$ and $`0.7 \le P \le 1.3`$.
- **Clause 2**: at least one of the nine points has $`T \le 1.5`$ and $`E \ge 0.5`$ at **both** held-out feeds. It is read per point,
  because a set of settings is one model. A choked run never meets it.
- **Kills**: the last region is empty; every run of a held-out feed has $`T \gt 2`$ and none choked; the region needs a value outside a
  range; and, in the size-law study only, no point meets clause 2, which says that the size law does not carry the gap.
- The result is `accepted` when both clauses hold and no kill fires, `killed` when any kill fires and `neither` otherwise. In the
  size-law study a result that rests only on exponents of 2.25 or more is `at_edge`, which is not an acceptance.

## The result, read from the documents

| | Seven settings | Size law |
|---|---|---|
| Candidates left after wave 4, of 100,000 | 26157 | 7983 |
| Of them inside the box of clause 1 | 2572 | 942 |
| Calibration runs inside the box | none | w02-p3, w04-p0 |
| Points that meet clause 2 at 31.5/26.5 mm | p2 | p3, p4, p7 |
| Points that meet clause 2 at 16/13.2 mm | p1, p7, p8 | p0, p5, p6 |
| Points that meet it at both | none | none |
| Result | `neither` | `killed` |

- Some settings match the coarse feed. In the size-law study two runs do so themselves, not only their emulators.
- No setting holds at both finer feeds. The points that hold at one are not the points that hold at the other, in either study.
- The exponent of the size law does not repair that. Its study ends by the kill written for that outcome.
- The product size is not matched either. The paper measured it at each feed and no rule reads it. In every run of both studies that
  completed or drained, the product is coarser than the measured one (`products.json` beside the wave files; requirement DM-069).
- **No calibrated particle model is claimed.** The App and the comparison of card 07 keep the released settings.

## Constants and where they are

`data-pipeline/pipeline/dem/history_match.py` holds the ranges, the cutoff, the variances, the seeds, the emulator, the screen and the
design of the waves; `hm_document.py` in the same folder reads the wave files and applies the rule. The emulator is numpy only.

## Where it runs

Offline, on a workstation, never in CI, in the browser or in a release bake. A wave is nine runs of one thread each, about an hour at
the coarse feed and several hours at the fine one. The wave files are committed in `data/examples/history-match/` and
`data/examples/history-match-size-law/`, and the bake rebuilds both documents from them in seconds.

## Tests

`tests/test_history_match.py` (the emulator, the screen, the design of a wave, the rule), `tests/contracts/test_dem_history_match.py`
(the schema and the statements of both documents), `tests/test_hm_products.py` (the product size of the runs) and
`tests/test_documentation_facts.py` (the table above against the documents).

## Where it stops being valid

- Each point is run once, with one seed. A seed draws the size and the place of every sphere fed, its fracture energy and the
  fragments of every break, so part of a difference between two points is chance; how much is not measured here.
- The region is a statement about emulators fitted to at most 36 runs in seven or eight dimensions. At a length scale near its lower
  bound they cannot map an output, and the region is then wider than the measurement warrants.
- The discrepancy variances and the cutoff are choices, not measurements. The technical report varies both.
- One laboratory jaw, one ore, three feeds. Nothing here is about a plant machine.
- One chamber: two flat plates, 15 to 25 degrees apart. The paper prints no angle, and its section of the machine draws the plates 32 to
  35 degrees apart with the lower part of the swing plate curved ([card 07](../07_dem_pbm_landscape/dem-pbm.md)). A setting ruled out
  here is ruled out for the simulated chamber, not for the machine.

## What it is not

- Not an optimisation: no point is named as the best one.
- Not a Bayesian calibration: there is no posterior on the settings. [CrusherBayes](../19_crusherbayes/crusherbayes.md) is one, for another
  model and other data.
- Not a proof that the particle method cannot match the jaw. It says that these settings, in these ranges, do not.

## References

- Craig, Goldstein, Seheult and Smith 1997, [doi:10.1007/978-1-4612-2290-3_2](https://doi.org/10.1007/978-1-4612-2290-3_2)
- Vernon, Goldstein and Bower 2010, [doi:10.1214/10-BA524](https://doi.org/10.1214/10-BA524)
- Rasmussen and Williams 2006, *Gaussian Processes for Machine Learning*, [gaussianprocess.org/gpml](https://gaussianprocess.org/gpml/)
- Pukelsheim 1994, [doi:10.1080/00031305.1994.10476030](https://doi.org/10.1080/00031305.1994.10476030)
- Barrios et al. 2020, [doi:10.3390/min10080717](https://doi.org/10.3390/min10080717) (the machine and its measurements)
- Tavares 2022, [doi:10.14356/kona.2022012](https://doi.org/10.14356/kona.2022012) (the size law)
