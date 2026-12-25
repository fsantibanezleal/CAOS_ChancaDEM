# Method, a breakage operator that depends on the feed (a study with a negative result)

## Hypothesis

A population balance assumes superposition: the product of a mixed feed is the mass-weighted sum of the products of its
classes (Broadbent and Callcott 1956, [doi:10.1098/rsta.1956.0016](https://doi.org/10.1098/rsta.1956.0016)). In a crushing
chamber the particles load one another, so a class may break in another way when other classes are beside it. The
hypothesis: an operator learned from tests whose feed varies, which holds superposition and a second-order term, predicts
the product of a feed it has not seen better than regressions on the feed. The rule that would drop it was written before
any fit and is applied by code (`reading` in `data-pipeline/pipeline/jawtests/study.py`).

That a breakage matrix may depend on the feed is not new: Baxter, Abu-Nahar and Tuzun 2004
([doi:10.1016/j.powtec.2004.04.011](https://doi.org/10.1016/j.powtec.2004.04.011)) and Bilgili and Capece 2012
([doi:10.1016/j.cherd.2012.01.005](https://doi.org/10.1016/j.cherd.2012.01.005)) treated it. No novelty is claimed for the idea.

## Data

23 open laboratory tests of one granite in one jaw crusher at one setting, with the size distribution of the feed varied in
six mixtures (Bortnowski, Ozdoba and Krol 2026, [doi:10.3390/en19246055](https://doi.org/10.3390/en19246055), data set
[doi:10.5281/zenodo.21239431](https://doi.org/10.5281/zenodo.21239431), CC BY 4.0). One test, `p2_4`, was measured and left
out of their fits by the authors; it enters no fold here and is predicted apart. Contract `jaw-test`.

The specific energies are those the paper prints, and their level is not confirmed. The electrical record of the same tests
([doi:10.5281/zenodo.21241160](https://doi.org/10.5281/zenodo.21241160)) has one phase with the signs of both its powers, active and
reactive, opposite to those of the other two in every running second, so its total is about one phase of three. The printed energies are 3.97 times that total (coefficient of variation
1.3 percent) and 1.17 to 1.27 times what the three phases hold over the whole run, and the paper names no factor. The methods
are compared on the printed values. The factor is nearly constant, so it can only exchange methods that lie close together: with the energies
read from the logged total or from the three phases, the line on the feed D80 still has the lowest error of the methods run, its interval
against the training mean still contains zero, and the operator stays behind both, while the regression on the fines and coarse of the feed
passes the mean on the three phases. The joules per kilogram should not be set beside another jaw's.

## Method

With $`w_{ij}`$ the mass fraction of feed class $`j`$ in test $`i`$, $`a_{ij} = w_{ij} - \bar w_j`$ and $`y`$ a sieve, the
cumulative passing is

```math
P_i(y) = B_0(y) + \sum_j a_{ij}\,g_1(y, x_j) + \sum_{j,k} a_{ij}\,a_{ik}\,g_2(y, x_j, x_k) + \varepsilon_i(y)
```

The first sum is superposition, the second the effect of the classes on each other. With Gaussian process priors on $`g_1`$
and $`g_2`$ the sums have the covariance

```math
\mathrm{cov}\big[f(\mathbf a, y), f(\mathbf a', y')\big] = K_y(y, y')\left(s_1^2\,\frac{S}{\langle S\rangle} + s_2^2\,\frac{S^2}{\langle S^2\rangle}\right), \qquad S = \mathbf a^\top K_x\,\mathbf a'
```

so the second-order term is the square of the superposition kernel. $`K_x`$ (over the feed classes) and $`K_y`$ (over the
sieves) are squared exponentials in the logarithm of size. The noise of a test has a part its sieves share and a part of each
sieve. With $`s_2 = 0`$ the prediction is affine in the feed, which is superposition
(`test_the_operator_without_the_square_is_linear_in_the_feed`).

The seven hyperparameters are chosen in each fold by the restricted likelihood times weak log-normal priors, searched with
the simplex method from six starts. Every prediction of every method is then clipped to 0 to 100 and replaced by the closest
rising sequence with the sieve.

## Constants as the code has them (`PRIOR` in `methods.py`)

| Hyperparameter | Prior median | sd of its logarithm |
|---|---|---|
| `s1`, `s2`, `st` (superposition, its square, noise shared by a test's sieves; shares of the spread between tests) | 0.5 | 1.0 |
| `se` (noise of one sieve) | 0.2 | 1.0 |
| `lx` (length over the feed classes, ln size) | 1.0 | 0.5 |
| `ly`, `ln` (lengths over the sieves, of the operator and of the shared noise) | 1.5 | 0.5 |

They were fixed before any run and nothing else is tuned. The alternatives are the mean, two regressions of the source paper,
ridge, partial least squares, a Gaussian process on the fractions, the product's population balance with five scalars fitted
([card 01](../01_whiten-engine/whiten.md)) and stored predictions of the pretrained model TabPFN v2.

## Evaluation

Two protocols: one test out, and one mixture out. Mean absolute error of the product curve over ten sieves, in points of
passing, on the 22 folded tests (`data/derived/jaw-tests/study.json`):

| Method | One test out | One mixture out | The left-out test |
|---|---|---|---|
| feed-dependent operator | 2.284 | 2.424 | 6.76 |
| ridge on the eight fractions | 2.284 | 2.665 | 6.14 |
| regression on the fines and coarse of the feed | 2.288 | 2.284 | 8.31 |
| Gaussian process on the fractions | 2.385 | 2.697 | 6.02 |
| partial least squares | 2.421 | 2.947 | 6.95 |
| TabPFN v2 (stored) | 2.501 | 2.895 | 5.44 |
| mean of the training tests | 2.702 | 2.848 | 4.29 |
| regression on the feed D80 | 2.721 | 2.775 | 4.65 |
| population balance, five scalars fitted | 2.867 | 3.000 | 6.47 |
| ablation: superposition alone | 2.264 | 2.461 | 5.83 |
| ablation: not smooth over the feed classes | 2.300 | 2.986 | 6.15 |
| ablation: not smooth over the sieves | 2.286 | 2.532 | 6.56 |

## The rule, as written and as evaluated

Accepted only if (a) with one test out the mean error is at least 10 percent below that of the best alternative, (b) the upper
end of the 95 percent bootstrap interval of the paired difference is below 0, and (c) with a mixture out the mean paired
difference to the best alternative there is below 0. Against ridge with one test out the difference is 0.000 points, interval
-0.44 to 0.37; against the regression on the fines and coarse with a mixture out it is +0.14. None of the three holds: **not
accepted**. The specific energy, read apart by the same rule, is not accepted either (155.9 J/kg against 122.6 for the line on
the feed D80, one test out).

What it does not say: that breakage ignores the feed. On products made from a known operator for the same feeds
(`manuscripts/comminution-studio/figures/make_jaw_made_products.py`) the operator is the closest to the truth in the four sets
that obey superposition and in two of four with an interaction, yet against the noisy product it is the closest in one of four
of each. By the rule, none of the eight sets would have been accepted, and neither would the known product itself, a model without
error: its gain reaches 10 percent in four sets and its interval contains zero in all eight. The real tests scatter more than the
made ones. With their paired differences, a gain of about 0.41 points (18 percent) is the least whose interval clears zero. With
about 150 tests the interval would clear zero four times in five for a true gain of 10 percent, but clause (a) asks that the
observed gain reach 10 percent and would still fail half of the time; both would hold four times in five for a true gain of about
13 percent. So *not accepted* says that these tests do not show a gain, not that there is none.

What it does say about the feed: against the mean of the training tests, a pair the rule does not read, the operator is lower by
0.42 points in both protocols and both intervals exclude zero (-0.80 to -0.03 and -0.78 to -0.06; with whole mixtures resampled
the second reaches +0.07). The feed informs the product. Superposition alone shows the same (-0.44, -0.74 to -0.13), so it is no
evidence of an interaction, and ridge and the two-term regression reach the same mean error with one test out, though their own
intervals against that mean contain zero. The population balance is not shown to differ from that mean (+0.16, -0.13 to 0.44):
with one setting for every feed it gives the six classes above 16 mm the same product, because nearly every particle above that
size is broken again and breakage has the same shape at every size. K2 itself is weakly fixed, 9 to 70 mm over the folds.

## Where it runs

Offline, `data-pipeline/pipeline/jawtests/` (numpy only): `tests.py` (the table and its contract), `methods.py`, `study.py`
(protocols, comparison, rule, document), `check.py` (every number of the document follows from its predictions), `external.py`
(the stored predictions). `run.py jaw-tests` searches every fold and writes the study (two to four minutes); `run.py all` fits
with the stored choices, without a search, while the methods' code and the tests are the same. The Benchmark page shows it.

## Tests

`tests/test_jaw_tests.py` (no method reads the product it predicts, superposition as a special case, the physical step, each
clause of the rule fails alone, the population balance is the engine) and `tests/contracts/test_jaw_contracts.py` (the three
contracts, the errors the authors print, the study rebuilt from its stored choices, thirteen planted inconsistencies).

## What it is not

It is not a method the workbench offers, nor an input of the engine: the product keeps the superposition of its population
balance. It is one rock, one machine and one setting. The data hold no repeat of a feed, so the part of the error that no model
of the feed could remove is not known. A scale for it comes from another laboratory: ten portions of one dolomite (about 2 kg each,
16 to 25 mm, outlet 8.5 mm) differ from the mean of the others by 1.01 points on average, against 2.70 for these tests and 2.28 for
the best methods. In the granite tests a few pieces above 63 mm carry 13 to 51 percent of the mass, and the sieved sample is 0.36 to 0.82 kg, so
their own repeats may differ more.

The errors of a test are linked. The five product classes under 1 mm miss together (mean correlation 0.71, against -0.14 to 0.08
for errors independent in each class), and the residual at 1 mm has a standard deviation of 4.3 points against 1.4 to 2.6. A whole
test comes out finer or coarser than predicted, and the data do not say why. The ten repeats move together in the same way (0.80
over their four finest classes), so the cause need not be in the feed. The share of one shift of the whole curve, 69 percent of
the operator's squared residual, shows none of this: independent errors give 43 to 72 percent, because a cumulative curve carries
the error of a class to every coarser sieve.

## References

The papers named above, and: Whiten 1972 for the population balance; Rasmussen and Williams 2006 for the Gaussian process;
Nelder and Mead 1965 ([doi:10.1093/comjnl/7.4.308](https://doi.org/10.1093/comjnl/7.4.308)); Hoerl and Kennard 1970
([doi:10.1080/00401706.1970.10488634](https://doi.org/10.1080/00401706.1970.10488634)); Wold, Sjostrom and Eriksson 2001
([doi:10.1016/S0169-7439(01)00155-1](https://doi.org/10.1016/S0169-7439%2801%2900155-1)); Hollmann et al. 2025
([doi:10.1038/s41586-024-08328-6](https://doi.org/10.1038/s41586-024-08328-6)); Ciężkowski, Stankiewicz, Bąk, Chiliński and
Caban 2026 for the ten repeats ([doi:10.3390/ma19112366](https://doi.org/10.3390/ma19112366), Table 2).
