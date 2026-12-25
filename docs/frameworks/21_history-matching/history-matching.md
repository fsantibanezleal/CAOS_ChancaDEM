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

Both documents follow the catalog row `dem-history-match` and are shown in the Particle simulation tab of the App. A third document,
`data/derived/dem/seed-replicates.json` (row `dem-seed-replicates`), repeats the last wave of the size-law study over seeds and checks
what the replicates found with half the time step; its section is below.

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

## The size-law study over seeds, and with half the time step

A seed draws the size and the place of every sphere fed, its fracture energy and the fragments of every break, so one run is one sample.
The nine points of wave 4 at each feed were run again with seeds 2 and 3 (81 runs read, 54 of them new).

**Spread.** With $`z_{ik}`$ the logarithm of a ratio in run $`k`$ of point $`i`$, the variance between seeds is pooled within the points
that have two or more usable runs (complete or drained):

```math
s^2 = \frac{1}{\nu}\sum_i\sum_{k=1}^{n_i}\left(z_{ik}-\bar z_i\right)^2,\qquad \nu = \sum_i (n_i-1)
```

**The readings.** The condition of clause 2 is read on the geometric means, $`\bar T = e^{\bar z^{(T)}} \le 1.5`$ and
$`\bar E \ge 0.5`$. A point that meets it at both finer feeds was chosen by its own result, so it is run again there with three new seeds and
read on those alone. The region of wave 4 is read a second time with $`s^2`$ as the noise of the emulators and as a term of the implausibility
(the constant form of Andrianakis et al. 2015). A set of settings is accepted when a point is confirmed and that region holds a candidate in
the box of clause 1.

**Two checks on a confirmed point.** It is run at the calibration feed, where the study never ran it, and read against the box of clause 1. And it
is run at both finer feeds with half the time step, with the same seeds. A quantity moves with the step when the change of its mean logarithm is above
0.05 and above two standard errors:

```math
\Delta = \bar z_{1/2}-\bar z_1,\qquad \mathrm{se} = \sqrt{\frac{s_{1/2}^2}{n_{1/2}}+\frac{s_1^2}{n_1}},\qquad \lvert\Delta\rvert \gt \max(0.05,\ 2\,\mathrm{se})
```

| Reading | 63/52 mm | 31.5/26.5 mm | 16/13.2 mm |
|---|---|---|---|
| Spread of the throughput between seeds, as a factor | 1.045 | 1.049 | 1.082 |
| Spread of the net power between seeds, as a factor | 1.036 | 1.063 | 1.091 |
| The same for the throughput, stopped runs read to their last passage | 1.045 | 1.053 | 1.035 |
| The same for the net power, stopped runs read to their last passage | 1.036 | 1.058 | 1.041 |
| Points that meet clause 2 on the mean | not read | p3, p4, p7 | p0, p4, p5, p6 |
| Points whose answer changes with the seed | not read | p0, p6 | p4 |
| p4 on its three new seeds, T and E | not read | 1.36, 2.09 | 1.44, 0.60 |
| p4 on the seeds of the replicates, T and P | 1.63, 1.64 | 1.35, 2.75 | 1.46, 0.84 |
| p4 with half the time step, T and P | not read | 1.63, 3.13 | 1.51, 1.34 |

- **The larger spread at 16/13.2 mm is one run that waited.** A run that locks its last rocks goes on for 40 strokes without a passage before
  the package calls it stalled, and the throughput and the net power of the whole run count them. Seed 3 of p2 passed its last rock on stroke
  84 of 124: its throughput ratio is 0.855 over the whole run and 1.262 to that stroke, and its energy per kilogram is 0.308 both ways. The
  document states both readings of every such run (`last_passage`) and the spread with them (`spread_to_last_passage`). The rules were
  written for the whole run and keep it, so no answer of the study changes; requirement DM-079.
- **One point meets the condition at both finer feeds, and new seeds confirm it.** By the rule written before the replicates the outcome is
  `confirmed`, and the size-law study keeps its own result, `killed`.
- **It does not stand.** p4 is outside the box at the calibration feed, and with half the time step it fails the condition at 31.5/26.5 mm (1.63
  against 1.5). At 16/13.2 mm its 1.51 is then too close to the limit for three runs to tell.
- The cause is the rolling resistance of `crushdem` 0.11.0, a torque of constant size against the spin. On a small loaded sphere one step of
  it changes the spin by more than the spin itself, so it turns the spin round at every step. The sphere loses its rolling resistance and a
  part of the grip of the plates, by an amount that depends on the step. Every particle run of this product so far used the torque.
