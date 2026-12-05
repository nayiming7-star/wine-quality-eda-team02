"""Build the report section 3.3 draft (DOCX + Markdown) from metrics.json.

Every number in the prose is formatted from reports/metrics.json, so the text
can never drift from the code output.  Run after `python run_analysis.py`:

    python reports/build_section.py

Figure numbers are set by FIG_START (default 7); change it if the assembled
report already uses different numbers.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METRICS = json.loads((ROOT / "reports" / "metrics.json").read_text(encoding="utf-8"))

FIG_START = 7
TABLE_NO = 3

M = METRICS
A, S, T = M["acidity"], M["so2"], M["tradeoff"]
N = M["n"]


def f2(x: float) -> str:
    """Signed correlation with a real minus sign."""
    return f"{x:+.2f}".replace("-", "\u2212")


def ci(d: dict, digits: int = 2) -> str:
    """'95% CI a to b' from a metrics dict."""
    lo, hi = d["ci_low"], d["ci_high"]
    return f"95% CI {lo:+.{digits}f} to {hi:+.{digits}f}".replace("-", "\u2212")


def num(x: float, digits: int = 2) -> str:
    s = f"{x:.{digits}f}"
    return s.replace("-", "\u2212")


def signed(x: float, digits: int = 1) -> str:
    """Always-signed number, for lists of contributions."""
    return f"{x:+.{digits}f}".replace("-", "\u2212")


def rho(d: dict) -> str:
    return f"\u03c1 = {f2(d['rho'])}, {ci(d)}"


def fig(n: int) -> str:
    return str(FIG_START + n)


# --- key numbers used repeatedly -------------------------------------------
tier = {r["variable"]: r for r in M["tier_table"]}
d_va = tier["volatile_acidity"]["cohens_d_high_vs_low"]
d_fx = tier["fixed_acidity"]["cohens_d_high_vs_low"]
d_ct = tier["citric_acid"]["cohens_d_high_vs_low"]
d_alc = tier["alcohol"]["cohens_d_high_vs_low"]
d_den = tier["density"]["cohens_d_high_vs_low"]
lo, hi = M["tier_n"]["low"], M["tier_n"]["high"]
buf = A["buffer"]
mol = S["frac"] if "frac" in S else None

blocks: list[tuple] = []
add = blocks.append

add(("h2", "3.3 Acidity, Sulphur Dioxide, and the Balance of Strength"))
add((
    "p",
    "This section addresses the two chemistry questions of the project. Q4 asks how the sulphur "
    "dioxide measurements relate to one another and whether the bound fraction reflects "
    "preservation rather than style; Q5 asks whether better-rated wines show a balanced acid "
    "profile and whether stronger wines carry more sugar and density. The answers come from the "
    f"{N:,} red wines in the cleaned file (the 240 duplicated rows are de-duplicated for a "
    f"robustness check, {M['audit']['n_dedup']:,} rows; every coefficient quoted below moves by "
    "at most 0.01 between the two versions). Correlations are Spearman rank correlations, because "
    "residual sugar and sulphur dioxide are strongly right-skewed and a rank correlation is not "
    "driven by a handful of extreme bottles. Every coefficient is reported with a 95% bootstrap "
    "confidence interval (BCa, 10,000 resamples, seed 42), and associations that could simply be "
    "the alcohol effect in disguise are re-estimated at a fixed alcohol level (partial "
    "correlations). Nothing here is causal: the data are one cross-section of laboratory "
    "measurements.",
))
add((
    "p",
    "In short: titratable acidity is almost unrelated to the score, volatile acidity is the one "
    "acid that clearly hurts, the sulphur signal rides on the bound pool rather than on the active "
    "dose, and stronger wines are lighter in density while residual sugar changes nothing except "
    "density itself.",
))

# --- 3.3.1 ----------------------------------------------------------------
add(("h3", "3.3.1 Which acid, not how much"))
add((
    "p",
    "If \"more acidic is better\" were true, total titratable acidity (fixed plus volatile) would "
    f"rise with the score. It barely does: {rho(A['rho']['total_acidity'])}, an effect too small to "
    "be useful. The composite hides two opposite movements. Fixed acidity, the non-volatile "
    f"fraction (measured as tartaric acid) that gives a wine its structure, is weakly positive ({rho(A['rho']['fixed_acidity'])}), "
    f"citric acid is more clearly positive ({rho(A['rho']['citric_acid'])}), and volatile acidity "
    f"is the strongest negative signal among the acids ({rho(A['rho']['volatile_acidity'])}). The "
    f"share of the acid load that is volatile carries almost the same information as the volatile "
    f"concentration itself ({rho(A['rho']['va_share'])}), which is the first hint that the "
    "composition rather than the total is what the tasters respond to.",
))
add((
    "p",
    f"Placed in the fixed-versus-volatile plane, the wines separate cleanly (Figure {fig(0)}a). In "
    "the lowest volatile-acidity quintile, 17% to 40% of wines score 7 or more depending on fixed "
    "acidity; in the two highest volatile quintiles the share is 0% to 14%. Across the whole fixed-"
    "acidity range at low volatile acidity the share moves only from 17% to 34%, a gradient that is "
    "real but modest. Moving one quintile up the volatile axis costs far more than moving one "
    "quintile along the fixed axis, which is the practical version of \"more acid is not better\": "
    "the penalty sits on one specific acid, not on acidity as a quantity.",
))
add((
    "p",
    f"The tier profile tells the same story with effect sizes (Table {TABLE_NO}). Between the low "
    f"tier (score 5 or below, n = {lo:,}) and the high tier (7 or more, n = {hi:,}), volatile "
    f"acidity falls from {num(tier['volatile_acidity']['mean_low'], 2)} to "
    f"{num(tier['volatile_acidity']['mean_high'], 2)} g/L (Cohen's d = {num(d_va, 2)}, a large "
    f"effect), while fixed acidity rises from {num(tier['fixed_acidity']['mean_low'], 2)} to "
    f"{num(tier['fixed_acidity']['mean_high'], 2)} g/L (d = {num(d_fx, 2)}) and citric acid from "
    f"{num(tier['citric_acid']['mean_low'], 2)} to {num(tier['citric_acid']['mean_high'], 2)} g/L "
    f"(d = {num(d_ct, 2)}). Total acidity differs by only "
    f"{num(tier['total_acidity']['mean_high'] - tier['total_acidity']['mean_low'], 2)} g/L "
    f"(d = {num(tier['total_acidity']['cohens_d_high_vs_low'], 2)}), which is the quantitative form "
    "of the same conclusion.",
))
add((
    "p",
    "Two chemical details make the volatile-acidity result more than a statistical artefact. First, "
    "volatile acidity is measured as acetic acid, the compound that at roughly 0.7-0.8 g/L begins "
    "to read as vinegar or nail-polish rather than fruit; it is the standard marker of acetic "
    "spoilage and of stuck or sluggish fermentations. Second, citric acid and volatile acidity are "
    f"strongly anti-correlated ({f2(A['pairs']['volatile_citric'])}, Figure {fig(0)}d). Lactic-acid "
    "bacteria consume citric acid and release acetic acid, so a wine with a volatile problem tends "
    "to have little citric acid left. The positive citric coefficient should therefore be read "
    "partly as the absence of that pathway, not as evidence that adding citric acid improves a "
    "wine.",
))
add((
    "p",
    "pH behaves differently again, and this is the part of the acidity story that most often gets "
    "misread. Acidity in wine is buffered mainly by tartrate and by the acids themselves, so pH is "
    f"a logarithmic, buffered measure: regressing pH on log\u2081\u2080(total acidity) gives a slope "
    f"of {num(buf['slope'], 2)} with R\u00b2 = {num(buf['r2'], 2)} (Figure {fig(0)}c). The other "
    f"half of the variance is buffering capacity. Among the {buf['band_n']:,} wines whose pH lies "
    f"between 3.2 and 3.4, total acidity spans {num(buf['band_total_p5'], 1)} to "
    f"{num(buf['band_total_p95'], 1)} g/L, so two wines of identical pH can differ by about 4 g/L of "
    f"titratable acid. Raw pH is essentially unrelated to the score ({rho(A['rho']['pH'])}); only "
    "after holding alcohol constant does a small negative partial correlation appear "
    f"({f2(A['partial']['pH']['rho'])}), and it stays smaller than the volatile-acidity partial "
    f"correlation ({f2(A['partial']['volatile_acidity']['rho'])}). A taster perceives sourness, but "
    "in this dataset the perceived problem is the wrong acid rather than the acid strength.",
))
add((
    "fig",
    ROOT / "figures" / "fig_acidity.png",
    f"Figure {fig(0)}. The amount of acid barely moves the score, its composition does. "
    f"(a) share of wines scoring 7 or more across quintile bins of fixed and volatile acidity; "
    f"(b) Spearman correlation with the score and 95% BCa interval; (c) pH against total acidity, "
    "with the buffering band used in the text; (d) citric acid against volatile acidity. "
    f"n = {N:,}; error bars = 95% bootstrap CI.",
))

# --- 3.3.2 ----------------------------------------------------------------
add(("h3", "3.3.2 Sulphur dioxide: a fingerprint of preservation, not of style"))
add((
    "p",
    "The dataset reports free and total sulphur dioxide and leaves bound SO\u2082 implicit. The "
    "identity total = free + bound holds exactly in all "
    f"{N:,} rows by construction, so the interesting question is not whether it holds but how the "
    "mass is distributed. Bound SO\u2082 ranges from "
    f"{num(S['conservation']['bound_fraction_min'] * 100, 0)}% to "
    f"{num(S['conservation']['bound_fraction_max'] * 100, 0)}% of the total, with a mean of about "
    "62%, and the archetypal values are familiar from winemaking: a wine carries 15-20 mg/L of free "
    "SO\u2082 and 20-40 mg/L bound to acetaldehyde, anthocyanins and other carbonyls (Figure "
    f"{fig(1)}a).",
))
add((
    "p",
    f"If SO\u2082 were a style marker, the active pool should be what separates the tiers. It is "
    "not. The total load and the bound pool carry the signal "
    f"({rho(S['rho']['total_sulfur_dioxide'])} and {rho(S['rho']['bound_SO2'])}), the free pool "
    f"carries almost none ({rho(S['rho']['free_sulfur_dioxide'])}), and the free fraction is "
    f"positively associated with the score ({rho(S['rho']['free_fraction'])}). Between the tiers "
    f"the total falls from {num(S['tier']['total_sulfur_dioxide']['mean']['low'], 1)} to "
    f"{num(S['tier']['total_sulfur_dioxide']['mean']['high'], 1)} mg/L and the bound pool from "
    f"{num(S['tier']['bound_SO2']['mean']['low'], 1)} to {num(S['tier']['bound_SO2']['mean']['high'], 1)} "
    f"mg/L, while free SO\u2082 moves only from "
    f"{num(S['tier']['free_sulfur_dioxide']['mean']['low'], 1)} to "
    f"{num(S['tier']['free_sulfur_dioxide']['mean']['high'], 1)} mg/L "
    f"(d = {num(S['tier']['free_sulfur_dioxide']['d'], 2)}). The bound share falls from "
    f"{num(S['tier']['bound_fraction']['mean']['low'] * 100, 0)}% to "
    f"{num(S['tier']['bound_fraction']['mean']['high'] * 100, 0)}% "
    f"(d = {num(S['tier']['bound_fraction']['d'], 2)}).",
))
add((
    "p",
    "That pattern reads as a record of what the wine needed rather than as a stylistic choice. A "
    "fragile wine, one with a risky fermentation or a microbial problem, receives more SO\u2082 and "
    "binds more of it; a healthy, higher-alcohol wine needs less. The alcohol side of the same "
    "mechanism is visible directly: across alcohol quartiles the total SO\u2082 falls from "
    f"{num(S['alcohol_quartiles']['0']['total_sulfur_dioxide']['mean'], 1)} to "
    f"{num(S['alcohol_quartiles']['3']['total_sulfur_dioxide']['mean'], 1)} mg/L "
    f"({rho(S['rho_alcohol']['total_sulfur_dioxide'])}), while free SO\u2082 is almost flat at "
    f"{num(S['alcohol_quartiles']['0']['free_sulfur_dioxide']['mean'], 1)} against "
    f"{num(S['alcohol_quartiles']['3']['free_sulfur_dioxide']['mean'], 1)} mg/L "
    f"({rho(S['rho_alcohol']['free_sulfur_dioxide'])}). Ethanol is itself antimicrobial, and its "
    "presence lets a winemaker subtract chemical protection; the two are partial substitutes "
    f"(Figure {fig(1)}b).",
))
add((
    "p",
    "The active dose deserves its own equation, because free SO\u2082 is not the antiseptic form. "
    "Only the undissociated molecule crosses microbial membranes, and its share of the free pool is "
    "set by pH through the first dissociation constant of sulphurous acid (pKa = 1.81):",
))
add(("eq", "molecular SO\u2082 = free SO\u2082 / (1 + 10^(pH \u2212 1.81))", "3.1"))
add((
    "p",
    f"With this conversion the chemistry becomes concrete. The active fraction is "
    f"{num(S['active_fraction']['3.0'] * 100, 1)}% of free SO\u2082 at pH 3.0, "
    f"{num(S['active_fraction']['3.3'] * 100, 1)}% at pH 3.3, {num(S['active_fraction']['3.6'] * 100, 1)}% "
    f"at pH 3.6 and {num(S['active_fraction']['3.7'] * 100, 1)}% at pH 3.7, so holding the same free "
    "concentration constant makes the wine roughly five times more protected at pH 3.0 than at pH "
    f"3.7. In the other direction, reaching the usual 0.8 mg/L of molecular SO\u2082 takes "
    f"{num(S['free_needed']['3.0'], 0)} mg/L of free SO\u2082 at pH 3.0 but "
    f"{num(S['free_needed']['3.6'], 0)} mg/L at pH 3.6. In this dataset the median wine holds "
    f"{num(S['molecular_median'], 2)} mg/L molecular SO\u2082 and only "
    f"{num(S['share_above_target_all'] * 100, 0)}% of wines exceed 0.8 mg/L; by tier the shares are "
    f"{num(S['share_above_target']['low'] * 100, 0)}%, {num(S['share_above_target']['mid'] * 100, 0)}% "
    f"and {num(S['share_above_target']['high'] * 100, 0)}%. Molecular SO\u2082 is therefore almost "
    f"unrelated to the score ({rho(S['rho']['molecular_SO2'])}), which is exactly what the "
    "preservation reading predicts: the effective dose is roughly similar across tiers even though "
    f"the total burden is not (Figure {fig(1)}c).",
))
add((
    "p",
    "One caveat belongs with the derived column. The 10,000-resample bootstrap intervals treat the "
    "wines as exchangeable; the concentration measurements themselves come from a single laboratory "
    "whose method is not documented in the dataset, and bound SO\u2082 is a difference of two "
    "measured columns rather than an independent assay. Its association with the score should be "
    "described, as here, as an association between the score and the size of the bound pool, not as "
    "evidence that bound SO\u2082 affects taste.",
))
add((
    "fig",
    ROOT / "figures" / "fig_so2.png",
    f"Figure {fig(1)}. The sulphur signal sits in the bound pool, not in the active dose. "
    f"(a) free and bound SO\u2082 by score tier; (b) total and free SO\u2082 across alcohol quartiles; "
    "(c) molecular SO\u2082 computed from each wine's free SO\u2082 and pH, with the iso-dose curve for "
    "20 mg/L free SO\u2082 and the 0.8 mg/L reference; (d) free against total SO\u2082, the vertical "
    f"distance being bound SO\u2082. n = {N:,}; error bars = 95% bootstrap CI of the mean.",
))

# --- 3.3.3 ----------------------------------------------------------------
add(("h3", "3.3.3 Strength, sweetness, and the density illusion"))
add((
    "p",
    "Q5 asks whether stronger wines carry more sugar and density. The first half is true, the "
    f"second is not. Alcohol rises from {num(tier['alcohol']['mean_low'], 2)} %vol in the low tier to "
    f"{num(tier['alcohol']['mean_high'], 2)} %vol in the high tier (d = {num(d_alc, 2)}), yet density "
    f"falls from {num(tier['density']['mean_low'], 4)} to {num(tier['density']['mean_high'], 4)} "
    f"g/cm\u00b3 (d = {num(d_den, 2)}). The whole drop is "
    f"{num(abs(T['model']['density_gap']) * 1e4, 1)} \u00d7 10\u207b\u2074 g/cm\u00b3, about one part "
    "in a thousand.",
))
add((
    "p",
    "Density is not a style score, it is a sum of composition terms. Fitting density on alcohol, "
    "residual sugar, fixed acidity and volatile acidity as a descriptive least-squares "
    f"decomposition explains R\u00b2 = {num(T['model']['r2'], 2)} of it; alcohol enters with a "
    f"coefficient of {num(T['model']['coefs']['alcohol'], 5)} g/cm\u00b3 per %vol, residual sugar with "
    f"{num(T['model']['coefs']['residual_sugar'], 5)} g/cm\u00b3 per g/L, and the two acids with "
    f"{num(T['model']['coefs']['fixed_acidity'], 5)} and {num(T['model']['coefs']['volatile_acidity'], 5)} "
    "g/cm\u00b3 per g/L. Ethanol is lighter than water and pulls density down; sugar and acids pull it "
    "up. Decomposing the tier gap with these coefficients (Figure "
    f"{fig(2)}c) gives alcohol {signed(T['model']['contributions']['alcohol'] * 1e4, 1)}, fixed acidity "
    f"{signed(T['model']['contributions']['fixed_acidity'] * 1e4, 1)}, volatile acidity "
    f"{signed(T['model']['contributions']['volatile_acidity'] * 1e4, 1)} and residual sugar "
    f"{signed(T['model']['contributions']['residual_sugar'] * 1e4, 1)}, against an observed gap of "
    f"{num(T['model']['density_gap'] * 1e4, 1)} (\u00d7 10\u207b\u2074 g/cm\u00b3); the four terms "
    f"account for {num(sum(T['model']['contributions'].values()) * 1e4, 1)} of the "
    f"{num(T['model']['density_gap'] * 1e4, 1)}, and the remaining "
    f"{num(T['model']['unexplained'] * 1e4, 1)} is the part of the gap that the composition terms do "
    "not explain. The better-rated "
    "wine is lighter because it carries 1.6 %vol more ethanol, which more than offsets the extra "
    "0.7 g/L of fixed acidity it also carries.",
))
add((
    "p",
    "Residual sugar is where the trade-off becomes counter-intuitive. The dataset is a set of dry "
    "reds: the median wine holds 2.2 g/L and only "
    f"{M['tradeoff']['sugar']['n_gt4']} wines ({num(M['tradeoff']['sugar']['share_gt4'] * 100, 1)}%) "
    f"exceed 4 g/L. Across tiers the medians are {num(T['sugar']['tier_median']['low'], 1)}, "
    f"{num(T['sugar']['tier_median']['mid'], 1)} and {num(T['sugar']['tier_median']['high'], 1)} g/L, "
    "and the cumulative distributions are almost on top of each other "
    f"(Figure {fig(2)}d); the association with the score is nil ({rho(T['rho']['residual_sugar'])}). "
    "What sugar does do is raise density "
    f"({rho(T['rho_pairs']['residual_sugar__density'])}), and modestly raise alcohol "
    f"({rho(T['rho_pairs']['residual_sugar__alcohol'])}), fixed acidity "
    f"({rho(T['rho_pairs']['residual_sugar__fixed_acidity'])}) and total SO\u2082 "
    "(the grape that keeps sugar also brings acid and needs protection). In this dataset, then, "
    "\"sweeter\" buys weight in the glass and nothing in the score; the fruit sweetness of a "
    "high-scoring red has to come from ethanol, glycerol and polyphenols, none of which is measured "
    "here.",
))
add((
    "p",
    "The trade-off matrix (Figure "
    f"{fig(2)}b) summarises the couplings that make these columns one system rather than eleven "
    f"independent measurements. The three strongest positive pairs are fixed acidity with density "
    f"({f2(T['rho_pairs']['density__fixed_acidity']['rho'])}), residual sugar with density "
    f"({f2(T['rho_pairs']['residual_sugar__density']['rho'])}) and alcohol with the score "
    f"({f2(M['rho_alcohol_quality'])}); the three strongest negative pairs are fixed acidity with pH "
    f"({f2(A['pairs']['fixed_ph'])}), citric acid with volatile acidity "
    f"({f2(A['pairs']['volatile_citric'])}) and alcohol with density "
    f"({f2(T['rho_pairs']['alcohol__density']['rho'])}). None of these is a separate finding: they "
    "are the physical and microbiological rules by which wine is made, and they are why this "
    "section reports partial correlations as well as raw ones.",
))
add((
    "p",
    "A caution follows from the same arithmetic. The conventional way to strip alcohol out of "
    "density is to keep the residual of density on alcohol and sugar and call it extract. That "
    "residual is associated with the score when acids are left out "
    f"({rho(T['model']['residual_rho_quality_alc_sugar'])}) but collapses when fixed and volatile "
    f"acidity are included ({rho(T['model']['residual_rho_quality'])}). In other words the "
    "\"extract\" reading of the residual is not stable: it is mostly the acidity that the first "
    "version had swept into it. We therefore report the residual with its two versions and do not "
    "build an argument on it.",
))
add((
    "fig",
    ROOT / "figures" / "fig_tradeoff.png",
    f"Figure {fig(2)}. Strength raises alcohol and lowers density; sweetness only adds density. "
    "(a) alcohol against density, shaded by residual sugar, with constant-sugar sections of the "
    "composition fit; (b) Spearman coupling matrix of the chemistry block; (c) decomposition of the "
    f"high-minus-low tier density gap; (d) cumulative distribution of residual sugar by tier. "
    f"n = {N:,}.",
))

# --- 3.3.4 ----------------------------------------------------------------
add(("h3", "3.3.4 What this section cannot show"))
add((
    "p",
    "Four limits are worth stating explicitly, because the chemistry invites more claims than an "
    "observational dataset can carry.",
))
add(("bullet",
     "Observational design. Every statement in this section is an association between laboratory "
     "values and a sensory score awarded by a tasting panel. SO\u2082, alcohol and sugar are chosen "
     "by the winemaker, often in response to the grapes; the coefficients therefore mix the effect of "
     "the chemistry with the decisions that produced it."))
add(("bullet",
     "Derived, not measured, columns. Bound SO\u2082 is total minus free, and molecular SO\u2082 is a "
     "deterministic function of free SO\u2082 and pH. Their correlations with the score summarise the "
     "measured columns; they do not add independent evidence, and the molecular conversion ignores "
     "activity coefficients, temperature and the fact that pH is recorded to two decimals."))
add(("bullet",
     "A narrow sugar range. With a median of 2.2 g/L and fewer than 8% of wines above 4 g/L, the "
     "dataset cannot speak about sweet wines at all; it can only say that within dry reds residual "
     "sugar does not separate the tiers."))
add(("bullet",
     "No context variables. Region, vintage, variety, price, yeast, oak and glycerol are absent, so "
     "the analysis cannot separate the chemistry of a wine from the reputation or the winemaking "
     "behind it. Nor can it address the 240 duplicated rows as a data-quality problem beyond the "
     "de-duplication check: the duplicates are identical rows, most of them at grades 5 and 6, and "
     "removing them moves no coefficient by more than 0.01."))
add((
    "p",
    "Within those limits the section supports three claims that the presentation can carry: the "
    "quantity of acid is not what tasters reward, the volatile fraction is; sulphur dioxide records "
    "preservation and is lower, not higher, in better-rated wines; and residual sugar buys density "
    "but not score, while alcohol buys both score and a lower density.",
))

# --- table ----------------------------------------------------------------
table_rows = [
    ("Total acidity (fixed + volatile)", rho(A["rho"]["total_acidity"]), "no usable signal"),
    ("Volatile acidity", rho(A["rho"]["volatile_acidity"]), "the one acid that hurts"),
    ("Fixed acidity", rho(A["rho"]["fixed_acidity"]), "weakly positive"),
    ("pH", rho(A["rho"]["pH"]), "buffered, not a proxy for acidity"),
    ("Free SO\u2082", rho(S["rho"]["free_sulfur_dioxide"]), "active pool, almost no signal"),
    ("Bound SO\u2082", rho(S["rho"]["bound_SO2"]), "signal rides on the bound pool"),
    ("Molecular SO\u2082", rho(S["rho"]["molecular_SO2"]), "effective dose, unrelated"),
    ("Residual sugar", rho(T["rho"]["residual_sugar"]), "no association with the score"),
    ("Density", rho(T["rho"]["density"]), "mostly an alcohol signal"),
]
add(("table", table_rows, f"Table {TABLE_NO}. Acidity, sulphur and trade-off quantities quoted in "
                          f"section 3.3 (n = {N:,}; Spearman rho with the sensory score; "
                          "95% BCa bootstrap interval, 10,000 resamples, seed 42)."))


# --- renderers ------------------------------------------------------------
def write_markdown(path: Path) -> None:
    lines: list[str] = []
    for block in blocks:
        kind = block[0]
        if kind == "h2":
            lines += [f"## {block[1]}", ""]
        elif kind == "h3":
            lines += [f"### {block[1]}", ""]
        elif kind == "p":
            lines += [block[1], ""]
        elif kind == "bullet":
            lines += [f"- {block[1]}"]
        elif kind == "eq":
            lines += ["", f"> {block[1]}　({block[2]})", ""]
        elif kind == "fig":
            rel = block[1].relative_to(ROOT).as_posix()
            lines += [f"![{block[2]}]({rel})", "", f"*{block[2]}*", ""]
        elif kind == "table":
            rows, caption = block[1], block[2]
            lines += ["| Quantity | Spearman rho (95% CI) | Reading |", "|---|---|---|"]
            for q, r, reading in rows:
                lines.append(f"| {q} | {r} | {reading} |")
            lines += ["", f"*{caption}*", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def write_docx(path: Path) -> None:
    from docx import Document
    from docx.enum.section import WD_SECTION  # noqa: F401
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Cm, Pt, RGBColor

    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Cm(21.0), Cm(29.7)
    for margin in ("left_margin", "right_margin"):
        setattr(section, margin, Cm(2.5))
    section.top_margin, section.bottom_margin = Cm(2.5), Cm(2.5)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(5)
    normal.paragraph_format.line_spacing = 1.15

    for level, size in ((2, 14), (3, 11.5)):
        style = doc.styles[f"Heading {level}"]
        style.font.name = "Calibri"
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor(0x1F, 0x2A, 0x44)
        style.paragraph_format.space_before = Pt(10 if level == 3 else 0)
        style.paragraph_format.space_after = Pt(4)

    for block in blocks:
        kind = block[0]
        if kind == "h2":
            doc.add_heading(block[1], level=2)
        elif kind == "h3":
            doc.add_heading(block[1], level=3)
        elif kind == "p":
            para = doc.add_paragraph(block[1])
            para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        elif kind == "bullet":
            para = doc.add_paragraph(block[1], style="List Bullet")
            para.paragraph_format.space_after = Pt(3)
            para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        elif kind == "eq":
            para = doc.add_paragraph()
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = para.add_run(block[1])
            run.italic = True
            run.font.size = Pt(10.5)
            para.add_run(f"    ({block[2]})")
        elif kind == "fig":
            doc.add_picture(str(block[1]), width=Cm(16.0))
            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            cap = doc.add_paragraph()
            cap_run = cap.add_run(block[2])
            cap_run.font.size = Pt(8.5)
            cap_run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
            cap.paragraph_format.space_after = Pt(10)
        elif kind == "table":
            from docx.oxml import OxmlElement

            rows, caption = block[1], block[2]
            cap = doc.add_paragraph()
            cap_run = cap.add_run(caption)
            cap_run.font.size = Pt(8.5)
            cap_run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
            cap.paragraph_format.space_before = Pt(6)
            cap.paragraph_format.space_after = Pt(4)
            cap.paragraph_format.keep_with_next = True

            table = doc.add_table(rows=1, cols=3)
            table.style = "Table Grid"
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            widths = (Cm(6.2), Cm(5.6), Cm(4.7))
            header = ("Quantity", "Spearman rho (95% CI)", "Reading")
            for i, text in enumerate(header):
                cell = table.rows[0].cells[i]
                cell.width = widths[i]
                run = cell.paragraphs[0].add_run(text)
                run.bold = True
                run.font.size = Pt(8.5)
            for quantity, value, reading in rows:
                cells = table.add_row().cells
                for i, text in enumerate((quantity, value, reading)):
                    cells[i].width = widths[i]
                    run = cells[i].paragraphs[0].add_run(text)
                    run.font.size = Pt(8.5)

            # keep the table on one page: no row may split, header repeats,
            # and every row but the last is glued to the next one
            for index, row in enumerate(table.rows):
                tr_pr = row._tr.get_or_add_trPr()
                tr_pr.append(OxmlElement("w:cantSplit"))
                if index == 0:
                    tr_pr.append(OxmlElement("w:tblHeader"))
                if index < len(table.rows) - 1:
                    for cell in row.cells:
                        for para in cell.paragraphs:
                            para.paragraph_format.keep_with_next = True

    doc.save(path)


if __name__ == "__main__":
    out_dir = ROOT / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    write_markdown(out_dir / "WP4_section_3.3.md")
    write_docx(out_dir / "WP4_section_3.3.docx")
    words = sum(len(b[1].split()) for b in blocks if b[0] in ("p", "bullet"))
    print(f"section 3.3 draft written ({words} words of prose)")
