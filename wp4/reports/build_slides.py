"""Build the WP4 slide block (3 content slides + 1 backup) with speaker notes.

    python reports/build_slides.py

Requires python-pptx and Pillow.  Colours and typography follow the team style
sheet: Okabe-Ito palette, one conclusion per slide, no code, and speaker notes
that hold key points and timings rather than a script to read aloud.
"""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures" / "slides"
OUT = ROOT / "reports" / "WP4_slides.pptx"

M = json.loads((ROOT / "reports" / "metrics.json").read_text(encoding="utf-8"))
A, S, T = M["acidity"], M["so2"], M["tradeoff"]

NAVY = RGBColor(0x1F, 0x2A, 0x44)
PRIMARY = RGBColor(0x00, 0x72, 0xB2)
GREY = RGBColor(0x6B, 0x72, 0x80)
LIGHT = RGBColor(0xF2, 0xF5, 0xF9)
RULE = RGBColor(0xE2, 0xE8, 0xF0)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Calibri"

W, H = 13.333, 7.5
IMG_TOP = 2.02
IMG_H = 3.56
CAP_TOP = 5.66
BAND_TOP = 6.20
TOTAL = 4


def minus(text: str) -> str:
    return text.replace("-", "\u2212")


def textbox(slide, left, top, width, height, text, size, bold=False, color=NAVY,
            align=PP_ALIGN.LEFT, spacing=1.0, anchor=MSO_ANCHOR.TOP, italic=False):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = 0
    frame.margin_top = frame.margin_bottom = 0
    frame.vertical_anchor = anchor
    for i, line in enumerate(text.split("\n")):
        para = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        para.alignment = align
        para.line_spacing = spacing
        run = para.add_run()
        run.text = line
        run.font.name = FONT
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = color
    return box


def rectangle(slide, left, top, width, height, color, line=False):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top),
                                   Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    if line:
        shape.line.color.rgb = RULE
        shape.line.width = Pt(0.75)
    else:
        shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


def picture_fit(slide, path: Path, left: float, max_h: float = IMG_H, top: float = IMG_TOP):
    """Place a picture at a fixed height, width following its true aspect ratio."""
    with Image.open(path) as im:
        width_px, height_px = im.size
    width = max_h * width_px / height_px
    slide.shapes.add_picture(str(path), Inches(left), Inches(top), width=Inches(width))
    return left + width


def new_slide(prs, kicker, title, number, notes=""):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    rectangle(slide, 0, 0, W, 0.12, PRIMARY)
    textbox(slide, 0.62, 0.38, 9.5, 0.3, kicker.upper(), 10.5, bold=True, color=PRIMARY)
    textbox(slide, 0.62, 0.74, 12.1, 1.12, title, 27, bold=True, color=NAVY, spacing=0.95)
    rectangle(slide, 0.62, 1.92, 12.1, 0.014, RULE)

    textbox(slide, 0.62, 7.02, 9.0, 0.28,
            "AI1003 2026 Fall  \u00b7  Team 2  \u00b7  Acidity, sulphur and trade-offs", 9, color=GREY)
    textbox(slide, 11.9, 7.02, 0.85, 0.28, f"{number}/{TOTAL}", 9, color=GREY, align=PP_ALIGN.RIGHT)
    if notes:
        slide.notes_slide.notes_text_frame.text = notes
    return slide


def takeaway(slide, text):
    rectangle(slide, 0, BAND_TOP, W, 0.62, LIGHT)
    textbox(slide, 0.62, BAND_TOP + 0.11, 12.1, 0.42, text, 15, bold=True, color=NAVY)


def caption(slide, left, text, width=6.0):
    textbox(slide, left, CAP_TOP, width, 0.3, text, 9, color=GREY)


def stat_card(slide, left, top, width, height, big, label, footnote):
    rectangle(slide, left, top, width, height, LIGHT)
    rectangle(slide, left, top, 0.055, height, PRIMARY)
    textbox(slide, left + 0.22, top + 0.18, width - 0.4, 0.75, big, 40, bold=True, color=PRIMARY)
    textbox(slide, left + 0.22, top + 1.02, width - 0.4, 1.05, label, 11.5, bold=True, color=NAVY)
    textbox(slide, left + 0.22, top + height - 1.28, width - 0.4, 1.1, footnote, 8.5, color=GREY)


