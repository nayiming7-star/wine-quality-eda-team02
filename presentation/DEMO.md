# Two-minute code demo

## Before the presentation

Use Python 3.12 and open a terminal in the `wp2` directory. Install the WP2 dependencies once:

```powershell
python -m pip install -r requirements.txt
```

The WP2 script reads `cleaned_wine.csv`, writes outputs under `figures/` and `tables/`, and runs independently of the other work packages. Run it before the presentation so the live demo only needs the test command and a quick inspection of one output.

## Live demo timeline

| Time | Action | What to say |
|---|---|---|
| 0:00–0:20 | Show the repository and `wp2/README.md`. | “Each work package has its own reproducible workflow. I will show the tier analysis.” |
| 0:20–0:45 | Run `python -m unittest test_analysis.py -v`. | “These checks verify sample counts, tier counts, effect calculations, Holm adjustment, entropy and figure resolution.” |
| 0:45–1:15 | Open `figures/fig4_red_cohens_d_ci.png`. | “This figure compares low and high red-wine quality tiers. Alcohol has the largest standardized difference in this comparison.” |
| 1:15–1:40 | Open `tables/red_pairwise_effects.csv` and point to the alcohol row. | “The table stores the effect size and its 95% BCa interval, as well as the corrected p-value.” |
| 1:40–2:00 | State the interpretation boundary. | “These are descriptive associations in this sample. They do not show that a chemical measurement causes a higher score.” |

## If you need to rerun the analysis live

```powershell
python wp2_analysis.py
```

This regenerates report files, figures and tables. It may take longer than the prepared test-and-inspection flow, so use it only if the environment has already been checked before presenting.

## Scope note

WP2 and WP3 use 1,359 deduplicated red wines. WP4 currently documents a raw 1,599-row primary analysis with a deduplicated robustness check. State the sample size for each work package and do not combine their figures as though they came from the same analysis file.

WP1 includes a four-row demonstration script and a cleaned data file, but the submitted script does not reproduce the full cleaning output. Do not present it as an end-to-end cleaning pipeline.
