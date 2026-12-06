# Method, the discrete element method with particle replacement on a laboratory jaw (the package crushdem)

## What it is

The discrete element method (DEM) resolves a crusher chamber as flowing, colliding spheres under contact laws. Breakage is by
particle replacement: a sphere that meets its breakage criterion is removed and replaced by smaller spheres. ChancaDEM runs
it, offline, through the published package `crushdem` 0.8.0
([PyPI](https://pypi.org/project/crushdem/0.8.0/), a separate repository; the product declares no package of its own), on one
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

The product's case (the package's settings `single_particle`) has the contact of the single-particle curve, the two rules of the
replacement, a throw of 10 mm (an open side of 17.5 mm) and a nip angle of 20 degrees, and reads no result of the jaw. The second
case (`open_side_from_product`) changes the open side alone: it is read from the top size of the measured product (nothing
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
is the level of the case. The third case (`fed_at_measured_rate`) is the product's case with the batch released at the
measured throughput of its feed class, one sphere entering once half its mass has been credited. It reads the measured
throughput, so it is a calibration: its throughput is imposed by its feed and carries the decision `imposed`; its net power,
energy per kilogram and product are compared, and its decisions are counted apart from the other two cases'.

## The result, read from the document

State `partial`: five of the six runs complete. The second case's 63/52 mm run stalls after 114 strokes with three spheres held
(0.775946 kg of the 5.95787 kg fed; 5.18192 kg passed), and it has no decision. The product's case and the population balance
carry 27 decisions (three pairs of sides, three quantities, three points): 1 is met (the net power of the particle simulation at
the middle feed), 20 are not met and 6 are not compared (the population balance states no net power). In 0.15.000 the same 27
had 3 met. The second case is counted apart (9): 3 met (the net power at the middle feed, the throughput and the net power at the
fine feed), 3 not met (the throughput at the middle feed, the reduction ratio at the middle and the fine feed, not held out) and
3 not compared (the coarse run did not complete).

| Feed (mm) | Side | Throughput, kg/h | Net power, kW | Reduction ratio |
|---|---|---|---|---|
| 63/52 | measurement | 798.7 | 0.340 | 8.60 |
| | particle simulation, product's case | 2620 (+228 percent, not met) | 0.204 (-39.9 percent, not met) | 4.61 (-46.4 percent, not met) |
| | second case (calibration) | not compared (the run stalled) | not compared | not compared (5.82 of the mass passed) |
| | population balance | 547.0 (-31.5 percent, not met) | no result | 10.56 (+22.7 percent, not met) |
| 31.5/26.5 | measurement | 937.2 | 0.1656 | 4.02 |
| | particle simulation, product's case | 2523 (+169 percent, not met) | 0.183 (+10.3 percent, met, resolved) | 2.32 (-42.3 percent, not met) |
| | second case (calibration) | 1543 (+64.7 percent, not met) | 0.122 (-26.0 percent, met, not resolved) | 2.86 (-28.9 percent, not met; not held out) |
| | population balance | 826.2 (-11.8 percent, not met) | no result | 5.28 (+31.3 percent, not met) |
| 16/13.2 | measurement | 1220.4 | 0.1346 | 1.99 |
| | particle simulation, product's case | 2828 (+132 percent, not met) | 0.0890 (-33.9 percent, not met, not resolved) | 1.02 (-48.5 percent, not met) |
| | second case (calibration) | 1144 (-6.3 percent, met, resolved) | 0.104 (-22.7 percent, met, resolved) | 1.48 (-25.7 percent, not met; not held out) |
| | population balance | 876.7 (-28.2 percent, not met) | no result | 1.64 (-17.6 percent, not met) |

- The three runs of the product's case complete at the one overlap limit of 0.3, in 55, 57 and 49 strokes, and no stroke of a
  steady window is above the reference overlap of 0.3 (0 of 23, 25 and 22 window strokes). In 0.15.000 the 63/52 and the
  16/13.2 mm runs completed only at the relaxed limit of 0.5, with 18 of 29 and 17 of 25 window strokes above 0.3, and the
  31.5/26.5 mm run stopped with the package's overlap error at both limits. With the contact of the single-particle curve alone
  (the package's study, the replacement as released), the coarse and the middle feed already complete under the limit of 0.3
  (largest overlaps 0.292 and 0.235) and held spheres are still refused their replacement (3725 and 3604 deferred placements): the
  contact is what removes the overlap failure on those two feeds. The two rules of the replacement do what they state and move
  the outcome little: replacements that kept load were 245, 276 and 94 in the three runs (34.3, 28.7 and 4.5 J), spheres broken at
  the failure overlap 2, 0 and 0, and the throughput of the study's runs with them is 6 to 7 percent lower on those two feeds
  (the package's study).
- The comparison with the measurement did not improve against 0.15.000. The throughput is higher at the two feeds that had a
  result (2167 and 2464 kg/h before) and the net power left its band at both (0.301 and 0.111 kW before, both met). What changed
  for the better is that the three runs of the product's document complete at the one limit with every window stroke inside the
  contact law, and that the middle feed has a result (in the package's study the coarse run of the same case stalls with its
  second seed, for the bridged feed described below).
- The throughput of the product's case hardly depends on the feed (2620, 2523 and 2828 kg/h, where the measured one rises from
  799 to 1220 kg/h): it is 3.28, 2.69 and 2.32 times the measured one, a chamber that is choked whatever the feed, so the
  discharge per stroke is set by the open side. The one met net power, at the middle feed, is a compensation: the mass rate is
  2.7 times too high and the energy per kilogram 0.41 of the measured one (260 against 636 J/kg); at the coarse and the fine
  feed it is 0.18 and 0.29 of the measured one (281 against 1533 J/kg, 113 against 397 J/kg). The product is coarser than the
  measured one at every feed (P80 13.28, 13.21 and 15.20 mm against 7.12, 7.62 and 7.83 mm), so the reduction ratio is about
  half the measured one; at the fine feed the spheres (13.2 to 16 mm) are smaller than the open side of 17.5 mm and part of them
  leave whole.
- The second case, a calibration of the open side: the discharge per stroke falls with the open side (0.066 against 0.109 kg a
  stroke on the middle feed, 0.60 against a ratio of the throws of 0.57). At the fine feed, where no sphere of the feed passes
  the open side whole, its throughput and its net power are within their bands and the energy per kilogram is 0.82 of the
  measured one (328 against 397 J/kg): the one point at which the simulated jaw does about what the machine did. At the middle
  feed the throughput is still 65 percent above the measurement. Its product is finer than the product's case and coarser than
  the measured one (P80 10.5 to 10.7 mm against 7.1 to 7.8 mm).
- The population balance is below the measured throughput at the three points, unchanged from 0.15.000 because the capacity model
  does not read the ore; its reduction ratio is outside the band at the three points (10.41, 4.39 and 1.50 in 0.15.000, the
  middle one met), now evaluated on the ore of this version. It states no power because no work index, A, b or fracture energy
  of the ore is published. Its energy per breakage event is the engine's own rule, 0.033 times the throw (mm) times the speed
  (rpm) over 350, in kWh/t (0.339 kWh/t here), written for the plant machines and applied unchanged.
- The result is about the particle simulation as `crushdem` 0.7.0 implements it, not a refutation of the published study: the
  paper reports very good agreement of its own simulation with its measurements (for the 63/52 mm feed 0.32 kW simulated against
  0.34 kW measured, page 10, which is 5.9 percent low; its simulated throughput curve of Fig. 14a reads about 890 kg/h there
  against 799 measured, about 11 percent high by a by-eye reading). That simulation breaks a particle at a threshold force and
  replaces it with a fixed progeny set that the paper fitted to the product of its own jaw tests (page 7), whereas `crushdem`
  uses the energy-based model of Tavares with an ore derived from the paper's single-particle tests. The document lists what the
  comparison cannot settle, each with its place in the paper: how the batch was fed is not stated, the plates are toothed and are
  modelled flat, where the throw is measured is not stated, the nip angle is not given, and the particles are spheres. Which of
  them accounts for the departure is not isolated by this document.

Reproduce: `python data-pipeline/run.py dem --runs <folder> --jobs 3` in `.venv-pipeline` (guide
[01](../../guides/01_precompute-pipeline.md)); the six runs took, single-threaded each, 4095, 2507 and 6217 s of wall time for the
product's case at the three feeds and 6754, 4329 and 14424 s for the second case, on the bake's machine.

## Where it stops being valid

- One machine, one ore (derived, with assumed parameters), one seed and one realisation of each run in the document. The
  package's study repeated the coarse feed of the product's case with three seeds: window throughput 2620, 2707 and 2642 kg/h (a
  spread under 2 percent) and net power 0.204, 0.234 and 0.214 kW (about 7 percent); seeds 1 and 3 complete and seed 2 stalls after
  its window. The distance to the measurement (a factor of 3.3 in throughput) is far outside that spread.
- Spheres, not angular fragments; whole spheres pass the gap by diameter.
- The Tavares model was proposed for impact loading; in a confined bed the event energy is the compressive work of the
  contacts, a first-order rule that overstates the energy by about 5 percent at the default time step.
- A run can still end stalled: the model's feed hopper is an assumption of the package (the paper gives the feed opening of 140 by
  90 mm and no hopper), a channel of the feed opening's section, and the swing plate turns about a pivot at the top of the
  chamber, where it hardly moves; the last feed-size spheres can bridge in the hopper and at that throat, and no operator
  clears them. The package's study measured it in its three stalled runs (18 spheres: 14 in the hopper, 4 at the throat, none
  inside the crushing chamber). The second case's 63/52 mm run ends so, its three spheres level with the pivot, and has no
  decision; nothing was tuned to avoid it.
- Two readings of the paper are ours: the throw is the horizontal opening of the swing plate's bottom edge (open side 17.5 mm),
  and the net power is the motor power less the no-load power; the DEM power is the work the swing plate delivers to the bed. The
  second case reads the open side from the measured product, a third reading, named as a calibration.

## What it is not

- Not bonded particles, not polyhedra, not wear, not an industrial cone or gyratory: the HP500 calibration and CrusherCal
  ([card 08](../08_calibration_validation/calibration-validation.md)) are untouched, and the HP500 geometry is not public.
- Not a calibration, with one exception named as such: no parameter of the ore, the preset or the settings of the product's case was
  adjusted to the jaw's throughput, power or product; the second case reads one observation of the jaw (the open side), and its
  decisions are counted apart.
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
- `crushdem` 0.7.0, [pypi.org/project/crushdem/0.7.0](https://pypi.org/project/crushdem/0.7.0/); its study of the laboratory jaw case, the STUDY document in the `docs` folder of [its development repository](https://github.com/fsantibanezleal/CAOS_CrushDEM), which is not public at this release (copies of the study's record and of the package's earlier validation record are in `manuscripts/comminution-studio/data/`)
