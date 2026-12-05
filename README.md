# Red Wine Quality EDA | AI1003 Team 02

This repository contains the team's exploratory analysis of physicochemical measurements and sensory quality scores in the UCI Wine Quality dataset. The project describes patterns and associations. It does not build a prediction or classification model and does not make causal claims.

## Presentation

The integrated 12-slide presentation is in [`presentation/team02_final_presentation.pptx`](presentation/team02_final_presentation.pptx). Its editable source and chart assets are in `presentation/`. The deck synthesizes WP1–WP4 and includes a two-minute code demonstration plan.

## Repository structure

| Path | Contents |
|---|---|
| `wp1/` | Cleaning materials, cleaned dataset and authorship/AI-use declaration |
| `wp2/` | Red-wine score tiers, distributions, effects, report, figures and reproducibility tests |
| `wp3/` | Correlation and fixed 11.5% alcohol comparison, raw UCI red wine data and verification workflow |
| `wp4/` | Acidity, SO₂ and density analyses, report materials, figures and verification workflow |
| `presentation/` | Integrated PPT, deck builder, figures used by the deck and demo instructions |

Each work package preserves its own inputs and commands. Read the package README before running an analysis.

## Data and analysis scope

- WP2 and WP3 use 1,359 deduplicated red wines. WP3 documents 240 exact duplicates removed from the 1,599-row source.
- WP4's primary report uses 1,599 raw red wines and includes a deduplicated robustness check.
- WP2 presents white wines as a separate descriptive reference. No red–white hypothesis tests are pooled into its primary analysis.
- The supplied cleaned file contains 5,320 records across red and white wines. The origin of its `outlier_count` metadata is not fully documented.
- The submitted WP1 Python file demonstrates duplicate handling on four built-in rows. It does not regenerate the full cleaned CSV, so the complete cleaning pipeline is not yet independently reproducible from that script.

Always state the work package and sample size when presenting a statistic. WP2/WP3 and WP4 use different sample scopes.

## Reproduce the work packages

Run commands from the repository root. Python 3.12 is the shared recommended environment. Install each package's listed dependencies before running it.

### WP1

See `wp1/README.md`. The included script is a small demonstration. It is not a command to regenerate `wp1/cleaned_wine.csv`.

### WP2

```powershell
python -m pip install -r wp2/requirements.txt
python wp2/wp2_analysis.py
python -m unittest discover -s wp2 -p "test_analysis.py" -v
```

On Windows, `wp2/run_analysis_windows.bat` creates a local virtual environment, installs dependencies, runs the analysis and runs its checks.

### WP3

```powershell
python -m pip install -r wp3/requirements.txt
python wp3/run_wp3.py --data wp3/data/raw/winequality-red.csv --output wp3/outputs
python -m unittest discover -s wp3/tests -v
python wp3/verify_submitted_results.py
```

### WP4

```powershell
python -m pip install -r wp4/requirements.txt
python wp4/verify_handover.py
python -m pytest wp4/tests -q
```

WP4's `src/clean.py` is currently a stand-in for the missing official full WP1 cleaning pipeline. Do not describe it as a finalized integration.

## Two-minute demo

Follow [`presentation/DEMO.md`](presentation/DEMO.md). The recommended live path runs the WP2 verification tests, opens the Cohen's d interval figure and checks one row in the effect table. Prepare dependencies and run the analysis once before the presentation.

## Team roles and contributions

The package materials identify contributors for WP1–WP4. The team should confirm each member's final presentation role and enter the required contribution percentages, totaling 100%, in the final course report. This repository does not infer or assign contribution percentages.

## AI-use declaration

AI tools assisted with the repository setup and with parts of the WP2, WP3 and WP4 code, tests, plots, report text and presentation materials, as described in each work package's own declaration. WP1's author states that the duplicate rule and sample script were written by the author, while AI assisted with Excel input/output. The full WP1 production cleaning workflow is not included. Team members must review these statements and update them to reflect their actual work before submission.

## Sources

Wine Quality dataset, UCI Machine Learning Repository, dataset ID 186: <https://archive.ics.uci.edu/dataset/186/wine+quality>.

## Course deliverables

- Presentation: 10 December 2026, 10-minute English presentation, 2-minute code demo and 3-minute Q&A.
- Code archive: 14 December 2026 at 23:59.
- Final report: 15 December 2026 at 23:59.

The final report must include the required contribution percentages and AI-use disclosure. Exclude original raw data from the final course archive if required by the course instructions, even though a raw source file is retained in the WP3 GitHub reproducibility package.
