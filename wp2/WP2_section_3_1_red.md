# 3.1 Red wine distributions and quality tiers

The primary analysis uses only the 1,359 red wines in the supplied cleaned file. The 3,961 white wines are a separate descriptive reference. Higher-quality red wines have higher alcohol and sulphates, and lower volatile acidity. These associations describe this sample and do not establish causation.

## 3.1.1 Sample and score distribution

The supplied CSV has 5,320 rows and 14 columns: wine type, 11 physicochemical measurements, quality, and outlier_count. The required analysis fields have no missing values or non-finite values, and no duplicated rows were found. The outlier_count field is cleaning metadata. All supplied red rows, including flagged rows, are retained. No new trimming, imputation or predictive model is used.

![Figure 1. Red wine score frequencies and the adopted tier grouping.](figures/fig1_red_scores_and_tiers.png)

Scores 5 and 6 account for 81.82% of red wines. Only 17 wines (1.25%) score 8. The score entropy H = -sum(p log2 p) is 1.740 bits; normalized by log2(6) for the six observed scores it is 0.673. Entropy measures concentration, not the optimal number of tiers.

We retain the predefined low (<=5), medium (6), and high (>=7) tiers with n=640, 535, and 184. Combining scores 7 and 8 increases the high-tier sample from 17 score-8 wines to 184 wines. This supports more stable descriptive comparisons, but discards within-tier score detail and does not remove sample imbalance.

## 3.1.2 Tier profiles and comparison methods

Profiles report means, sample SDs, medians and quartiles for all 11 features. For every feature, all three tier pairs are compared using two-sided Mann-Whitney U tests with tie and continuity corrections. Holm adjustment is applied once across all 33 red-wine tests. The rank test concerns distributional ordering, not solely a difference in medians.

Cohen's d = (mean A - mean B) / pooled sample SD. Cliff's delta = P(A > B) - P(A < B), with ties contributing zero. All effect signs follow the displayed A-minus-B direction. Both mean differences and Cohen's d have independent-within-tier, 10,000-resample 95% BCa bootstrap intervals using SciPy's multi-sample jackknife acceleration. Seeds are recorded per comparison. Intervals are pointwise, not Holm-adjusted simultaneous intervals. Cliff's delta is reported as a complementary point estimate.

| Red feature (unit) | Low median [Q1, Q3] | Medium median [Q1, Q3] | High median [Q1, Q3] |
| --- | --- | --- | --- |
| Fixed acidity (g/L) | 7.800 [7.100, 8.900] | 7.900 [7.000, 9.400] | 8.700 [7.400, 10.100] |
| Volatile acidity (g/L) | 0.590 [0.460, 0.685] | 0.490 [0.380, 0.600] | 0.370 [0.310, 0.482] |
| Citric acid (g/L) | 0.220 [0.080, 0.360] | 0.270 [0.100, 0.440] | 0.400 [0.300, 0.490] |
| Residual sugar (g/L) | 2.200 [1.900, 2.600] | 2.200 [1.900, 2.500] | 2.300 [1.900, 2.800] |
| Chlorides (g/L) | 0.082 [0.074, 0.094] | 0.078 [0.068, 0.088] | 0.071 [0.062, 0.085] |
| Free SO2 (mg/L) | 15.000 [8.000, 23.000] | 14.000 [8.000, 21.000] | 11.000 [6.000, 17.000] |
| Total SO2 (mg/L) | 47.000 [23.750, 79.250] | 35.000 [22.000, 53.000] | 26.500 [17.000, 42.250] |
| Density (g/cm3) | 0.997 [0.996, 0.998] | 0.997 [0.995, 0.998] | 0.996 [0.995, 0.997] |
| pH | 3.310 [3.200, 3.400] | 3.320 [3.215, 3.410] | 3.270 [3.200, 3.370] |
| Sulphates (g/L) | 0.580 [0.528, 0.650] | 0.640 [0.580, 0.750] | 0.740 [0.657, 0.820] |
| Alcohol (% vol) | 9.700 [9.400, 10.300] | 10.500 [9.800, 11.400] | 11.600 [10.800, 12.300] |

Unit conventions follow the UCI dataset: fixed acidity as tartaric acid, volatile acidity as acetic acid, chlorides as sodium chloride, and sulphates as potassium sulphate. The supplied file has no attached data dictionary; these source conventions are assumed to carry through cleaning.

## 3.1.3 Red wine profiles

![Figure 2. Each tier median is centered on the overall red median and divided by the overall red sample SD.](figures/fig2_red_profile.png)

The heatmap compares directions across variables in common SD units. It displays descriptive standardized medians, not regression coefficients or pairwise Cohen's d. Alcohol and sulphates rise across the three medians, while volatile acidity falls. Inferential results appear in Section 3.1.5 and the complete comparison tables.

## Distribution display choices

