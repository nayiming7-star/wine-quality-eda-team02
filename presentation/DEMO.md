# Two-minute live code demo

Start from slide 14 of the final classroom deck. The alcohol effect-size figure appears on slide 7.

The [recorded demo](Team02_Demo_Denoised.mp4) lasts approximately 86 seconds. Its [English subtitle file](Team02_Demo_Denoised.srt) matches the video's embedded subtitles. The narration is 那益铭's own recording with noise reduction. The obsolete phrase “from slide five” was removed after the classroom deck's slide order changed. Code and terminal scenes are prepared visuals based on the actual source and verified output.

Presenter: 那益铭. Run from the repository root with Python 3.12. Install the
dependencies before class and run both commands once on the demo laptop.

```powershell
python -m pip install -r wp2/requirements.txt
python -m presentation.demo
```

For the live demo, have [the demo entry point](demo.py), the
[WP2 calculation](../wp2/wp2_analysis.py), a terminal, and
[the effect-size figure](../wp2/figures/fig4_red_cohens_d_ci.png) open.

| Time | Action | English speaking cue |
| --- | --- | --- |
| 0:00–0:25 | Show `demo.py` in the editor and point to the call to `mean_and_d`. | “I load the deduplicated red wines and compare alcohol between the low and high quality tiers.” |
| 0:25–0:55 | Run `python -m presentation.demo`. | “The code recomputes Cohen’s d from the CSV and checks it against the saved table. We get minus 1.960, using low minus high.” |
| 0:55–1:35 | Switch to the effect-size figure and point to the alcohol marker. | “The saved 95 percent BCa interval is minus 2.218 to minus 1.694. It was computed in advance with ten thousand resamples.” |
| 1:35–2:00 | Explain the result and hand over to Q&A. | “The higher-score tier had higher alcohol in this sample. This comparison describes an association.” |

Expected output includes `1,359` red wines, `640` low-tier wines, `184`
high-tier wines, and `PASS`. Keep the figure and
[result table](../wp2/tables/red_pairwise_effects.csv) available locally.
The demo uses the included cleaned CSV and works offline after setup. The full
WP2 workflow and tests are documented in the [WP2 README](../wp2/README.md).
