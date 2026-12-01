# WP4 speaker notes — 2 minutes, three slides

Target: **1:55 ± 5 s** at about 150 words per minute. The notes below are
the same text that sits in the PowerPoint notes pane: key points and timings,
not a script to read out (the rubric deducts 40% for reading).

| Slide | Window | Job |
|---|---|---|
| 1 Acidity | 0:00–0:40 | the amount is irrelevant, the composition is not |
| 2 Sulphur | 0:40–1:20 | the signal is in the bound pool, not the active dose |
| 3 Trade-offs | 1:20–2:00 | stronger wines are lighter; sugar buys nothing |

## Slide 1 — It is which acid that is penalised, not how much acid there is

TIMING 0:00-0:40
Hook: if more acid were better, total acidity would track the score. It does not:
rho = +0.07 (95% CI +0.02 to +0.12).
The composite hides opposite movements: fixed +0.11, citric +0.21, volatile -0.38.
The volatile share alone is -0.34, so the composition carries the signal.
Tiers: volatile 0.59 -> 0.41 g/L (d = -1.08); fixed 8.14 -> 8.85 g/L.
Chemistry: acetic acid is the vinegar note and the marker of spoilage or a stuck ferment.
Citric and volatile anti-correlate at -0.61: lactic bacteria consume citric and release
acetic, so citric should not be read as a cause of quality.
pH is buffered: R2 = 0.48 against log acidity; at pH 3.2-3.4 total acidity spans 7-11 g/L,
so pH is strength, not amount. Raw pH rho = -0.04.
Land it: the panel punishes one acid, not acidity.

## Slide 2 — Sulphur dioxide records preservation, not style

TIMING 0:40-1:20
Identity: total = free + bound in every row; bound is 14-98% of total, mean 62%.
Signal: bound -0.23 and total -0.20; free only -0.06; free share +0.23.
Tiers: total 55 -> 41 -> 35 mg/L, bound 38 -> 21, free 17 -> 14 (d = -0.24),
bound share 66% -> 57%.
Reading: the higher-SO2 wines are the ones that needed protecting, not a style choice.
Active dose: molecular = free / (1 + 10^(pH - 1.81)); 6.1% active at pH 3.0,
1.3% at pH 3.7. Holding 0.8 mg/L needs 13 mg/L free at pH 3.0 but 50 at pH 3.6.
Median wine holds 0.39 mg/L; 18% exceed the target; shares similar across tiers.
Substitution: total SO2 59 -> 37 mg/L from lowest to highest alcohol quartile,
free flat (rho -0.08): ethanol does part of the preserving job.

## Slide 3 — What sweetness buys: density, and nothing else

TIMING 1:20-2:00
Answer to Q5: stronger wines are not heavier. Alcohol 9.93 -> 11.52 %vol (d = 1.95),
density 0.9971 -> 0.9960.
Ethanol is lighter than water; sugar and acids are heavier. Composition fit R2 = 0.75.
Gap decomposition (-10.4e-4 g/cm3): alcohol -12.7, fixed acid +4.8, volatile -1.8,
sugar +0.7, unexplained -1.4.
Sugar: medians 2.2 / 2.2 / 2.3 g/L; only 7.8% above 4 g/L; rho with score +0.03.
It does buy density (+0.42) and arrives with a little more acid and SO2.
Q&A caution: the density residual called extract is +0.09 without acids in the fit and
+0.01 with them - do not build an argument on it.
Close: balance, not excess - low volatile acidity, dry, higher alcohol.

## Slide 4 — Every number, with its interval and sample size

Do not present this slide. It is here for Q&A: each row is a quantity quoted in
section 3.3 and in tables/chem.csv.
Robustness: every raw-versus-deduplicated rho differs by at most 0.01.
Formula question: molecular SO2 = free / (1 + 10^(pH - 1.81)); note that the v1.0
data dictionary prints the exponent as 1.81 - pH, which is a sign error being fixed
before the data freeze.
Causality question: observational, association only, no winemaking variables.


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
