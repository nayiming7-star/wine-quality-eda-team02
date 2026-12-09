# Red Wine Quality EDA | AI1003 Team 02

This repository contains the team's exploratory analysis of physicochemical measurements and sensory quality scores in the UCI Wine Quality dataset. The project describes patterns and associations. It does not build a prediction or classification model and does not make causal claims.

## Team 02 deliverables

| Deliverable | File |
| --- | --- |
| Classroom presentation | [Team02_Classroom_Presentation.pptx](https://github.com/nayiming7-star/wine-quality-eda-team02/releases/download/team02-deliverables/Team02_Classroom_Presentation.pptx) |
| Complete presentation script | [Team02_Final_Presentation_Script.docx](presentation/Team02_Final_Presentation_Script.docx) |
| Recorded demo with denoised original narration | [MP4 video](presentation/Team02_Demo_Denoised.mp4) and [English subtitles](presentation/Team02_Demo_Denoised.srt) |
| Presentation, script and demo bundle | [Team02_Presentation_Package.zip](https://github.com/nayiming7-star/wine-quality-eda-team02/releases/download/team02-deliverables/Team02_Presentation_Package.zip) |
| Two-minute live demo | [Demo guide](presentation/DEMO.md) and [runnable entry point](presentation/demo.py) |
| Course code archive | [Team02_Code_Submission.zip](https://github.com/nayiming7-star/wine-quality-eda-team02/releases/download/team02-deliverables/Team02_Code_Submission.zip) |
| Integrated report draft | [Editable Word draft](https://github.com/nayiming7-star/wine-quality-eda-team02/blob/final-presentation/reports/Team02_Final_Report_DRAFT.docx), [PDF draft](https://github.com/nayiming7-star/wine-quality-eda-team02/blob/final-presentation/reports/Team02_Final_Report_DRAFT.pdf), and [Markdown source](https://github.com/nayiming7-star/wine-quality-eda-team02/blob/final-presentation/reports/final_report.md) |

The classroom deck synthesizes WP1–WP4 across 14 slides. WP1 occupies slides 3–5 and covers the 11-measurement duplicate rule, the four-record validation and full-data workflow, and the red/white cleaning audit. Implementation is explained with editable diagrams and tables, following the course requirement to show program code in the demo. Team lead 那益铭
coordinates the opening, conclusion, live code demo, README, and report assembly.

## Repository structure

| Path | Contents |
|---|---|
| `wp1/` | Full UCI cleaning pipeline, source files, audit output, cleaned dataset, tests and authorship/AI-use declaration |
| `wp2/` | Red-wine score tiers, distributions, effects, report, figures and reproducibility tests |
| `wp3/` | Correlation and fixed 11.5% alcohol comparison, raw UCI red wine data and verification workflow |
| `wp4/` | Acidity, SO₂ and density analyses, report materials, figures and verification workflow |
| `presentation/` | Final classroom PPT, complete script, recorded demo, subtitles, live-demo entry point, figures and instructions |

Each work package preserves its own inputs and commands. Read the package README before running an analysis.

## Data and analysis scope

- WP2 and WP3 use 1,359 deduplicated red wines. WP3 documents 240 exact duplicates removed from the 1,599-row source.
- WP4's primary report uses 1,599 raw red wines and includes a deduplicated robustness check.
- WP2 presents white wines as a separate descriptive reference. No red–white hypothesis tests are pooled into its primary analysis.
- The supplied cleaned file contains 5,320 records across red and white wines. The origin of its `outlier_count` metadata is not fully documented.
- The original WP1 demonstration file covers four built-in rows. The integrated `wp1/clean_wine.py` runs the UCI cleaning workflow and reproduces the 5,320-row analysis file on the 13 source columns. It also creates five documented derived fields. The old `outlier_count` field has no documented generation rule.

Always state the work package and sample size when presenting a statistic. WP2/WP3 and WP4 use different sample scopes.

## Reproduce the work packages

Run commands from the repository root. Python 3.12 is the shared recommended environment. Install each package's listed dependencies before running it.

For the course ZIP, download the [official UCI Wine Quality archive](https://archive.ics.uci.edu/static/public/186/wine+quality.zip) and place the unmodified `winequality-red.csv` and `winequality-white.csv` in `wp1/` before running WP1, WP3, or WP4. The WP2 demo uses the included cleaned input.

### WP1

From the repository root:

```powershell
python -m pip install pandas numpy
python wp1/clean_wine.py --raw-dir wp1 --output-dir wp1/processed
python -m unittest discover -s wp1 -p "test_clean_wine.py" -v
```

The pipeline deduplicates on the 11 physicochemical measurements, keeps the first source record, retains outliers, and records an audit.

### WP2

```powershell
Push-Location wp2
python -m pip install -r requirements.txt
python wp2_analysis.py
python -m unittest test_analysis.py -v
Pop-Location
```

On Windows, `wp2/run_analysis_windows.bat` creates a local virtual environment, installs dependencies, runs the analysis and runs its checks.

### WP3

```powershell
Push-Location wp3
python -m pip install -r requirements.txt
python run_wp3.py --data ../wp1/winequality-red.csv --output outputs
python -m unittest discover -s tests -v
python verify_submitted_results.py
Pop-Location
```

### WP4

```powershell
Push-Location wp4
python -m pip install -r requirements.txt
python verify_handover.py
python -m pytest tests -q
Pop-Location
```

WP4 uses its package loader to reproduce the raw-sample analysis and its deduplicated robustness check. The integrated cleaning entry point is `wp1/clean_wine.py`.

## Two-minute demo

Follow [`presentation/DEMO.md`](presentation/DEMO.md). From the repository root, run `python -m presentation.demo` after installing WP2 dependencies. The demo recomputes one effect from the cleaned CSV and checks it against the saved result.

## Team roles and contributions

The approved project proposal assigns 20% to each of five members: Jing Chenzhe (景琛哲, WP1), Cai Yongkai (蔡永开, WP2), Jingrui Luo (罗景瑞, WP3), Wang Zunyi (王樽镒, WP4), and Yi-Ming Na (那益铭, WP5/team leader). The final report records this planned 100% split. Confirm it against actual work before submission and update it if responsibilities changed.

## AI-use declaration

AI use in WP1–WP4 is described in the work-package declarations. WP1's author states that the duplicate rule and sample script were written by the author, with AI assistance for Excel input/output. Codex drafted the integrated cleaning code and tests from the team's rules and official UCI data.

Codex assisted 那益铭 with the team README, live-demo code and guide, integrated report draft, slide integration and formatting, script editing and transitions, and verification, packaging and GitHub updates. The live demo calls WP2's analysis functions to recompute an effect from the team's cleaned data. The recorded demo uses 那益铭's own voice. Codex assembled the code/result/figure scenes, synchronized English subtitles and reduced recording noise. An obsolete spoken slide reference was removed when WP1 expanded to three slides.

Team members must review these statements and update them to reflect their actual work before submission.

## Sources

Wine Quality dataset, UCI Machine Learning Repository, dataset ID 186: <https://archive.ics.uci.edu/dataset/186/wine+quality>.

## Course deliverables

- Presentation: 10 December 2026, 10-minute English presentation, 2-minute code demo and 3-minute Q&A. The plan gives each of five members about two minutes to present their work package.
- Code archive due 14 December 2026 at 23:59. The compact course ZIP includes code, generated analysis outputs, tests and instructions. Download the original UCI CSVs separately for workflows that need them.
- Final report: 15 December 2026 at 23:59. Use the required course template and verify figures, references, contribution shares and AI-use disclosure.

The integrated report still needs the official iSpace template and confirmation of actual contribution shares and AI-use statements.