def main() -> None:
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)

    # ---- slide 1: acidity ---------------------------------------------
    s1 = new_slide(
        prs,
        "3.3  Acidity, sulphur and trade-offs",
        "It is which acid that is penalised,\nnot how much acid there is",
        1,
        notes=(
            "TIMING 0:00-0:40\n"
            "Hook: if more acid were better, total acidity would track the score. It does not:\n"
            "rho = +0.07 (95% CI +0.02 to +0.12).\n"
            "The composite hides opposite movements: fixed +0.11, citric +0.21, volatile -0.38.\n"
            "The volatile share alone is -0.34, so the composition carries the signal.\n"
            "Tiers: volatile 0.59 -> 0.41 g/L (d = -1.08); fixed 8.14 -> 8.85 g/L.\n"
            "Chemistry: acetic acid is the vinegar note and the marker of spoilage or a stuck ferment.\n"
            "Citric and volatile anti-correlate at -0.61: lactic bacteria consume citric and release\n"
            "acetic, so citric should not be read as a cause of quality.\n"
            "pH is buffered: R2 = 0.48 against log acidity; at pH 3.2-3.4 total acidity spans 7-11 g/L,\n"
            "so pH is strength, not amount. Raw pH rho = -0.04.\n"
            "Land it: the panel punishes one acid, not acidity."
        ),
    )
    picture_fit(s1, FIG / "slide_acidity_bars.png", 0.55)
    picture_fit(s1, FIG / "slide_acid_plane.png", 7.30)
    caption(s1, 0.55, "n = 1,599 red wines; error bars 95% BCa CI", 6.3)
    caption(s1, 7.30, "Share scoring 7+ by acid quintile bins", 4.9)
    takeaway(s1, "Total acidity \u03c1 = +0.07, volatile acidity \u03c1 = \u22120.38 \u2014 one acid is penalised, not the amount")

    # ---- slide 2: sulphur ---------------------------------------------
    s2 = new_slide(
        prs,
        "3.3  Acidity, sulphur and trade-offs",
        "Sulphur dioxide records preservation,\nnot style",
        2,
        notes=(
            "TIMING 0:40-1:20\n"
            "Identity: total = free + bound in every row; bound is 14-98% of total, mean 62%.\n"
            "Signal: bound -0.23 and total -0.20; free only -0.06; free share +0.23.\n"
            "Tiers: total 55 -> 41 -> 35 mg/L, bound 38 -> 21, free 17 -> 14 (d = -0.24),\n"
            "bound share 66% -> 57%.\n"
            "Reading: the higher-SO2 wines are the ones that needed protecting, not a style choice.\n"
            "Active dose: molecular = free / (1 + 10^(pH - 1.81)); 6.1% active at pH 3.0,\n"
            "1.3% at pH 3.7. Holding 0.8 mg/L needs 13 mg/L free at pH 3.0 but 50 at pH 3.6.\n"
            "Median wine holds 0.39 mg/L; 18% exceed the target; shares similar across tiers.\n"
            "Substitution: total SO2 59 -> 37 mg/L from lowest to highest alcohol quartile,\n"
            "free flat (rho -0.08): ethanol does part of the preserving job."
        ),
    )
    picture_fit(s2, FIG / "slide_so2_composition.png", 0.62)
    picture_fit(s2, FIG / "slide_so2_molecular.png", 5.62)
    stat_card(
        s2, 10.70, 2.18, 1.95, 3.35,
        "5\u00d7",
        "more active SO\u2082 at pH 3.0 than at pH 3.7",
        "13 vs 50 mg/L free SO\u2082 needed to reach 0.8 mg/L molecular",
    )
    caption(s2, 0.62, "Mean SO\u2082 by score tier (mg/L)", 4.7)
    caption(s2, 5.62, "Molecular SO\u2082 = free / (1 + 10^(pH\u22121.81))", 4.9)
    takeaway(s2, "Bound SO\u2082 falls 38 \u2192 21 mg/L across tiers; the active dose barely moves (0.54 \u2192 0.46)")

    # ---- slide 3: trade-offs -------------------------------------------
    s3 = new_slide(
        prs,
        "3.3  Acidity, sulphur and trade-offs",
        "What sweetness buys: density,\nand nothing else",
        3,
        notes=(
            "TIMING 1:20-2:00\n"
            "Answer to Q5: stronger wines are not heavier. Alcohol 9.93 -> 11.52 %vol (d = 1.95),\n"
            "density 0.9971 -> 0.9960.\n"
            "Ethanol is lighter than water; sugar and acids are heavier. Composition fit R2 = 0.75.\n"
            "Gap decomposition (-10.4e-4 g/cm3): alcohol -12.7, fixed acid +4.8, volatile -1.8,\n"
            "sugar +0.7, unexplained -1.4.\n"
            "Sugar: medians 2.2 / 2.2 / 2.3 g/L; only 7.8% above 4 g/L; rho with score +0.03.\n"
            "It does buy density (+0.42) and arrives with a little more acid and SO2.\n"
            "Q&A caution: the density residual called extract is +0.09 without acids in the fit and\n"
            "+0.01 with them - do not build an argument on it.\n"
            "Close: balance, not excess - low volatile acidity, dry, higher alcohol."
        ),
    )
    picture_fit(s3, FIG / "slide_tradeoff.png", 0.55)
    picture_fit(s3, FIG / "slide_density_decomp.png", 6.78)
    caption(s3, 0.55, "Density vs alcohol, shaded by residual sugar", 6.1)
    caption(s3, 6.78, "Contribution to the tier gap (\u00d710\u207b\u2074 g/cm\u00b3)", 4.6)
    takeaway(s3, "Alcohol \u221212.7, acids +4.8, sugar +0.7: the better bottle is lighter, and sugar adds no score")

    # ---- backup slide --------------------------------------------------
    s4 = new_slide(
        prs,
        "Backup  \u00b7  numbers behind the three slides",
        "Every number, with its interval and sample size",
        4,
        notes=(
            "Do not present this slide. It is here for Q&A: each row is a quantity quoted in\n"
            "section 3.3 and in tables/chem.csv.\n"
            "Robustness: every raw-versus-deduplicated rho differs by at most 0.01.\n"
            "Formula question: molecular SO2 = free / (1 + 10^(pH - 1.81)); note that the v1.0\n"
            "data dictionary prints the exponent as 1.81 - pH, which is a sign error being fixed\n"
            "before the data freeze.\n"
            "Causality question: observational, association only, no winemaking variables."
        ),
    )

    def cell(block: dict) -> str:
        return minus(f"{block['rho']:+.2f} [{block['ci_low']:+.2f}, {block['ci_high']:+.2f}]")

    rows = [
        ("Quantity", "\u03c1 (95% BCa CI)", "n"),
        ("Total acidity vs score", cell(A["rho"]["total_acidity"]), "1,599"),
        ("Volatile acidity vs score", cell(A["rho"]["volatile_acidity"]), "1,599"),
        ("Volatile share vs score", cell(A["rho"]["va_share"]), "1,599"),
        ("Fixed acidity vs score", cell(A["rho"]["fixed_acidity"]), "1,599"),
        ("pH vs score", cell(A["rho"]["pH"]), "1,599"),
        ("Bound SO\u2082 vs score", cell(S["rho"]["bound_SO2"]), "1,599"),
        ("Molecular SO\u2082 vs score", cell(S["rho"]["molecular_SO2"]), "1,599"),
        ("Residual sugar vs score", cell(T["rho"]["residual_sugar"]), "1,599"),
        ("Alcohol vs score", cell(T["rho"]["alcohol"]), "1,599"),
    ]
    shape = s4.shapes.add_table(len(rows), 3, Inches(0.62), Inches(2.14), Inches(12.1), Inches(3.95))
    table = shape.table
    table.columns[0].width = Inches(5.7)
    table.columns[1].width = Inches(4.9)
    table.columns[2].width = Inches(1.5)
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            cell_obj = table.cell(i, j)
            cell_obj.text = ""
            frame = cell_obj.text_frame
            frame.margin_left = Inches(0.09)
            frame.margin_top = Inches(0.01)
            frame.margin_bottom = Inches(0.01)
            run = frame.paragraphs[0].add_run()
            run.text = value
            run.font.name = FONT
            run.font.size = Pt(11.5 if i == 0 else 11)
            run.font.bold = i == 0
            run.font.color.rgb = WHITE if i == 0 else NAVY
            cell_obj.fill.solid()
            cell_obj.fill.fore_color.rgb = PRIMARY if i == 0 else (LIGHT if i % 2 else WHITE)

    textbox(s4, 0.62, 6.28, 12.1, 0.5,
            "Full table: tables/chem.csv.  Spearman rho; BCa bootstrap, 10,000 resamples, seed 42; "
            "main analysis on the raw set, robustness on the de-duplicated set (n = 1,359).",
            9.5, color=GREY)

    prs.save(OUT)
    print(f"slides written to {OUT}")


if __name__ == "__main__":
    main()