All 11 features have normalized histograms and Gaussian KDE curves (Scott bandwidth) based on every red observation. Residual sugar, chlorides, free SO2 and total SO2 use log10-spaced x-axes because they are positive and right-skewed. Both histogram and KDE are fitted in log10 coordinates; their y-axis is density per log10 unit, and ticks show original-unit values. All statistics and effects remain on the original measurement scale.

Other variables use linear axes, including citric acid, which contains zeros. No log pseudocount is introduced and no tail observations are removed. KDE is a smoothing aid rather than a fitted probability model; boundary bias and bandwidth choice can affect appearance. Raw skewness and display choices are recorded in distribution_scales.csv.

## 3.1.4 Univariate distributions

![Figure 3a. Red wine histograms and KDE: first six physicochemical measurements.](figures/fig3a_distributions.png)

## 3.1.4 Univariate distributions continued

![Figure 3b. Red wine histograms and KDE: remaining five measurements. All 11 charts are also supplied individually.](figures/fig3b_distributions.png)

## 3.1.5 Three principal findings

Higher-quality red wines have higher alcohol. Low and high medians are 9.700 and 11.600 % vol. Low-minus-high mean difference = -1.632 (95% BCa [-1.792, -1.476]); Cohen's d = -1.960 (95% BCa [-2.218, -1.694]); Cliff's delta = -0.803; Holm p = 1.03e-60.

Higher-quality red wines have lower volatile acidity. Low and high medians are 0.590 and 0.370 g/L. Low-minus-high mean difference = 0.187 (95% BCa [0.161, 0.211]); Cohen's d = 1.066 (95% BCa [0.906, 1.215]); Cliff's delta = 0.610; Holm p = 4.36e-35.

Higher-quality red wines have higher sulphates. Low and high medians are 0.580 and 0.740 g/L. Low-minus-high mean difference = -0.125 (95% BCa [-0.149, -0.102]); Cohen's d = -0.728 (95% BCa [-0.930, -0.529]); Cliff's delta = -0.594; Holm p = 2.59e-33.

Overall, 25 of 33 pairwise tests have Holm p < .05. Large sample sizes can detect small effects, so significance is interpreted together with magnitude, interval width and distribution shape. Neither a nonsignificant rank test nor an interval crossing zero proves equivalence.

