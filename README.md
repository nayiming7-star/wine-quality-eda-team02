# Red Wine Quality EDA | AI1003 Team 02

We use exploratory data analysis to study how measured properties of red wine relate to taster scores. The red wine file has 1,599 rows, 11 physicochemical measurements and a quality score.

## Data setup

1. Download the [UCI Wine Quality dataset](https://archive.ics.uci.edu/dataset/186/wine+quality).
2. Extract the archive and put the semicolon-delimited red wine CSV at `data/raw/winequality-red.csv`.
3. Run project commands from the repository root. The cleaning and analysis entry points and Python dependency list are pending the first implementation PRs.

## Team handoff

| Work package | Deliverables |
| --- | --- |
| WP1 Data and cleaning | Cleaning entry point, tests, data dictionary, datasets with and without exact duplicates |
| WP2 Distributions and tiers | Distribution plots, effect sizes and confidence intervals, report section 3.1 |
| WP3 Correlation and threshold | Correlation results, alcohol threshold comparison, report section 3.2 |
| WP4 Acidity, SO2 and trade-offs | Figures and tables for acidity, sulphur dioxide and density trade-offs, report section 3.3 |
| WP5 Figures, report and demo | Shared plot style, integrated report and slides, demo, README and submission archive |

Develop each work package on its own branch and open a pull request to `main`. Include reproduction commands and links to the relevant tables or figures. Have a teammate review the changes before merging.

Team milestones are Nov 27 for cleaning, Dec 3 for analysis and figures, and Dec 8 for rehearsal. The presentation is Dec 10, the code archive is due Dec 14 at 23:59 and the report is due Dec 15 at 23:59.

## AI use

Codex created the initial repository layout, ignore rules and README. Update this section as analysis code is added to identify AI-generated code and team-written code.
