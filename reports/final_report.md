# Wine Quality Exploratory Data Analysis

**AI1003 | Team 02 | Final report draft**  
**Dataset:** UCI Wine Quality, dataset ID 186  
**Analysis scope:** Red wine is the primary population. White wine appears only as a separate descriptive reference in WP2.

> Draft status: the team must fill the contribution percentages and confirm authorship/AI declarations before submission. The WP2/WP3 and WP4 results use different sample scopes, which are stated by section.

## 1. Introduction

Wine quality is an ordinal sensory score. This project uses exploratory data analysis (EDA) to describe how measured physicochemical properties vary with the score in the UCI Wine Quality data. The team organized the analysis into four work packages: data cleaning (WP1), score distributions and tiers (WP2), correlations and a fixed alcohol comparison (WP3), and acidity, sulfur dioxide, and density chemistry (WP4).

The project asks which measurements show the clearest descriptive relationships with red-wine quality, how the score distribution affects interpretation, and what additional structure appears when chemistry is decomposed into components. The analysis is observational. Correlation and group differences do not show that a chemical measurement causes a higher or lower score. The team did not train a predictive model, classifier, or clustering algorithm.

## 2. Data and cleaning

The UCI source contains 1,599 red-wine records and 4,898 white-wine records. Each record has 11 physicochemical measurements and one quality score. The team cleaning entry point reads the semicolon-delimited official CSV files, normalizes column names, checks required fields and missing values, and identifies duplicates by exact agreement across the 11 measurements. It retains the first source record in each duplicate group, retains outliers, and does not impute values.

The red file contains 240 duplicate rows in 220 duplicate groups. Deduplication leaves 1,359 red wines. The white file contains 937 duplicate rows and leaves 3,961 white wines. The reproduced combined file has 5,320 records. WP1 tests confirm the row counts, equality of the 13 source columns to the historical cleaned file, and derived-field identities. The WP3 verifier separately confirms the official red-source checksum.

WP1 adds `bound_SO2 = total_sulfur_dioxide - free_sulfur_dioxide`, `molecular_SO2 = free_sulfur_dioxide / (1 + 10^(pH - 1.81))`, `total_acidity = fixed_acidity + volatile_acidity`, a density residual from an alcohol-and-sugar decomposition, and quality tiers. The tiers are low for scores at or below 5, medium for score 6, and high for scores at or above 7. WP4 also calculates additional chemistry proportions within its own workflow.

The historical `cleaned_wine.csv` includes an `outlier_count` column whose exact calculation rule was not supplied. The new cleaning pipeline does not recreate or use that field. It preserves the original file for comparison and produces a separately auditable output without that unexplained metadata.

### 2.1 Analysis sample conventions

WP2 and WP3 use the 1,359 deduplicated red wines as their primary sample. WP4's submitted chemistry tables and report use the 1,599 raw red-wine records as their primary sample and include a raw-versus-deduplicated robustness comparison. WP4's conclusions must therefore be cited with `n = 1,599`, while WP2/WP3 results use `n = 1,359` or the relevant subgroup denominator. These sections are complementary analyses, not one pooled output from an identical file.

## 3. Methods

WP2 describes score and tier frequencies, computes score entropy using base 2, summarizes 11 measurements by tier, and presents all 11 red-wine distributions. It compares each pair of tiers using two-sided Mann–Whitney U tests and applies Holm correction across the 33 comparisons. It reports Cohen's d, Cliff's delta, and 95% BCa bootstrap intervals for mean differences and Cohen's d, using 10,000 resamples per comparison.

WP3 uses Pearson and Spearman correlations to describe measurement-score relationships. It reports permutation tests with Holm adjustment across the 11 measurements, partial rank correlations controlling for alcohol, a descriptive PCA, and a fixed 11.5% vol split. The 11.5% comparison was set in advance for communication and is not an estimated breakpoint. Its high-score outcome is quality at least 7.

WP4 uses Spearman rank correlations with 95% BCa intervals, partial correlations where relevant, tier comparisons, and raw-versus-deduplicated robustness checks. It derives bound and molecular SO₂ to distinguish total, free, bound, and active forms. Its density analysis describes how alcohol, sugar, and acids contribute to observed density differences. The density decomposition is descriptive and does not predict quality.

