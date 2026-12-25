# Method, the discrete element method with particle replacement on a laboratory jaw (the package crushdem)

## What it is

The discrete element method (DEM) resolves a crusher chamber as flowing, colliding spheres under contact laws. Breakage is by
particle replacement: a sphere that meets its breakage criterion is removed and replaced by smaller spheres. ChancaDEM runs
it, offline, through the published package `crushdem` 0.13.0
([PyPI](https://pypi.org/project/crushdem/0.13.0/), a separate repository; the product declares no package of its own), on one
laboratory jaw crusher in three cases of its model (the product's case, fed by level with the chamber kept full to its feed
opening; a second case, a calibration of the open side; and a third case, a calibration that releases the batch at the measured
throughput of its feed class, whose throughput is therefore imposed and not predicted), and compares it
there with the measurement and with the product's population balance. The result is
the document `data/derived/dem/jaw-lab.json` (catalog row `dem-run`), shown in the Particle simulation tab of the App's
Validation group and taught in the Methodology topic of the same name. It is not part of the live lane and it never runs in
CI or in the browser.

## The method

**Contact.** A Hertz normal spring with the Tsuji damping fitted to the coefficient of restitution, a Mindlin tangential
spring with history capped by Coulomb sliding, and a constant rolling-resistance torque (the contact document of `crushdem`):

```math
F_n = \tfrac{4}{3}E^{*}\sqrt{R^{*}}\,\delta^{3/2} + \eta_n v_n,\qquad \eta_n = \alpha(e)\sqrt{m^{*}k_{nd}},\qquad k_t = 8G^{*}\sqrt{R^{*}\delta},\quad |\mathbf F_t| \le \mu\max(F_n,0)
```

Tsuji, Tanaka and Ishida 1992 ([doi:10.1016/0032-5910(92)88030-L](https://doi.org/10.1016/0032-5910(92)88030-L)) for the
damping, Mindlin 1949 ([doi:10.1115/1.4009973](https://doi.org/10.1115/1.4009973)) for the tangential force, Cundall and
Strack 1979 ([doi:10.1680/geot.1979.29.1.47](https://doi.org/10.1680/geot.1979.29.1.47)) for the method. The Hertz law is the
same in both cases; what changes from 0.15.000 is the stiffness. The contact in use is the one of the paper's own
single-particle curve (Fig. 6a, p. 7), with the ore mapped by that contact: the document's `model.contact` holds the effective
modulus against the steel, 1.58359e9 Pa, and between two spheres of the ore, 8.5988e8 Pa. The tabulated moduli of the paper's
Table 3 are about six times softer (an effective modulus of 2.63e8 Pa against 1.58e9 Pa, the package's study,
the STUDY document of the package, section 1), which the paper's own Fig. 6a contradicts.

**Breakage.** The single-particle model of Tavares 2022 ([doi:10.14356/kona.2022012](https://doi.org/10.14356/kona.2022012),
equation numbers of that paper): the specific fracture energy $`E`$ (J/kg) is an upper-truncated lognormal with median
$`E_{50}(d)`$ (equations 7, 8 and 10), damage accumulates below it (equations 11 and 12), and the progeny follow the t10 family
(equations 16 and 20):

```math
P(E) = \tfrac12\!\left[1+\operatorname{erf}\frac{\ln E^{*}-\ln E_{50}}{\sqrt{2\sigma^{2}}}\right],\quad E_{50}(d) = E_\infty\!\left[1+(d_0/d)^{\varphi}\right],\quad t_{10} = A\!\left[1-\exp\!\left(-b'\frac{e\,E_k}{E_{50b}}\right)\right]
```

Each sphere draws one uniform number when it appears, which fixes its fracture energy. The loading event of a sphere in a bed is
the compressive work of its contacts divided by its mass. The replacement conserves the parent's mass (the part below the
smallest kept sphere leaves as fines), conserves momentum, and bounds the Hertz energy that the placement leaves in the
overlaps. Two rules were added to the replacement in `crushdem` 0.7.0, each taken from the paper's single-particle data or from a
statement of the model (the breakage document of the package). First, the pieces of a sphere broken between plates, or in a packed
bed, may keep the load the parent held towards the outside (the fraction is 1), never more; the energy they hold in excess of that is
what the replacement injects, and it stays under its bound. Second, a sphere pressed to the largest overlap that any of the 90
single-particle tests survived (0.238 of its radius with the contact in use) breaks whatever its drawn fracture energy.

**The ore.** Derived from the paper's single-particle tests (the sample median force of 30 particles per class, digitised) with
the contact in use, and not calibrated to the jaw: $`E_\infty`$ and $`d_0`$ are fitted to the two coarse classes (the finest class is
left out and its misfit reported), and $`\varphi`$, $`\sigma^2`$, $`\gamma`$, $`A`$ and $`b'`$ are assumptions, most of them taken from one
rock of Tavares 2022 (the variance is limited to the upper end of the range of that paper); the document's `ore.derivation`
states each. No ore property was tuned to reach a band. The three changes of the model were made after the jaw results of
0.15.000 were known, as the package's study discloses (the STUDY document of the package, section 2); each takes its value from the paper's
single-particle data or from a statement of the model, and none was selected by its effect on a throughput, a power or a product
of the jaw.

## The case

The laboratory jaw crusher of Barrios, Jimenez-Herrera, Fuentes-Torres and Tavares 2020 (Minerals 10(8):717,
[doi:10.3390/min10080717](https://doi.org/10.3390/min10080717), CC BY 4.0): feed opening 140 by 90 mm, closed side 7.5 mm,
throw 10 mm, swing jaw at 6.0 Hz, batches of about 6 kg of three narrow feed classes, 63/52, 31.5/26.5 and 16/13.2 mm, each with
a measured throughput, net power and product. The paper tabulates one power (0.34 kW, 63/52 mm); the other measured values are
digitised from its figures by the package. The population balance predicts the same points with the laboratory-jaw module
(card [20](../20_jaw-capacity-sastri/jaw-capacity.md)): the capacity model of Sastri, a first estimate of the classification
parameters with the ranges of King for Symons cone crushers as a sensitivity band, Bond's energy per unit of work index and no
power. The bands were set before any run of the product's case: throughput within 10 percent, net power within 30 percent, the
reduction ratio F80 over P80 within 15 percent.

The product's case (the package's settings `single_particle_spring`) has the contact of the single-particle curve, the two rules of the
replacement, a throw of 10 mm (an open side of 17.5 mm) and a nip angle of 20 degrees, and reads no result of the jaw. The second
case (`open_side_from_product_spring`) changes the open side alone: it is read from the top size of the measured product (nothing
above 13.2 mm, Fig. 7a, p. 7), a throw of 5.7 mm. It reads one observation of the jaw, so it is a calibration, named as one
wherever it appears: its throughput and net power are held out, its reduction ratio is not, and its decisions are counted apart
from those of the product's case.

How the batch enters the chamber is part of the case since `crushdem` 0.8.0. The product's case is fed by level: at a service the
feed admits spheres only while no sphere in use reaches above the top of the plates, and places what it admits in one layer at
the bottom of the inlet box, so no column of spheres stands over the feed opening. The opening is 90 mm deep, 1.4 to 1.7 coarse
spheres across, and a standing column of the coarse feed can arch over it (Zuriguel et al. 2005,
[doi:10.1103/PhysRevE.71.051303](https://doi.org/10.1103/PhysRevE.71.051303), find a finite ratio of outlet to bead above which no
jam occurs, and cite earlier work that puts it between 5 and 10); the package's study of 0.7.0 found its stalled coarse runs held
in that column, above the chamber. The level was chosen by a rule the package's study wrote before its runs: the fullest level at
which every coarse seed completes. All five coarse seeds of that study complete with the chamber full to its opening, so that
is the level of the case. The third case (`fed_at_measured_rate_spring`) is the product's case with the batch released at the
measured throughput of its feed class, one sphere entering once half its mass has been credited. It reads the measured
throughput, so it is a calibration: its throughput is imposed by its feed and carries the decision `imposed`; its net power,
energy per kilogram and product are compared, and its decisions are counted apart from the other two cases'.

## The result, read from the document

State `available`: the nine runs of the three cases complete, all at the one overlap limit of 0.3, every one fed by level to the
top of the plates. The product's case and the population balance carry 27 decisions (three pairs of sides, three quantities,
three points): 1 is met (the net power of the particle simulation at the middle feed), 20 are not met and 6 are not compared
(the population balance states no net power). The second case is counted apart (9): 2 met (the net power at the middle feed,
the throughput at the fine feed) and 7 not met. The third case is counted apart as well (9): its three throughputs are set by
its feed and carry the decision `imposed`, not judged; its three net powers and three reduction ratios are not met.

| Feed (mm) | Side | Throughput, kg/h | Net power, kW | Reduction ratio |
|---|---|---|---|---|
| 63/52 | measurement | 798.7 | 0.340 | 8.60 |
| | particle simulation, product's case | 2649 (+232 percent, not met) | 0.203 (-40.1 percent, not met, not resolved) | 4.71 (-45.2 percent, not met) |
| | second case (calibration) | 1612 (+102 percent, not met) | 0.139 (-59.1 percent, not met) | 5.89 (-31.5 percent, not met; not held out) |
| | third case (calibration) | 819.5 (imposed: fed at 798.7) | 0.0438 (-87.1 percent, not met) | 4.45 (-48.3 percent, not met) |
| | population balance | 547.0 (-31.5 percent, not met) | no result | 10.56 (+22.7 percent, not met) |
| 31.5/26.5 | measurement | 937.2 | 0.1656 | 4.02 |
| | particle simulation, product's case | 2482 (+165 percent, not met) | 0.152 (-8.0 percent, met, resolved) | 2.25 (-44.1 percent, not met) |
| | second case (calibration) | 1536 (+63.9 percent, not met) | 0.124 (-25.1 percent, met, not resolved) | 2.81 (-30.2 percent, not met; not held out) |
| | third case (calibration) | 887.2 (imposed: fed at 937.2) | 0.0494 (-70.2 percent, not met) | 2.13 (-47.1 percent, not met) |
| | population balance | 826.2 (-11.8 percent, not met) | no result | 5.28 (+31.3 percent, not met) |
| 16/13.2 | measurement | 1220.4 | 0.1346 | 1.99 |
| | particle simulation, product's case | 2739 (+124 percent, not met) | 0.0769 (-42.8 percent, not met) | 1.03 (-48.4 percent, not met) |
| | second case (calibration) | 1125 (-7.8 percent, met, not resolved) | 0.0890 (-33.8 percent, not met) | 1.45 (-26.9 percent, not met; not held out) |
| | third case (calibration) | 1221.2 (imposed: fed at 1220.4) | 0.0188 (-86.0 percent, not met) | 1.02 (-48.7 percent, not met) |
| | population balance | 876.7 (-28.2 percent, not met) | no result | 1.64 (-17.6 percent, not met) |

- The three runs of the product's case complete in 57, 58 and 48 strokes, and no stroke of a steady window is above the
  reference overlap of 0.3 (0 of 23, 25 and 23 window strokes; largest overlaps 0.240, 0.223 and 0.203 of the smaller radius).
  The level held the feed back at 32292, 34112 and 27501 services. The two rules of the replacement: replacements that kept load
  were 269, 238 and 75 (46.3, 26.3 and 4.2 J), spheres broken at the failure overlap 2, 0 and 0.
- The feed by level removes the stall and changes nothing the comparison judges. Against the same case fed at once (`crushdem`
  0.7.0), the throughput moves from 2620, 2523 and 2828 kg/h to 2649, 2482 and 2739 kg/h, by less than the spread of 117 kg/h
  over the five coarse seeds fed by level in the package's study (2587 to 2703 kg/h), and the net power at the middle feed stays
  inside its band (0.183 kW fed at once, 0.152 kW by level). The package's study states this as a prediction written before its
  runs and confirms it.
- The throughput of the product's case hardly depends on the feed: it is 3.32, 2.65 and 2.24 times the measured one, where the
  measured one rises from 799 to 1220 kg/h, a chamber that is choked whatever the feed, so the discharge per stroke is set by the
  open side. The one met net power, at the middle feed, is a compensation: the mass rate is 2.65 times too high and the energy
  per kilogram 0.35 of the measured one (221 against 636 J/kg); at the coarse and the fine feed it is 0.18 and 0.25 of it (277
  against 1533 J/kg, 101 against 397 J/kg). The product is coarser than the measured one at every feed (P80 13.00, 13.64 and
  15.15 mm against 7.12, 7.62 and 7.83 mm), so the reduction ratio is about half the measured one; at the fine feed the spheres
  (13.2 to 16 mm) are smaller than the open side of 17.5 mm and can leave whole.
- The second case, a calibration of the open side: the discharge per stroke falls with the open side (0.067, 0.067 and 0.050 kg
  a stroke against 0.106, 0.103 and 0.125 in the product's case; 0.64 on the middle feed against a ratio of the throws of 0.57),
  and its coarse run completes in 90 strokes. At the fine feed, where no sphere of the feed passes the open side whole, its
  throughput is within its band (1125 kg/h, -7.8 percent, not resolved), its net power is not (0.0890 kW, -33.8 percent) and the
  energy per kilogram is 0.72 of the measured one (285 against 397 J/kg). At the middle feed the throughput is still 64 percent
  above the measurement. Its product is finer than the product's case and coarser than the measured one (P80 10.4 to 10.9 mm
  against 7.1 to 7.8 mm).
- The third case, a calibration of the feed: released at the measured throughput, the chamber keeps up at the three feeds: the
  hold-up stays bounded (at most 0.49, 0.28 and 0.51 kg against 2.34, 2.18 and 2.21 kg in the product's case) and every run ends
  with nothing pending. The window throughput is 819.5 kg/h against 798.7 set at the coarse feed, 1221.2 against 1220.4 at the
  fine one and 5.3 percent below its rate at the middle feed (887.2 against 937.2 kg/h), inside one standard error of the window
  mean, in the run with the smallest hold-up; the level held the feed back at 11878, 17067 and 92961 services. At the measured throughput the model's jaw does a small part
  of the measured work: 0.0438, 0.0494 and 0.0188 kW against 0.340, 0.166 and 0.135 kW, an energy per kilogram of 192, 200 and 55
  J/kg against 1533, 636 and 397 J/kg, lower than the product's case at every feed. The shortfall of energy per kilogram is
  therefore not something a slower feed corrects: fed at the measured rate, the energy per kilogram falls further. Runs fed at a
  rate set their own throughput, so they cannot say what sets the excess of throughput.
- The population balance is below the measured throughput at the three points, because the capacity model does not read the
  ore; its reduction ratio is outside the band at the three points. It states no power because no work index, A, b or fracture
  energy of the ore is published. Its energy per breakage event is the engine's own rule, 0.033 times the throw (mm) times the
  speed (rpm) over 350, in kWh/t (0.339 kWh/t here), written for the plant machines and applied unchanged.
- The result is about the particle simulation as `crushdem` implements it, not a refutation of the published study: the
  paper reports very good agreement of its own simulation with its measurements (for the 63/52 mm feed 0.32 kW simulated against
  0.34 kW measured, page 10, which is 5.9 percent low; its simulated throughput curve of Fig. 14a reads about 890 kg/h there
  against 799 measured, about 11 percent high by a by-eye reading). That simulation breaks a particle at a threshold force and
  replaces it with a fixed progeny set that the paper fitted to the product of its own jaw tests (page 7), whereas `crushdem`
  uses the energy-based model of Tavares with an ore derived from the paper's single-particle tests. The document lists what the
  comparison cannot settle, each with its place in the paper: how the batch was fed is not stated, the plates are toothed and are
  modelled flat, where the throw is measured is not stated, the nip angle is not printed and is assumed, and the particles are
  spheres. Which of them accounts for the departure is not isolated by this document.
- **The simulated chamber is not the one the paper draws.** The paper prints no angle, plate height or pivot, but its section of the
  machine (Fig. 3, page 4) and its view of the simulated swing plate (Fig. 8b) can be scaled by the printed openings. They show
  plates about 32 degrees apart with the jaw open and 35 with it closed, 220 mm high, both grooved, with the lower part of the
  swing plate curved away from the fixed one and the pivot behind the plate. The smallest distance between the plates goes from
  about 4.0 mm to 13.6 mm, where the simulated chamber opens to 17.5 mm; all the measured product passes 13.2 mm. The three cases
  here have two flat plates at the assumed 20 degrees. A pixel of the drawing is 0.9 mm.

Reproduce: `python data-pipeline/run.py dem --runs <folder> --jobs 3` in `.venv-pipeline` (guide
[01](../../guides/01_precompute-pipeline.md), which gives the wall times of the nine runs at each release: they are hours).

## Where it stops being valid

- One machine, one ore (derived, with assumed parameters), one seed and one realisation of each run in the document. The
  package's study repeated the coarse feed of the product's case with five seeds: window throughput 2587 to 2703 kg/h (a spread
  of 117 kg/h, 4.4 percent of the mean) and net power 0.190 to 0.211 kW (about 10 percent); all five complete. The distance to
  the measurement (a factor of 3.3 in throughput) is far outside that spread.
- Spheres, not angular fragments; whole spheres pass the gap by diameter.
- The Tavares model was proposed for impact loading; in a confined bed the event energy is the compressive work of the
  contacts, a first-order rule that overstates the energy by about 5 percent at the default time step.
- The model's feed hopper is an assumption of the package (the paper gives the feed opening of 140 by 90 mm and no hopper): a
  channel of the feed opening's section above a swing plate that turns about a pivot at the top of the chamber, where it hardly
  moves. Offered at once, the coarse batch can arch in that channel and at the throat, and no operator clears it: the package's
  study of `crushdem` 0.7.0 measured 18 spheres held in its three stalled runs (14 in the hopper, 4 at the throat, none inside
  the crushing chamber), and its study of 0.8.0 repeated it in two of five coarse seeds fed at once. Fed by level, the column
  that arches never stands, and every run of the document completes; of the 25 runs fed by level in the package's study, one
  did not complete, a nip angle of 25 degrees, which ended with a single piece of 22.2 mm in the chamber, touching no wall and
  still moving. Nothing was tuned to that end: the level is the one the study's rule chose before its runs.
- The rolling resistance of `crushdem` 0.11.0 is a torque of constant size against the spin. On a small loaded sphere one time step of it changes
  the spin by more than the spin itself, so it turns the spin round at every step: the sphere loses its rolling resistance and a part of the grip
  of the plates, by an amount that depends on the step ([card 21](../21_history-matching/history-matching.md)). These runs were made with it, at one step.
  How much they change with the spring that replaces it in 0.12.0 is not known until they are made again.
- Two readings of the paper are ours: the throw is the horizontal opening of the swing plate's bottom edge (open side 17.5 mm),
  and the net power is the motor power less the no-load power; the DEM power is the work the swing plate delivers to the bed. The
  second case reads the open side from the measured product, a third reading, named as a calibration.

## What it is not

- Not bonded particles, not polyhedra, not wear, not an industrial cone or gyratory: the HP500 calibration and CrusherCal
  ([card 08](../08_calibration_validation/calibration-validation.md)) are untouched, and the HP500 geometry is not public.
- Not a calibration, with two exceptions named as such: no parameter of the ore, the preset or the settings of the product's case
  was adjusted to the jaw's throughput, power or product; the second case reads one observation of the jaw (the open side) and
  the third case another (the throughput, as the rate of its feed), and the decisions of each are counted apart.
- Not in the live lane: the 3D chamber of the workbench (`frontend/src/engine/chamber.ts`) is a kinematic view, not a particle
  simulation, and the browser reads the committed document and its replay files only.
- Not a claim of lower error than the paper or than any DEM study.

## Tests

`tests/test_dem_stage.py` (the stage takes the simulation from the package, the points read no measurement, a short run is
reproduced bit for bit, a run that does not complete is recorded as such), `tests/contracts/test_dem_run.py` (the schema, the
verdicts follow the bands, the population-balance block is the engine at the point), `frontend/src/content/methodology/demdata.test.ts`
(the topic's statements held to the document).

## References

- Barrios et al. 2020, [doi:10.3390/min10080717](https://doi.org/10.3390/min10080717)
- Tavares 2022, [doi:10.14356/kona.2022012](https://doi.org/10.14356/kona.2022012)
- Cleary and Sinnott 2015, [doi:10.1016/j.mineng.2014.10.021](https://doi.org/10.1016/j.mineng.2014.10.021) (particle replacement in compression crushers)
- Delaney et al. 2015, [doi:10.1016/j.mineng.2015.01.013](https://doi.org/10.1016/j.mineng.2015.01.013) (non-spherical particles, t10 progeny)
- Quist and Evertsson 2016, [doi:10.1016/j.mineng.2015.11.004](https://doi.org/10.1016/j.mineng.2015.11.004) (bonded particles, a cone)
- Johansson et al. 2017, [doi:10.1016/j.mineng.2016.09.015](https://doi.org/10.1016/j.mineng.2016.09.015) (DEM against laboratory experiments)
- Tsuji et al. 1992, Mindlin 1949, Cundall and Strack 1979 (above)
- `crushdem` 0.13.0, [pypi.org/project/crushdem/0.13.0](https://pypi.org/project/crushdem/0.13.0/), the engine of this release; `crushdem` 0.8.0, [pypi.org/project/crushdem/0.8.0](https://pypi.org/project/crushdem/0.8.0/), the release of its study of the feed; `crushdem` 0.7.0, [pypi.org/project/crushdem/0.7.0](https://pypi.org/project/crushdem/0.7.0/), the release of its earlier study of the laboratory jaw case; the STUDY document in the `docs` folder of [its development repository](https://github.com/fsantibanezleal/CAOS_CrushDEM), which is not public at this release (copies of the study's record and of the package's earlier validation record are in `manuscripts/comminution-studio/data/`)
