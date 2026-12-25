# Attribution, models & methods

## Physics models (DOI-verified, see `frontend/src/content/citations/core.ts`)

| Model | Reference |
|---|---|
| Crusher population balance | Whiten (1972), *The simulation of crushing plants with models developed using multiple spline regression* |
| Breakage / appearance (t10 to progeny) | JKMRC drop-weight t10; Austin appearance function |
| Cone-crusher capacity | Evertsson (2000), *Cone Crusher Performance* (Chalmers) |
| Comminution power | Bond's third theory of comminution |
| **Absolute-number anchor** | The calibrated HP500 lane: **Rocha, Campos, Silva and Tavares 2024**, Minerals 14(9):919, DOI 10.3390/min14090919 (CC BY 4.0) |
| Industrial cone fit, cited, not an anchor | **Duarte, Yamashita, da Silva, Cota and Euzebio 2021**, Minerals 11(11):1256, DOI 10.3390/min11111256 (CC BY 4.0): it gives no throw, speed, ore properties or power, so it cannot anchor the engine's absolute numbers |
| Setting and reduction-ratio warnings | Metso, *Nordberg HP Series cone crushers, Wear parts application guide* (2602); Metso, *Nordberg C Series jaw crushers* brochure 4226-04-24 (2024); Metso, *Basics in Minerals Processing* (8th ed., 2011) |

## Data / honesty

### Real data: the HP500 surveys (CC BY 4.0)

The real lane of ChancaDEM uses the ten industrial surveys of a Metso HP500 secondary cone crusher at the Minas Rio
operation (itabirite iron ore), published as Table A1 of:

> Rocha, B.K.N.d.; Campos, T.M.; Silva, J.; Tavares, L.M. Fit-for-Purpose Model of HP500 Cone Crusher in Size
> Reduction of Itabirite Iron Ore. *Minerals* 2024, 14(9), 919. https://doi.org/10.3390/min14090919

The paper is open access under the Creative Commons Attribution 4.0 International licence (CC BY 4.0,
https://creativecommons.org/licenses/by/4.0/). The calibration constants (Table 5), the ore drop-weight and Bond work
index values (Table 1) and the capacity base (Table 4) come from the same paper.

Files that carry the data or derive from it, each under CC BY 4.0 with this attribution:

- `data/examples/hp500-surveys.csv`: the ten survey rows (f80, closed-side setting, feed rate, power).
- `data/derived/hp500/backbone.json` and `data/derived/hp500/loo.json`: the calibrated backbone at each survey and the
  CrusherCal leave-one-survey-out validation.
- `data/derived/manifests/HP500-*.json` and `data/derived/HP500-*/trace.json`: the ten real case manifests and traces.

What was changed from the source: the survey values were transcribed verbatim from Table A1; the feed size
distribution was reconstructed from the measured f80 with a Rosin-Rammler band (m = 0.9), because the paper publishes
its curves as figures only; the power is the paper's estimate from the measured current; the backbone is the product's
engine with the paper's Table 5 calibration run at each survey; the validation models are fitted by the product.
No endorsement by the authors, the operation or the publisher is implied.

### Real data: the jaw tests with a varied feed (CC BY 4.0)

The study of breakage that depends on the feed uses 23 laboratory tests of one granite in one jaw crusher at one setting,
in which the size distribution of the feed was varied. They were published, with their data, by:

> Bortnowski, P.; Ozdoba, M.; Krol, R. Model-Based Feed Size Distribution Optimization and Sensitivity Analysis for Granite
> Jaw Crushing. *Energies* 2026, 19(24), 6055. https://doi.org/10.3390/en19246055
>
> Bortnowski, P. Granite jaw crushing dataset: particle size distribution of feed and product. Zenodo, 2026.
> https://doi.org/10.5281/zenodo.21239431

Both are under the Creative Commons Attribution 4.0 International licence (CC BY 4.0,
https://creativecommons.org/licenses/by/4.0/). Files that carry the data or derive from it, each under CC BY 4.0 with this
attribution:

- `data/examples/jaw-tests.csv`: per test, the feed mass per class, the product mass per class and the specific energy.
- `data/examples/jaw-tests-tabpfn.json`: predictions of the pretrained model TabPFN v2 for those tests.
- `data/derived/jaw-tests/study.json`: the hold-out study of every method on those tests.
- `manuscripts/comminution-studio/data/jaw-tests-electrical.csv`: per test, the energy of each phase and of the logged total, from
  the electrical record: Bortnowski, P. Low-frequency electrical measurements from laboratory jaw crushing tests of granite. Zenodo, 2026. https://doi.org/10.5281/zenodo.21241160 (CC BY 4.0). The readings,
  one a second, were summed over the seconds in which phase B draws more than 15 W.

What was changed from the source: the masses of the data set and the specific energies of the paper were brought into one table; the shares and
the cumulative passing are computed from them by the product. The test the authors measured and left out of their fits is kept, marked, and
enters no fold. No endorsement by the authors or the publisher is implied.

The predictions of TabPFN v2 (Hollmann et al. 2025, https://doi.org/10.1038/s41586-024-08328-6) were made with the regressor
weights of Prior Labs, under the Prior Labs License 1.1 (http://priorlabs.ai/tabpfn-license). Neither the weights nor the
source of that model are in this repository or in the app; the predictions are a stored input, and no model of the product
is trained on them.

### Real data: ten repeats of one feed in another laboratory jaw (CC BY 4.0)

The technical report and the lesson on the feed-dependent operator use ten sieve analyses of one dolomite, crushed in portions
of about 2 kg at one outlet, as a scale for the scatter between repeats. They are Table 2 (p. 11) of:

> Ciężkowski, P.; Stankiewicz, J.; Bąk, S.; Chiliński, B.; Caban, J. Analysis of the Influence of the Outlet Slot on the
> Distribution of the Product as a Method of Assessing the Quality of Jaw Crusher Operation. *Materials* 2026, 19(11), 2366.
> https://doi.org/10.3390/ma19112366

The article is under CC BY 4.0. The ten columns of the table were transposed into rows, in
`manuscripts/comminution-studio/data/jaw-repeats-dolomite.csv` and in one cell of the lesson; no value was changed. The mean and
deviation columns of the table were left out, because they do not follow from its ten columns. No
endorsement by the authors or the publisher is implied.

### Own work (MIT)

The synthetic cases, the Latin-hypercube sweeps of the engine and the learned models trained on the engine (a
surrogate MLP and a denoising autoencoder) are the product's own work under the MIT licence of this repository. The
learned tier emulates the physics engine, NOT a plant; the held-out surrogate metrics are against an independent second
draw of the engine. The physics engine (Whiten/Evertsson/Bond) is the source of truth and its non-calibrated constants
are illustrative. The 3D chamber is a kinematic animation (honestly labelled). No fabricated benchmark numbers.
