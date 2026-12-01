"""Export the speaker notes of the deck to a printable markdown script.

    python reports/export_notes.py
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.util import Inches

ROOT = Path(__file__).resolve().parents[1]
PPTX = ROOT / "reports" / "WP4_slides.pptx"
OUT = ROOT / "reports" / "WP4_script.md"


REHEARSAL = """
---

## Rehearsal version — full sentences (do not read this on stage)

About 310 words: 2:00 at a brisk 155 words per minute. Rehearse from this, then
present from the bullet notes above so that it sounds spoken rather than recited.

**0:00 — slide 1.** Acidity looks simple: better wines should be fresher. In this
dataset the total amount of acid has no relationship with the score — rho plus 0.07.
What matters is which acid. Volatile acidity, the acetic note that turns to vinegar,
is the strongest negative acid signal at minus 0.38, and it falls from 0.59 to 0.41
grams per litre between the bottom and the top tier. pH is buffered: it explains only
half of the variation in log acidity, so two wines at pH 3.3 can differ by four grams
per litre of acid. The panel punishes one acid, not acidity.

**0:40 — slide 2.** Sulphur dioxide. Total equals free plus bound in every row, so the
question is where the mass sits. The signal rides on the bound pool: bound SO₂ falls
from 38 to 21 milligrams per litre across tiers, while free barely moves, 17 to 14.
The active form is molecular SO₂ — free over one plus ten to the pH minus 1.81. At
pH 3.0 six per cent of free SO₂ is active; at pH 3.6, under two. Holding 0.8 takes 13
milligrams per litre at pH 3.0 but 50 at pH 3.6. The median wine sits at 0.39, and that
dose is almost the same in every tier while the total load is not — a record of how
much protection the wine needed.

**1:20 — slide 3.** Strength and sweetness. Higher-tier wines average 11.5 per cent
alcohol against 9.9, and lower density, 0.9960 against 0.9971. Not a paradox: ethanol
is lighter than water. Alcohol contributes minus 12.7 to that gap, the extra fixed
acidity plus 4.8, sugar plus 0.7. Residual sugar is flat — medians 2.2, 2.2, 2.3 — and
its correlation with the score is plus 0.03. Sweetness buys density and nothing else.
The better red here is dry, low in volatile acidity and stronger: balance, not excess.
"""


def main() -> None:
    prs = Presentation(PPTX)
    lines = [
        "# WP4 speaker notes — 2 minutes, three slides",
        "",
        "Target: **1:55 ± 5 s** at about 150 words per minute. The notes below are",
        "the same text that sits in the PowerPoint notes pane: key points and timings,",
        "not a script to read out (the rubric deducts 40% for reading).",
        "",
        "| Slide | Window | Job |",
        "|---|---|---|",
        "| 1 Acidity | 0:00–0:40 | the amount is irrelevant, the composition is not |",
        "| 2 Sulphur | 0:40–1:20 | the signal is in the bound pool, not the active dose |",
        "| 3 Trade-offs | 1:20–2:00 | stronger wines are lighter; sugar buys nothing |",
        "",
    ]
    for index, slide in enumerate(prs.slides, start=1):
        title = ""
        for shape in slide.shapes:
            if not shape.has_text_frame or not shape.text_frame.text.strip():
                continue
            if shape.top is None or shape.top > Inches(2.0):
                continue
            sizes = [run.font.size.pt for para in shape.text_frame.paragraphs
                     for run in para.runs if run.font.size is not None]
            if sizes and max(sizes) >= 20:
                title = shape.text_frame.text.strip().replace("\n", " ")
                break
        notes = ""
        if slide.has_notes_slide:
            notes = slide.notes_slide.notes_text_frame.text.strip()
        lines += [f"## Slide {index} — {title}", "", notes or "_(no notes)_", ""]

    lines.append(REHEARSAL)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"notes exported to {OUT}")

if __name__ == "__main__":
    main()
