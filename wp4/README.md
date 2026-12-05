# WP4 — Acidity, sulphur chemistry and trade-offs

One member's slice of the AI1003 2026 Fall group project on the UCI **Wine
Quality** dataset (ID 186, red wines, 1,599 × 12). It answers the two chemistry
questions of the proposal (Q4 and Q5) and produces report section **3.3**, three
figures, one data table and a three-slide block for the presentation.

Nothing here is a predictive model: the analysis is descriptive, and every
statement is an association with a confidence interval attached.

## What it answers

| Question | Answer in one line |
|---|---|
| Q4 — how do free and total SO₂ relate, does the bound fraction reflect preservation? | Total = free + bound exactly; the score signal rides on the **bound** pool (ρ = −0.23) and the bound share (66% → 57% across tiers), while the **active molecular dose** is flat (ρ = −0.05). SO₂ records what a wine needed, not a style. |
| Q5 — do better wines show a balanced acid profile, do stronger wines carry more sugar and density? | Total acidity is unrelated to the score (ρ = +0.07) but its **composition** is not (volatile −0.38, fixed +0.11, citric +0.21). Stronger wines are **lighter**: alcohol +1.6 %vol comes with density −10 × 10⁻⁴ g/cm³. Sugar buys density (+0.42) and no score (+0.03). |

## Quick start

```bash
python -m pip install -r requirements.txt
python verify_handover.py         # rebuild everything and run all 13 checks (~15 s)
python run_analysis.py            # figures/, tables/, reports/metrics.json
python -m pytest tests -q         # 10 checks on the cleaning rules and chemistry identities
python reports/build_section.py   # reports/WP4_section_3.3.docx  and  .md
python reports/build_slides.py    # reports/WP4_slides.pptx  (3 slides + 1 backup, with notes)
```

`verify_handover.py` needs Pillow for the image checks; the document builders need
`python-docx` / `python-pptx`. The analysis itself needs pandas, numpy, scipy,
statsmodels, matplotlib and PyYAML — all of them ship with Anaconda.
Tested with Python 3.14, pandas 3.0, numpy 2.4, matplotlib 3.11, scipy 1.18.

## Handover acceptance

The reviewer asked for two claims to be checkable from code and result tables, not
from the text. `verify_handover.py` exists for that and is the "交接命令":

```bash
python verify_handover.py          # rebuild + every check
python verify_handover.py --fast   # keep the existing outputs, only check them
```

It rebuilds the figures and tables from `data/raw`, then compares:

| Check | What it proves |
|---|---|
| `tables/chem.csv` values vs a fresh Spearman | 20 coefficients reproduce to 1e-6 and lie inside their stored intervals |
| BCa interval of volatile acidity | recomputed with 10,000 resamples and seed 42, **identical** to the stored row (ρ = −0.381, 95% CI −0.423 to −0.336) |
| `tables/chem_robustness.csv` | raw vs de-duplicated ρ recomputed pair by pair; **largest \|Δρ\| = 0.0094**, against the 0.02 bar — so "no coefficient moves by more than 0.01" is true |
| `tables/chem_by_tier.csv`, `density_model.csv` | tier means and the density decomposition reproduce |
| PNGs | 300 dpi, 16.6 × 11.0 cm, white background, i.e. exactly the team figure spec |
| source scan | no absolute paths in the code |
| README | the AI-use declaration is present |
| pytest | 10 tests pass |

Exit code 0 and `all 13 checks passed` is the acceptance signal.

## Layout