![Figure 4. Cohen's d for low minus high red-wine tiers, with pointwise 95% BCa intervals.](figures/fig4_red_cohens_d_ci.png)

## Comparison table: Low (<=5) versus Medium (6)

Every row uses original-scale measurements. Difference, d and delta follow tier A minus tier B. Both intervals are 95% BCa with 10,000 resamples. Holm p values use the same 33-test family across all three tables.

| Feature | Mean difference [BCa CI] | Cohen's d [BCa CI] | Cliff delta | Holm p |
| --- | --- | --- | --- | --- |
| Fixed acidity | -0.196 [-0.390, -0.00343] | -0.116 [-0.231, -0.001] | -0.039 | 1.000 |
| Volatile acidity | 0.097 [0.077, 0.117] | 0.554 [0.439, 0.667] | 0.311 | 9.17e-19 |
| Citric acid | -0.042 [-0.063, -0.020] | -0.220 [-0.334, -0.105] | -0.124 | 0.003 |
| Residual sugar | 0.070 [-0.090, 0.219] | 0.052 [-0.068, 0.162] | 0.013 | 1.000 |
| Chlorides | 0.00907 [0.00365, 0.015] | 0.177 [0.067, 0.273] | 0.179 | 2.16e-06 |
| Free SO2 | 1.022 [-0.202, 2.175] | 0.098 [-0.020, 0.207] | 0.038 | 1.000 |
| Total SO2 | 14.329 [10.803, 17.897] | 0.446 [0.335, 0.555] | 0.196 | 1.27e-07 |
| Density | 0.00048 [0.00027, 0.00069] | 0.269 [0.153, 0.386] | 0.154 | 8.71e-05 |
| pH | -0.00898 [-0.027, 0.00831] | -0.058 [-0.172, 0.054] | -0.030 | 1.000 |
| Sulphates | -0.054 [-0.074, -0.035] | -0.318 [-0.448, -0.191] | -0.317 | 2.18e-19 |
| Alcohol | -0.738 [-0.847, -0.634] | -0.809 [-0.936, -0.683] | -0.438 | 6.01e-37 |

## Comparison table: Low (<=5) versus High (>=7)

Every row uses original-scale measurements. Difference, d and delta follow tier A minus tier B. Both intervals are 95% BCa with 10,000 resamples. Holm p values use the same 33-test family across all three tables.

| Feature | Mean difference [BCa CI] | Cohen's d [BCa CI] | Cliff delta | Holm p |
| --- | --- | --- | --- | --- |
| Fixed acidity | -0.678 [-0.992, -0.370] | -0.407 [-0.600, -0.215] | -0.239 | 1.25e-05 |
| Volatile acidity | 0.187 [0.161, 0.211] | 1.066 [0.906, 1.215] | 0.610 | 4.36e-35 |
| Citric acid | -0.135 [-0.167, -0.104] | -0.724 [-0.908, -0.543] | -0.401 | 2.82e-15 |
| Residual sugar | -0.177 [-0.408, 0.033] | -0.131 [-0.312, 0.028] | -0.081 | 0.476 |
| Chlorides | 0.018 [0.011, 0.024] | 0.340 [0.201, 0.420] | 0.347 | 1.59e-11 |
| Free SO2 | 2.687 [0.897, 4.307] | 0.250 [0.081, 0.400] | 0.163 | 0.007 |
| Total SO2 | 19.787 [12.788, 24.589] | 0.543 [0.312, 0.695] | 0.356 | 4.30e-12 |
| Density | 0.00108 [0.00074, 0.00141] | 0.621 [0.424, 0.817] | 0.334 | 1.01e-10 |
| pH | 0.020 [-0.00476, 0.046] | 0.132 [-0.031, 0.298] | 0.093 | 0.339 |
| Sulphates | -0.125 [-0.149, -0.102] | -0.728 [-0.930, -0.529] | -0.594 | 2.59e-33 |
| Alcohol | -1.632 [-1.792, -1.476] | -1.960 [-2.218, -1.694] | -0.803 | 1.03e-60 |

## Comparison table: Medium (6) versus High (>=7)

Every row uses original-scale measurements. Difference, d and delta follow tier A minus tier B. Both intervals are 95% BCa with 10,000 resamples. Holm p values use the same 33-test family across all three tables.

| Feature | Mean difference [BCa CI] | Cohen's d [BCa CI] | Cliff delta | Holm p |
| --- | --- | --- | --- | --- |
| Fixed acidity | -0.483 [-0.819, -0.163] | -0.260 [-0.445, -0.088] | -0.174 | 0.005 |
| Volatile acidity | 0.090 [0.065, 0.114] | 0.572 [0.406, 0.727] | 0.348 | 3.93e-11 |
| Citric acid | -0.094 [-0.127, -0.060] | -0.478 [-0.657, -0.303] | -0.268 | 1.13e-06 |
| Residual sugar | -0.247 [-0.486, -0.029] | -0.181 [-0.375, -0.011] | -0.097 | 0.339 |
| Chlorides | 0.00903 [0.00290, 0.014] | 0.231 [0.055, 0.338] | 0.189 | 0.002 |
| Free SO2 | 1.665 [-0.048, 3.328] | 0.167 [-0.007, 0.334] | 0.137 | 0.048 |
| Total SO2 | 5.458 [-1.108, 9.952] | 0.196 [-0.049, 0.385] | 0.212 | 2.53e-04 |
| Density | 0.00060 [0.00024, 0.00094] | 0.298 [0.114, 0.470] | 0.183 | 0.003 |
| pH | 0.029 [0.00373, 0.055] | 0.190 [0.022, 0.358] | 0.125 | 0.091 |
| Sulphates | -0.071 [-0.095, -0.049] | -0.474 [-0.656, -0.295] | -0.359 | 8.66e-12 |
| Alcohol | -0.894 [-1.064, -0.720] | -0.856 [-1.034, -0.681] | -0.464 | 1.52e-19 |

## 3.1.6 White wine reference and limitations

White wines are used only as a separate descriptive reference: low n=1,348, medium n=1,788, high n=825. They are excluded from all primary tests, bootstrap samples and red-wine figures. This is an observational reference, not an experimental control. White-tier profiles for every feature are supplied separately.

| Feature | Red low / high median | White low / high median |
| --- | --- | --- |
| Alcohol | 9.700 / 11.600 | 9.700 / 11.633 |
| Volatile acidity | 0.590 / 0.370 | 0.290 / 0.255 |
| Sulphates | 0.580 / 0.740 | 0.470 / 0.480 |

These comparisons cannot isolate causal effects or adjust for dependencies among chemical features. Quality is an ordinal sensory score, the high tier is relatively small, and sampling dependence or remaining duplicate-like records may invalidate an independent-record bootstrap assumption. The cleaned file and its outlier flags have no supplied cleaning log, so upstream removal decisions and selection bias cannot be audited here.

The tier boundaries were adopted for the WP2 analysis and were not optimized against these features. Entropy is descriptive and depends on the score support. The normalized entropy here uses six observed red-wine score values, not the theoretical 0-10 scale. CIs for mean differences and rank-test p values concern different estimands and need not agree.

## Sources and reproducibility

Source: Cortez, P. et al. (2009), Wine Quality, UCI Machine Learning Repository, https://archive.ics.uci.edu/dataset/186/wine+quality. Analyses use the user-supplied cleaned_wine.csv rather than a fresh download. Statistical implementation: scipy.stats.bootstrap (BCa), scipy.stats.mannwhitneyu and scipy.stats.gaussian_kde. Full dependency links and AI assistance disclosure appear in README.md.

Run python -m pip install -r requirements.txt, then python wp2_analysis.py. Paths are relative to the script. The course report template and team contribution percentages must be supplied by the team when integrating this WP2 section. This package does not claim to replace WP1 cleaning or the full group submission.