## 4. Results

### 4.1 Scores cluster around the middle

In the WP2 deduplicated red sample (`n = 1,359`), the low, medium, and high tiers contain 640, 535, and 184 wines. Scores 5 and 6 together account for 81.82% of the sample. Only 17 wines (1.25%) score 8. The score entropy is 1.740 bits, or 0.673 after normalization by the six score values observed in this sample. Entropy describes score concentration and does not determine the correct number of quality tiers.

![Red-wine quality score and tier counts.](../presentation/assets/wp2_scores.png)

### 4.2 Alcohol and volatile acidity show the clearest tier patterns

In WP2, alcohol increases across tier medians from 9.7% vol in the low tier to 11.6% vol in the high tier. The low-minus-high Cohen's d is −1.960 (95% BCa CI [−2.218, −1.694]). Volatile acidity decreases from 0.59 to 0.37 g/L, with a low-minus-high Cohen's d of +1.066 (95% BCa CI [+0.906, +1.215]). The signs follow the low-minus-high definition. These group differences are descriptive.

WP3's deduplicated sample gives a Spearman correlation of +0.488 between alcohol and quality and −0.387 between volatile acidity and quality. Sulphates have a Spearman correlation of +0.381, which decreases to +0.327 after controlling for alcohol rank. The methods agree on the direction of the strongest patterns while answering different questions: WP2 compares pre-defined score tiers, while WP3 measures rank association across individual scores.

![Spearman correlation heatmap for the deduplicated red-wine sample.](../presentation/assets/wp3_corr.png)

### 4.3 High-score frequency differs across the fixed alcohol split

In WP3, 88 of 1,138 wines at or below 11.5% vol are high-score wines (7.7%). Above 11.5% vol, 96 of 221 wines are high-score wines (43.4%). The difference is 35.7 percentage points, with a 95% bootstrap interval from 29.1 to 42.5 percentage points. This is a sample contrast at a fixed threshold. It does not establish a causal alcohol effect or an optimal alcohol level.

![Observed high-score rates across the fixed 11.5% alcohol comparison.](../presentation/assets/wp3_threshold.png)

### 4.4 Acidity composition carries more signal than total acidity

WP4's raw red sample (`n = 1,599`) reports a Spearman correlation of −0.381 between volatile acidity and quality, +0.213 for citric acid, and +0.114 for fixed acidity. Total acidity has a smaller correlation of +0.071. The component measurements move in different directions, so the sum conceals variation in acid composition. These associations do not establish that changing one acid would change a sensory score.

![Acidity composition and quality associations in the raw red-wine sample.](../presentation/assets/wp4_acidity.png)

### 4.5 SO₂ components differ in their relationship with quality

In WP4's raw sample, bound SO₂ correlates with quality at −0.233 and total SO₂ at −0.197. Free SO₂ has a weaker correlation of −0.057. Molecular SO₂ has a correlation of −0.046, with a 95% interval that crosses zero. Total SO₂ equals free plus bound SO₂ by construction. The patterns describe these records and cannot distinguish winemaking decisions, storage history, or other causes.

![Free, bound, total and molecular SO₂ patterns.](../presentation/assets/wp4_so2.png)

### 4.6 Alcohol and sugar relate to density in opposite directions

In WP4, alcohol is negatively associated with density (Spearman ρ = −0.462), while residual sugar is positively associated with density (ρ = +0.422). Residual sugar has little direct rank association with quality (ρ = +0.032). The decomposition is consistent with ethanol lowering density and dissolved sugar raising it. This result concerns the composition of the liquid and does not establish a quality mechanism.

## 5. Discussion and limitations

Across WP2–WP4, higher observed quality is most consistently associated with higher alcohol and lower volatile acidity. The score distribution is concentrated around 5 and 6, and the score-8 group is sparse. WP4 adds evidence that overall totals can hide component differences, especially for acid composition and SO₂. The density result provides a compositional explanation for why stronger wines can be less dense even when dissolved sugar raises density.