```
config.yaml                     paths and parameters (seed, bootstrap, pKa, tier bins)
verify_handover.py              acceptance check: rebuild + all verifications
../wp1/winequality-red.csv     shared official source file from the WP1 package;
                                exclude raw source files from the final submission archive
src/clean.py                    stand-in for WP1's pipeline: load, audit, derived columns
src/analysis/chem.py            the whole section: statistics, figures, tables, metrics
src/analysis/stats_utils.py     Spearman + BCa bootstrap, partial Spearman, effect sizes, Holm
src/plots/style.py              team style sheet: Okabe-Ito palette, 8.6/16.6 cm canvas, 300 dpi
tests/test_chem.py              cleaning rules and chemistry identities
run_analysis.py                 one command rebuild
figures/fig_acidity.png         report figure 7
figures/fig_so2.png             report figure 8
figures/fig_tradeoff.png        report figure 9
figures/slides/*.png            single-panel versions used in the deck
tables/chem.csv                 every quantity quoted in section 3.3
tables/chem_by_tier.csv         three-tier profile with Cohen's d, Cliff's delta, Holm p
tables/chem_robustness.csv      raw vs de-duplicated rho (|Δρ| ≤ 0.02 check)
tables/density_model.csv        density decomposition coefficients
reports/metrics.json            machine-readable numbers used by the builders
reports/build_section.py        report section draft (needs python-docx)
reports/build_slides.py         deck block with speaker notes and timings (needs python-pptx)
reports/WP4_section_3.3.md      the same section as markdown, for pasting
reports/WP4_script.md           speaker notes + a 311-word rehearsal script (~2:00)
reports/WP4_QA_cards.md         eight likely questions with short answers
docs/MOLECULAR_SO2.md           note on the sign error in the v1.0 data dictionary
```

## Method in one paragraph

Spearman rank correlation is the primary measure because residual sugar and SO₂
are strongly right-skewed; Pearson is reported alongside in the tier table. Every
coefficient carries a 95% **BCa bootstrap** interval (10,000 resamples, seed 42)
and the sample size. Associations that could be the alcohol effect in disguise are
re-estimated at a fixed alcohol level with a rank-residual partial correlation.
Tier contrasts use Mann–Whitney U with Holm correction and report Cohen's d and
Cliff's delta. The main analysis uses the raw 1,599 rows; the de-duplicated 1,359
rows serve as a robustness check, and every quoted coefficient moves by at most
0.01 between the two.

## Integration notes for the group

* `src/clean.py` remains the WP4 package's local loader and analysis adapter.
  The integrated team cleaning entry point is in `../wp1/clean_wine.py`. WP4's
  submitted results and tests still use this adapter to preserve the verified
  raw-sample analysis (`n = 1,599`) and the separate deduplicated robustness
  check (`n = 1,359`).
* The data dictionary's `molecular_SO2` formula has a **sign error** in v1.0
  (`1.81 − pH` instead of `pH − 1.81`). See `docs/MOLECULAR_SO2.md` before the
  data freeze — the figures and tables here use the correct form.
* Figure and table numbers in the draft (7–9, Table 3) are placeholders; set
  `FIG_START` / `TABLE_NO` at the top of `reports/build_section.py` once the
  assembled report fixes its numbering.
* Do not ship `data/raw/` in the final archive; the course forbids including the
  original dataset. `tables/chem.csv` and the figures are small and can travel.

## AI use declaration

This section is required by the course README rules: describe how AI tools were
used and say which parts were AI-generated and which were written by the author.

> **Tool.** DeepSeek, used as an AI assistant while preparing the WP4 block.
>
> **AI-assisted.** The scaffolding of `src/analysis/chem.py`, `src/plots/style.py`
> and `verify_handover.py`; the matplotlib styling and panel layout; the first
> drafts of the section 3.3 prose and of the slide text and speaker notes; the
> wording of `docs/MOLECULAR_SO2.md` and the Q&A cards.
>
> **Written by the author.** The choice of Q4/Q5 as the analytical questions, the
> decision to test three acids separately rather than one acidity index, the
> molecular-SO₂ derivation from pKa (and the finding that the v1.0 dictionary has
> the exponent sign reversed), the interpretation of the bound fraction as a record
> of preservation, the density decomposition and its caveat, and the final text.
>
> **Verified by the author.** Every number in the report and the deck was checked
> against `tables/chem.csv`; the analysis was re-run end to end with
> `verify_handover.py`; no AI tool generated data, results or figures that were not
> recomputed from the raw file.
>
> Adjust this wording so that it matches what actually happened before submitting.

## PR review checklist

1. `python verify_handover.py` exits 0 and prints 13 passes.
2. Spot-check one row of `tables/chem.csv` against the figure annotation.
3. Confirm `data/raw/` is excluded from the final archive and that the v1.0
   dictionary formula is fixed by member 1.