- `crushdem` 0.12.0 replaces the torque by a spring. The study of the package ran p4 with it at both finer feeds: the throughput is the same at the
  step and at half of it, and over the limit (1.95 at 31.5/26.5 mm; 1.82 and 1.75 at 16/13.2 mm). At 63/52 mm the throughput holds too; whether the
  net power does is open, because it falls by 10 percent at half the step and its seeds are few. The spring has a limit of its own, which a
  restitution as low as the 0.139 of p4 can pass; the package computes it (`spin_step_number`) and warns.
- The region of wave 4 grows from 7983 to 15363 candidates of 100,000 when a difference between seeds is no longer read as an effect of the settings.
  It nearly doubles with a longer climb of the emulators' likelihood too (6173 to 11559), but the number of candidates in the box does not hold: 942 and
  934 with the study's fit, 753 and 2516 with the longer one. No conclusion rests on that number.

**The fit of the next matching.** `emulator_fit.py` answers the last point for studies designed from now on; the two studies keep the fit they fixed
before their runs. A fit climbs from at least 48 starts, 1200 steps each, and goes on until three climbs end within 0.01 of the best. The agreement
alone would not do: of the first 8 climbs on the throughput of the size-law study 5 agree at 3.268, and the best of 40 is 3.608. A maximum that one start in ten climbs
to is missed by 48 starts with probability 0.6 percent. The region is then stated with its range over the fits the runs do not tell apart from the
best, those whose losses of log likelihood add to at most 1.92. On the runs of the size-law study that gives:

| Region of wave 4 | Candidates: best fit | Least and most | In the box: best fit | Least and most |
|---|---|---|---|---|
| with the fitted noise | 6176 | 5631 to 13945 | 754 | 657 to 3023 |
| with the spread between seeds as the noise | 11564 | 7105 to 16737 | 2520 | 640 to 2887 |

The box is never empty, so what the study concluded from it stands; how many candidates it holds is known within a factor of about five.

## Constants and where they are

`data-pipeline/pipeline/dem/history_match.py` holds the ranges, the cutoff, the variances, the seeds, the emulator, the screen and the
design of the waves; `emulator_fit.py` the constants of the fit of the next matching; `hm_document.py` in the same folder reads the wave files and applies the rule. The emulator is numpy only.
`seed_replicates.py` makes the replicates, the confirmation and the two checks, `seed_readings.py` reads them (the two seed sets, the least
number of runs and the floor of 0.05 are constants there), and `seed_document.py` writes the document.

## Where it runs

Offline, on a workstation, never in CI, in the browser or in a release bake. A wave is nine runs of one thread each, about an hour at
the coarse feed and several hours at the fine one. The wave files are committed in `data/examples/history-match/` and
`data/examples/history-match-size-law/`, and the bake rebuilds both documents, and that of the replicates, from them in seconds.

## Tests

`tests/test_history_match.py` (the emulator, the screen, the design of a wave, the rule), `tests/test_emulator_fit.py` (the fit that checks
itself and the range of a region), `tests/contracts/test_dem_history_match.py`
(the schema and the statements of both documents), `tests/test_hm_products.py` (the product size of the runs) and
`tests/test_documentation_facts.py` (the two tables above against the documents). For the replicates: `tests/test_seed_replicates.py`,
`tests/test_seed_readings.py` and `tests/contracts/test_dem_seed_replicates.py`.

## Where it stops being valid

- Every run used the rolling torque that depends on the time step, and only two of the settings were run at a smaller step: p4
  and the calibration run w04-p4. The other points of both studies are what they are at theirs.
- The two studies read each point on one run. The replicates measured what a seed is worth for wave 4 of the size-law study only; three
  runs per point give one pooled variance per feed and cannot show one that changes with the settings.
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
- Andrianakis et al. 2015, [doi:10.1371/journal.pcbi.1003968](https://doi.org/10.1371/journal.pcbi.1003968) (the variance between runs of a
  stochastic simulator in the implausibility)
- Pukelsheim 1994, [doi:10.1080/00031305.1994.10476030](https://doi.org/10.1080/00031305.1994.10476030)
- Barrios et al. 2020, [doi:10.3390/min10080717](https://doi.org/10.3390/min10080717) (the machine and its measurements)
- Tavares 2022, [doi:10.14356/kona.2022012](https://doi.org/10.14356/kona.2022012) (the size law)