Several limitations govern interpretation. Quality is an ordinal sensory score, and the data do not include controlled winemaking conditions or assessor-level information. Observational associations cannot establish causality. The 11.5% vol split is a fixed descriptive comparison, not a discovered threshold. WP4 uses raw records for its primary analysis while WP2/WP3 use deduplicated red wines, so their sample counts and coefficients should remain attributed to their work package. The historical `outlier_count` field lacks a documented rule. Although the official UCI sources reproduce the frozen 13-column data, the extra historical metadata cannot be independently reconstructed.

## 6. Conclusion

The team's EDA identifies three findings. First, scores cluster at 5 and 6, while score 8 is uncommon. Second, alcohol has the strongest positive association and volatile acidity the strongest negative association with observed quality across the tier and correlation analyses. Third, decomposed chemistry clarifies patterns that totals obscure, including acid composition, bound versus molecular SO₂, and opposing alcohol and sugar contributions to density. These results describe the UCI sample and do not support causal or predictive claims.

## 7. Team contributions

The course report requires contribution percentages totaling 100%. The materials identify WP1 contributor Jing Chenzhe (景琛哲), WP3 contributor Jingrui Luo (罗景瑞), and WP4 contributor Wang Zunyi (王樽镒). The WP2 package does not identify an individual author, and the team leader's name and all percentages require team confirmation. Do not submit this table with blanks.

| Member | Main responsibilities | Contribution |
|---|---|---:|
| Jing Chenzhe (景琛哲) | WP1 data cleaning and audit rules | 20%* |
| Cai Yongkai (蔡永开) | WP2 score distributions and tier analysis | 20%* |
| Jingrui Luo (罗景瑞) | WP3 correlations and threshold comparison | 20%* |
| Wang Zunyi (王樽镒) | WP4 acidity, SO₂ and density analysis | 20%* |
| Yi-Ming Na (那益铭) | WP5 integration, final report, presentation and coordination | 20%* |
| **Total** | Shares follow the approved project proposal | **100%*** |

*The percentages and member-to-work-package assignments reproduce the team's project proposal. The team must confirm that the final actual contributions still match this agreed distribution before submission and revise the table if responsibilities changed.*

## 8. AI-use declaration

The team used AI tools at different stages. WP1's original author reports that the duplicate criterion and four-row demonstration were written by the author, with AI assistance for spreadsheet input/output. The integrated UCI cleaning pipeline and its regression tests were drafted with Codex from the team's documented rules, derived-field definitions, and official UCI source data. The WP2 package states that AI generated its analysis code, tests, figures, report draft, and slide content. WP3's package identifies AI assistance in its analysis and documentation workflow. WP4's author identifies DeepSeek assistance in code scaffolding, visualization, report and slide drafts, and documentation, while claiming the chemistry questions, interpretations, and verification as author work.

The integrated presentation, report integration, and README were prepared with Codex using the work-package materials. Team members must review this declaration, correct it to reflect the actual division of work, and retain only statements they can verify.

## References

Cortez, P., Cerdeira, A., Almeida, F., Matos, T., and Reis, J. (2009). Modeling wine preferences by data mining from physicochemical properties. *Decision Support Systems*, 47(4), 547–553. UCI Machine Learning Repository, Wine Quality dataset, ID 186. <https://archive.ics.uci.edu/dataset/186/wine+quality>.

## Reproducibility

Run commands and package-level methods are documented in the root `README.md` and each work-package README. The official raw source files are retained in the private repository for reproducibility. If course rules prohibit raw data in the code archive, exclude those source CSV files from that archive while retaining the cleaning code, cleaned outputs, audit, tests, and source citation.

## Final submission checklist

- **10 December 2026 presentation:** 10 minutes in English, followed by a 2-minute code demo and 3-minute Q&A. Plan about 2 speaking minutes per member.
- **14 December 2026, 23:59 code archive:** include code, tests, generated tables and figures, README and run instructions. Exclude original UCI CSV files from the course archive. Keep them in private GitHub for reproducibility.
- **15 December 2026, 23:59 final report:** use the required course template. Confirm actual contribution shares, authorship and AI-use statements. The current files remain drafts until checked.
- **Before upload:** verify figures and references, preserve the WP2/WP3 `n = 1,359` and WP4 `n = 1,599` sample labels, and rehearse the demo on the presentation computer.
