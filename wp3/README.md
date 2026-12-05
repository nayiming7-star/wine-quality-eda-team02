# WP3 Wine Quality Reproducibility Package

This package supports Jingrui Luo's WP3 section on correlation and the fixed
11.5 %vol alcohol comparison. It contains the exact UCI red-wine data used in
the analysis, the complete Python workflow, every submitted result table and
figure, automated tests, an independent result verifier, and a manifest of
submitted outputs.

## Main results

- The source file contains 1,599 records. Removing 240 exact duplicate records
  leaves 1,359 unique records for the main analysis.
- A high score means a quality rating of 7 or above. There are 184 such wines,
  or 13.5% of the de-duplicated sample.
- Alcohol has the strongest positive association with quality:
  Pearson r = 0.480343 and Spearman rho = 0.487965.
- Volatile acidity has the strongest negative association:
  Pearson r = -0.395214 and Spearman rho = -0.387450.
- Sulphates have Pearson r = 0.248835 and Spearman rho = 0.380581. After
  controlling for alcohol rank, the partial Spearman correlation is 0.327066.
- At or below 11.5 %vol, 88 of 1,138 wines are high-score, or 7.7%. Above
  11.5 %vol, 96 of 221 are high-score, or 43.4%. The difference is
  35.706 percentage points, with a 95% bootstrap interval from 29.055 to
  42.454 percentage points.
- Eight of the eleven chemical measurements remain significant after Holm
  correction for both Pearson and Spearman permutation tests.
- Fixed acidity has the highest variance inflation factor, VIF = 7.881.

The 11.5 %vol level is a fixed descriptive comparison point. It is not an
estimated breakpoint. The analysis is observational and supports association
claims only; it does not establish causation or justify a prediction,
classification, clustering, or breakpoint model.

## Data source

The included file is the official UCI Machine Learning Repository Wine Quality
Data Set, red-wine file, dataset ID 186:

<https://archive.ics.uci.edu/dataset/186/wine+quality>

No download is required because the exact CSV is included at
`../wp1/winequality-red.csv` shared with the team cleaning package. Its SHA-256 is:

```text
4a402cf041b025d4566d954c3b9ba8635a3a8a01e039005d97d6a710278cf05e
```

## Package contents

```text
../wp1/winequality-red.csv        shared exact UCI red-wine source data
src/wp3_analysis.py                analysis and statistical tests
src/wp3_plots.py                   reproducible figure generation
run_wp3.py                         full analysis command-line entry point
tables/                            eleven complete result tables
figures/                           three high-resolution result figures
key_results.json                   headline numeric results
tests/test_wp3_analysis.py         reusable-method unit tests
tests/test_submitted_results.py    tests against the submitted outputs
verify_submitted_results.py        independent file, checksum, shape and value checks
OUTPUT_MANIFEST.csv                paths, dimensions, row counts and SHA-256 values
run_and_verify.ps1                 one-command Windows verification
requirements.txt                   pinned Python dependency ranges
```

## Environment setup

From the package root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

The full analysis uses 10,000 permutation tests and 10,000 bootstrap
resamples with random seed 42.

## Recompute all results

Run:

```powershell
python run_wp3.py --data ../wp1/winequality-red.csv --output outputs
```

The command recreates `outputs/tables/`, `outputs/figures/`, and
`outputs/key_results.json`. The submitted copies are stored directly under
`tables/`, `figures/`, and `key_results.json` so a reviewer can inspect them
without running code.

## Test and verify the submitted results

Run the complete verification sequence:

```powershell
python -m unittest discover -s tests -v
python verify_submitted_results.py
```

Or run both steps with one command:

```powershell
powershell -ExecutionPolicy Bypass -File .\run_and_verify.ps1
```

A successful run ends with:

```text
PASS: WP3 submitted results, tables, figures, data and manifest verified.
```

The verification script checks the raw-data hash, table headers and row
counts, all headline coefficients, threshold counts and confidence intervals,
the highest VIF, Holm-adjusted significance counts, PNG dimensions, manifest
checksums, and package cleanliness. It does not require network access.

## Method summary

- Exact duplicates are identified across all twelve assay columns.
- Pearson and Spearman associations use two-sided permutation tests with
  Holm adjustment across eleven measurements.
- Correlation confidence intervals use the Fisher z transformation.
- Partial correlations residualize both measurements and quality on alcohol
  before computing the association.
- The threshold contrast reports the difference in high-score proportions,
  a percentile bootstrap interval for that difference, a permutation p-value,
  and Fisher's exact test.
- VIF is descriptive and is used only to identify linear redundancy among the
  eleven chemical predictors.
- PCA is descriptive and is not used for clustering or classification.

## Interpretation boundary

The fixed 11.5 %vol split is easier to communicate than a data-derived
breakpoint and was not optimized against the outcome. The large observed gap
supports a cautious association statement. It does not show that increasing
alcohol causes higher quality, and the data do not support causal or
predictive claims.
