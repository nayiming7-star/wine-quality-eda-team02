# AI1003 Team 02 — final presentation

Use [Team02_Classroom_Presentation.pptx](Team02_Classroom_Presentation.pptx) for
the 10 December classroom presentation. It combines WP1–WP4 across 14 slides.
The two-minute live code demo is in [DEMO.md](DEMO.md) and [demo.py](demo.py).

The [complete script](Team02_Final_Presentation_Script.docx) includes updated slide references, speaker transitions and pointing cues. The recorded demo is available as an [MP4](Team02_Demo_Denoised.mp4) with [English subtitles](Team02_Demo_Denoised.srt). It lasts approximately 86 seconds and uses 那益铭's denoised original narration.

## Presenter order

| Slides | Section | Speaker |
|---|---|---|
| 1–2 | Project question and workflow | 那益铭 |
| 3–5 | Duplicate rule, four-record test, workflow and cleaning results | 景琛哲 |
| 6–7 | Score distribution and quality-tier effects | 蔡永开 |
| 8–9 | Correlations and fixed alcohol comparison | 罗景瑞 |
| 10–12 | Acidity, SO₂ and density trade-offs | 王樽镒 |
| 13–14 | Team synthesis and live demo | 那益铭 |

Each of the five members speaks during the 10-minute English presentation.
Allow two minutes for the live demo and three minutes for Q&A.

## Data scope

WP2 and WP3 use 1,359 deduplicated red wines. WP4 reports a 1,599-row raw-red-wine primary analysis and provides a deduplicated robustness check. State each work package's sample size when presenting. WP2's white-wine profiles are a separate descriptive reference.

WP1 includes the original four-row teaching example and the integrated
[`clean_wine.py`](../wp1/clean_wine.py) workflow for the two UCI source files.
The three cleaning slides follow Jing's [original presentation](../wp1/清洗部分_PPT3_EN.pptx). Diagrams and example tables explain the implementation in the classroom deck. Program code is shown during the demo, as specified in the course presentation requirements.

## Rehearsal checklist

1. Open the PPTX in PowerPoint and check title wrapping, chart legibility and slide order.
2. Run `python -m presentation.demo` from the repository root on the classroom laptop.
3. Confirm member names, speaking order and contribution percentages in the final report.
4. Rehearse the 10-minute talk and transitions between work packages.
5. Keep the code demonstration to 2 minutes, followed by 3 minutes of Q&A.

The source charts are PNG exports from the work-package packages. Slide titles, explanations and footnotes are editable PowerPoint text.
