# Q&A cards — WP4 (acidity, sulphur, trade-offs)

Eight questions that follow naturally from the three slides. The English lines are
what to say; the 中文 line is a memory jog, not for the audience.

---

### 1. "Isn't the acidity effect just alcohol in disguise?"

**Say:** No. I re-estimated every acid coefficient at a fixed alcohol level with a
rank-residual partial correlation. Volatile acidity keeps ρ = −0.31, the volatile
share −0.30, and total acidity only rises to +0.12 — still an order of magnitude
weaker. So the acid story survives controlling for alcohol, and the volatile part
survives best.

*中文提示：偏相关 −0.31 / −0.30 / +0.12，酒精不解释挥发酸。*

---

### 2. "Why is your molecular SO₂ different from the data dictionary?"

**Say:** The dictionary prints the exponent as 1.81 − pH; that is a sign error, and it
would make molecular SO₂ rise with pH, which is the opposite of the chemistry. The
correct form is free / (1 + 10^(pH − 1.81)), with pKa 1.81. I have given member 1 the
three-line fix. With the correct form, only 6% of free SO₂ is active at pH 3.0 and
1.3% at pH 3.7.

*中文提示：指数符号反了；改法在 docs/MOLECULAR_SO2.md。*

---

### 3. "So should a winemaker add less SO₂ to score better?"

**Say:** The data cannot answer that, and I would not put it that way. What we see is
that higher-rated wines carry less total SO₂ and a smaller bound share, while the
active molecular dose is similar across tiers. The likely reading is reverse
causation: fragile wines need more protection. It is an association between the
score and the size of the bound pool, not an experiment.

*中文提示：反向因果——难伺候的酒才多加 SO₂。*

---

### 4. "Why is density *lower* in better wines? Isn't more body heavier?"

**Say:** Ethanol is lighter than water, so alcohol pulls density down; sugar and acids
pull it up. Fitting density on the composition explains about three quarters of it.
Decomposing the tier gap: alcohol −12.7, fixed acidity +4.8, volatile acidity −1.8,
sugar +0.7, in units of 10⁻⁴ g/cm³, against an observed −10.4. The better wine is
lighter because 1.6 %vol more ethanol outweighs the extra acid.

*中文提示：−12.7 / +4.8 / −1.8 / +0.7，合计 −9.0，观测 −10.4。*

---

### 5. "Is 'sweeter is better' true then?"

**Say:** No. The dataset is dry reds — median 2.2 g/L, and only 7.8% of wines exceed
4 g/L. Residual sugar has no association with the score (ρ = +0.03, interval −0.02 to
+0.08), and its distribution is almost identical across tiers. What sugar does do is
raise density (+0.42). Perceived sweetness in a top red would come from ethanol,
glycerol and polyphenols, none of which is measured here.

*中文提示：糖只买密度，不买分数；甘油没测。*

---

### 6. "How robust are these numbers to the 240 duplicates?"

**Say:** Every coefficient is recomputed on the de-duplicated 1,359 rows. The largest
change is 0.01 — for example volatile acidity −0.381 raw against −0.387 de-duplicated,
alcohol +0.479 against +0.488. The duplicates are exact rows, 207 of them at grades 5
and 6, so they shift the tier weights slightly and nothing else. The full comparison is
in `tables/chem_robustness.csv`.

*中文提示：|Δρ| ≤ 0.01，表在 tables/chem_robustness.csv。*

---

### 7. "Why Spearman, and why not just report p-values?"

**Say:** Residual sugar and SO₂ are strongly right-skewed and contain a few extreme
bottles, so a rank correlation describes the typical wine rather than being driven by
those rows. And p-values alone say nothing about size: with n = 1,599 almost anything
is significant, so we report the coefficient, a 95% BCa bootstrap interval and the
sample size together.

*中文提示：右偏 + 大样本，p 值没用，要看 ρ 与 CI。*

---

### 8. "Your section says nothing is causal — then why present it?"

**Say:** Because the pattern is chemically coherent and it tells a winemaker where to
look. The acid that hurts is the one that spoils — acetic acid, with citric acid
anti-correlated at −0.61 because the same lactic bacteria consume citric and release
acetic. The acid that helps is the structural one. That is a testable mechanism, not a
causal claim, and it points to the one variable — volatile acidity — that behaves like
a defect marker in this dataset.

*中文提示：机制自洽 + 可检验，别说 cause。*
