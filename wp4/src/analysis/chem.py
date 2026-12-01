"""WP4 - acidity, sulphur chemistry and trade-offs (report section 3.3).

Run from the repository root:

    python run_analysis.py

Outputs
-------
figures/fig_acidity.png        acidity system: acid plane, rank correlations, buffering, citric-volatile
figures/fig_so2.png            sulphur chemistry: free vs bound, alcohol substitution, molecular SO2, conservation
figures/fig_tradeoff.png       alcohol-sugar-density trade-off, coupling matrix, density decomposition, sugar ECDF
figures/slides/*.png           single-panel versions used in the deck
tables/chem.csv                master table of every quantity quoted in section 3.3
tables/chem_by_tier.csv        tier profile of the chemistry block
tables/chem_robustness.csv     raw vs de-duplicated rho (the |drho| <= 0.02 check)
tables/density_model.csv       density decomposition coefficients
reports/metrics.json           machine-readable numbers consumed by the report/slide builders

The analysis is descriptive throughout: no predictive model, no classifier, no
train/test split.  Spearman rho is primary, and every association carries a 95%
BCa bootstrap interval.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:  # allow running as a plain script
    sys.path.insert(0, str(ROOT / "src"))

from analysis.stats_utils import cliffs_delta, cohens_d, holm, partial_spearman, spearman_bca
from clean import density_residual, load_clean
from plots import style

try:  # PyYAML ships with Anaconda; fall back to defaults if missing
    import yaml  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    yaml = None

DEFAULTS = {
    "paths": {
        "raw": "data/raw/winequality-red.csv",
        "figures": "figures",
        "slide_figures": "figures/slides",
        "tables": "tables",
        "metrics": "reports/metrics.json",
    },
    "params": {
        "seed": 42,
        "n_boot": 10000,
        "alpha": 0.05,
        "pka_so2": 1.81,
        "tier_bins": [0, 5, 6, 10],
        "tier_labels": ["low", "mid", "high"],
        "density_terms": ["alcohol", "residual_sugar", "fixed_acidity", "volatile_acidity"],
        "molecular_target": 0.8,
        "high_alcohol_cut": 11.5,
    },
}

ACID_VARS = {
    "total_acidity": "Total acidity",
    "pH": "pH",
    "fixed_acidity": "Fixed acidity",
    "citric_acid": "Citric acid",
    "va_share": "Volatile share",
    "volatile_acidity": "Volatile acidity",
}
ACID_ORDER = ["total_acidity", "pH", "fixed_acidity", "citric_acid", "va_share", "volatile_acidity"]

TIER_VARS = [
    "fixed_acidity",
    "volatile_acidity",
    "citric_acid",
    "pH",
    "total_acidity",
    "free_sulfur_dioxide",
    "total_sulfur_dioxide",
    "bound_SO2",
    "free_fraction",
    "molecular_SO2",
    "residual_sugar",
    "density",
    "alcohol",
    "density_residual",
]


def load_config() -> dict:
    """Read config.yaml, filling anything missing from the defaults."""
    cfg = json.loads(json.dumps(DEFAULTS))
    path = ROOT / "config.yaml"
    if yaml is not None and path.exists():
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for section in ("paths", "params"):
            cfg[section].update(loaded.get(section, {}))
    return cfg


def boot_mean_ci(x: np.ndarray, n_boot: int = 10_000, seed: int = 42) -> tuple[float, float]:
    """Percentile bootstrap CI for a mean (descriptive; used on figure error bars)."""
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    means = rng.choice(x, size=(n_boot, len(x)), replace=True).mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return float(lo), float(hi)


def lowess(x, y, frac: float = 0.6):
    """Robust local regression, used only to describe the shape of a cloud."""
    from statsmodels.nonparametric.smoothers_lowess import lowess as _lowess

    out = _lowess(np.asarray(y, float), np.asarray(x, float), frac=frac, return_sorted=True)
    return out[:, 0], out[:, 1]


# --------------------------------------------------------------------------
# statistics
# --------------------------------------------------------------------------
def acidity_block(df: pd.DataFrame, cfg: dict) -> dict:
    """Q4a: is a wine better because it is more acidic, or because of which acid?"""
    n_boot, seed = cfg["params"]["n_boot"], cfg["params"]["seed"]
    out: dict = {"rho": {}, "partial": {}}

    for var in ACID_VARS:
        out["rho"][var] = spearman_bca(df[var], df.quality, n_boot, seed)
        out["partial"][var] = partial_spearman(df[var], df.quality, df.alcohol)

    out["rho"]["fixed_over_volatile"] = spearman_bca(
        np.log10(df.fixed_acidity / df.volatile_acidity), df.quality, n_boot, seed
    )

    # buffering: pH is logarithmic and buffered, so it is not a proxy for total acidity
    slope, intercept, r, p, se = stats.linregress(np.log10(df.total_acidity), df.pH)
    band = df[df.pH.between(3.2, 3.4)]
    out["buffer"] = {
        "slope": float(slope),
        "r2": float(r ** 2),
        "p": float(p),
        "band_n": int(len(band)),
        "band_total_p5": float(np.percentile(band.total_acidity, 5)),
        "band_total_p95": float(np.percentile(band.total_acidity, 95)),
        "ph_iqr": float(df.pH.quantile(0.75) - df.pH.quantile(0.25)),
    }
    out["pairs"] = {
        "fixed_ph": float(df.fixed_acidity.corr(df.pH, method="spearman")),
        "volatile_citric": float(df.volatile_acidity.corr(df.citric_acid, method="spearman")),
        "fixed_total": float(df.fixed_acidity.corr(df.total_acidity, method="spearman")),
        "ph_volatile": float(df.pH.corr(df.volatile_acidity, method="spearman")),
    }
    out["n_citric_zero"] = int((df.citric_acid == 0).sum())
    return out


def so2_block(df: pd.DataFrame, cfg: dict) -> dict:
    """Q4b: does the sulphur signal sit in the active pool or in the bound pool?"""
    n_boot, seed = cfg["params"]["n_boot"], cfg["params"]["seed"]
    pka = cfg["params"]["pka_so2"]
    target = cfg["params"]["molecular_target"]
    out: dict = {"rho": {}, "rho_alcohol": {}, "partial": {}, "tier": {}, "alcohol_quartiles": {}}

    for var in [
        "free_sulfur_dioxide",
        "total_sulfur_dioxide",
        "bound_SO2",
        "free_fraction",
        "bound_fraction",
        "molecular_SO2",
    ]:
        out["rho"][var] = spearman_bca(df[var], df.quality, n_boot, seed)
        out["rho_alcohol"][var] = spearman_bca(df[var], df.alcohol, n_boot, seed)
        out["partial"][var] = partial_spearman(df[var], df.quality, df.alcohol)

    tiers = cfg["params"]["tier_labels"]
    for var in ["free_sulfur_dioxide", "total_sulfur_dioxide", "bound_SO2",
                "free_fraction", "bound_fraction", "molecular_SO2"]:
        means = {t: float(df.loc[df.quality_tier == t, var].mean()) for t in tiers}
        out["tier"][var] = {
            "mean": means,
            "d": cohens_d(df.loc[df.quality_tier == "high", var], df.loc[df.quality_tier == "low", var]),
        }

    out["share_above_target"] = {t: float((df.loc[df.quality_tier == t, "molecular_SO2"] > target).mean())
                                 for t in tiers}
    out["share_above_target_all"] = float((df.molecular_SO2 > target).mean())
    out["molecular_median"] = float(df.molecular_SO2.median())
    out["molecular_max"] = float(df.molecular_SO2.max())

    out["conservation"] = {
        "n_free_gt_total": int((df.free_sulfur_dioxide > df.total_sulfur_dioxide).sum()),
        "max_abs_identity_error": float((df.bound_SO2 + df.free_sulfur_dioxide
                                         - df.total_sulfur_dioxide).abs().max()),
        "bound_fraction_min": float(df.bound_fraction.min()),
        "bound_fraction_max": float(df.bound_fraction.max()),
    }

    out["active_fraction"] = {f"{ph:.1f}": float(1 / (1 + 10 ** (ph - pka))) for ph in (3.0, 3.3, 3.6, 3.7)}
    out["free_needed"] = {f"{ph:.1f}": float(target * (1 + 10 ** (ph - pka))) for ph in (3.0, 3.3, 3.6, 3.7)}

    quart = pd.qcut(df.alcohol, 4, labels=False)
    edges = [float(df.alcohol.quantile(q)) for q in (0, 0.25, 0.5, 0.75, 1.0)]
    for q in range(4):
        sub = df[quart == q]
        row = {"alcohol_mean": float(sub.alcohol.mean()), "n": int(len(sub))}
        for var in ["total_sulfur_dioxide", "bound_SO2", "free_sulfur_dioxide", "molecular_SO2"]:
            lo, hi = boot_mean_ci(sub[var].to_numpy(), 4000, seed)
            row[var] = {"mean": float(sub[var].mean()), "lo": lo, "hi": hi}
        out["alcohol_quartiles"][str(q)] = row
    out["alcohol_quartile_edges"] = edges
    return out


def tradeoff_block(df: pd.DataFrame, cfg: dict) -> dict:
    """Q5: how do strength, sweetness and density constrain each other?"""
    n_boot, seed = cfg["params"]["n_boot"], cfg["params"]["seed"]
    terms = cfg["params"]["density_terms"]
    out: dict = {"rho": {}, "rho_pairs": {}, "model": {}}

    for var in ["alcohol", "residual_sugar", "density", "density_residual", "fixed_acidity",
                "volatile_acidity", "total_sulfur_dioxide"]:
        out["rho"][var] = spearman_bca(df[var], df.quality, n_boot, seed)

    for a, b in [
        ("alcohol", "density"),
        ("residual_sugar", "density"),
        ("residual_sugar", "alcohol"),
        ("residual_sugar", "fixed_acidity"),
        ("alcohol", "total_sulfur_dioxide"),
        ("density", "fixed_acidity"),
        ("alcohol", "fixed_acidity"),
    ]:
        out["rho_pairs"][f"{a}__{b}"] = spearman_bca(df[a], df[b], n_boot, seed)

    resid, info = density_residual(df, tuple(terms))
    out["model"]["coefs"] = info["coefs"]
    out["model"]["r2"] = info["r2"]
    out["model"]["terms"] = list(terms)
    out["model"]["residual_rho_quality"] = spearman_bca(resid, df.quality, n_boot, seed)
    resid2, info2 = density_residual(df, ("alcohol", "residual_sugar"))
    out["model"]["r2_alc_sugar"] = info2["r2"]
    out["model"]["residual_rho_quality_alc_sugar"] = spearman_bca(resid2, df.quality, n_boot, seed)

    hi, lo = df[df.quality_tier == "high"], df[df.quality_tier == "low"]
    gap = float(hi.density.mean() - lo.density.mean())
    contrib = {t: float(info["coefs"][t] * (hi[t].mean() - lo[t].mean())) for t in terms}
    out["model"]["density_gap"] = gap
    out["model"]["contributions"] = contrib
    out["model"]["unexplained"] = gap - sum(contrib.values())
    out["model"]["mean_shift"] = {t: float(hi[t].mean() - lo[t].mean()) for t in terms}

    out["sugar"] = {
        "n_gt4": int((df.residual_sugar > 4).sum()),
        "share_gt4": float((df.residual_sugar > 4).mean()),
        "tier_median": {t: float(df.loc[df.quality_tier == t, "residual_sugar"].median())
                        for t in cfg["params"]["tier_labels"]},
        "tier_mean": {t: float(df.loc[df.quality_tier == t, "residual_sugar"].mean())
                      for t in cfg["params"]["tier_labels"]},
        "per_gl_density": info["coefs"]["residual_sugar"],
        "per_pct_density": info["coefs"]["alcohol"],
        "max": float(df.residual_sugar.max()),
    }
    return out


def tier_table(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Three-tier profile of the chemistry block with effect sizes and Holm p."""
    tiers = cfg["params"]["tier_labels"]
    rows = []
    for var in TIER_VARS:
        sub = {t: df.loc[df.quality_tier == t, var].to_numpy() for t in tiers}
        u, p = stats.mannwhitneyu(sub["high"], sub["low"])
        rows.append(
            {
                "variable": var,
                "n_low": len(sub["low"]),
                "n_mid": len(sub["mid"]),
                "n_high": len(sub["high"]),
                "mean_low": sub["low"].mean(),
                "mean_mid": sub["mid"].mean(),
                "mean_high": sub["high"].mean(),
                "median_low": np.median(sub["low"]),
                "median_high": np.median(sub["high"]),
                "cohens_d_high_vs_low": cohens_d(sub["high"], sub["low"]),
                "cliffs_delta": cliffs_delta(sub["high"], sub["low"]),
                "p_mannwhitney": p,
            }
        )
    table = pd.DataFrame(rows)
    table["p_holm"] = holm(table.p_mannwhitney.tolist())
    return table


def robustness_table(df_raw: pd.DataFrame, df_dedup: pd.DataFrame,
                     keys: list[tuple[str, str]]) -> pd.DataFrame:
    """Raw vs de-duplicated rho; |drho| <= 0.02 is the agreed stability bar."""
    rows = []
    for a, b in keys:
        r_raw = float(df_raw[a].corr(df_raw[b], method="spearman"))
        r_ded = float(df_dedup[a].corr(df_dedup[b], method="spearman"))
        rows.append(
            {
                "pair": f"{a} ~ {b}",
                "rho_raw_n1599": r_raw,
                "rho_dedup_n1359": r_ded,
                "delta": r_ded - r_raw,
                "abs_delta": abs(r_ded - r_raw),
                "stable": abs(r_ded - r_raw) <= 0.02,
            }
        )
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------
# panels (shared by the report figures and the slide figures)
# --------------------------------------------------------------------------
def panel_acid_plane(ax, df: pd.DataFrame, cfg: dict, annotate_n: bool = False) -> dict:
    """Share of wines scoring >= 7 across the fixed/volatile acid plane."""
    high = (df.quality >= 7).to_numpy()
    xbin = pd.qcut(df.fixed_acidity, 5, labels=False, duplicates="drop")
    ybin = pd.qcut(df.volatile_acidity, 5, labels=False, duplicates="drop")
    n_x, n_y = int(xbin.max()) + 1, int(ybin.max()) + 1
    prob = np.full((n_y, n_x), np.nan)
    counts = np.zeros((n_y, n_x), int)
    for i in range(n_x):
        for j in range(n_y):
            m = (xbin == i) & (ybin == j)
            counts[j, i] = int(m.sum())
            if m.sum():
                prob[j, i] = high[m].mean()

    xedges = pd.qcut(df.fixed_acidity, 5, retbins=True, duplicates="drop")[1]
    yedges = pd.qcut(df.volatile_acidity, 5, retbins=True, duplicates="drop")[1]
    ax.imshow(prob, origin="lower", aspect="auto", cmap=style.sequential(),
              vmin=0, vmax=np.nanmax(prob) * 1.05, extent=(0, n_x, 0, n_y), interpolation="nearest")
    ax.set_xticks(np.arange(n_x) + 0.5)
    ax.set_xticklabels([f"{0.5 * (a + b):.1f}" for a, b in zip(xedges[:-1], xedges[1:])], fontsize=7)
    ax.set_yticks(np.arange(n_y) + 0.5)
    ax.set_yticklabels([f"{0.5 * (a + b):.2f}" for a, b in zip(yedges[:-1], yedges[1:])], fontsize=7)
    ax.set_xlabel("Fixed acidity (g/L)")
    ax.set_ylabel("Volatile acidity (g/L)")
    ax.grid(False)

    for i in range(n_x):
        for j in range(n_y):
            value = prob[j, i]
            if np.isnan(value):
                continue
            txt = f"{value * 100:.0f}%"
            if annotate_n:
                txt += f"\nn={counts[j, i]}"
            ax.text(i + 0.5, j + 0.5, txt, ha="center", va="center",
                    fontsize=7 if not annotate_n else 6,
                    color="white" if value > 0.62 * np.nanmax(prob) else "#222222")
    for spine in ax.spines.values():
        spine.set_visible(False)
    return {"n_min": int(counts.min()), "n_max": int(counts.max()), "p_max": float(np.nanmax(prob))}


def panel_rho_bars(ax, block: dict, order: list[str] = ACID_ORDER, fs: float = 1.0) -> None:
    """Horizontal Spearman rho bars with 95% BCa intervals."""
    ys = np.arange(len(order))
    for y, var in zip(ys, order):
        s = block["rho"][var]
        color = style.PALETTE["contrast"] if s["rho"] < 0 else style.PALETTE["primary"]
        ax.barh(y, s["rho"], color=color, height=0.6, alpha=0.95, zorder=3)
        ax.errorbar(s["rho"], y,
                    xerr=[[s["rho"] - s["ci_low"]], [s["ci_high"] - s["rho"]]],
                    fmt="none", ecolor="#333333", elinewidth=0.8, capsize=2, zorder=4)
        offset = 0.02 if s["rho"] >= 0 else -0.02
        anchor = s["ci_high"] if s["rho"] >= 0 else s["ci_low"]
        if abs(s["rho"]) < 0.06:
            offset = 0.045 if s["rho"] >= 0 else -0.045
            anchor = s["rho"]
        ax.text(anchor + offset, y, f"{s['rho']:+.2f}", va="center",
                ha="left" if s["rho"] >= 0 else "right", fontsize=7 * fs, color="#222222")
    ax.set_yticks(ys)
    ax.set_yticklabels([ACID_VARS[v] for v in order], fontsize=7.5 * fs)
    ax.axvline(0, color=style.PALETTE["grey"], lw=0.8, zorder=2)
    ax.set_xlabel("Spearman rho with score")
    ax.set_xlim(-0.58, 0.40)
    ax.grid(axis="x", visible=False)
    ax.set_ylim(-0.6, len(order) - 0.4)


def panel_buffer(ax, df: pd.DataFrame, block: dict, marker: float = 3.5) -> None:
    """pH against total acidity: buffering makes pH a poor proxy for acid load."""
    ax.scatter(df.total_acidity, df.pH, s=marker, alpha=0.22, color=style.PALETTE["primary"],
               linewidths=0, zorder=2)
    xs, ys = lowess(df.total_acidity, df.pH, 0.6)
    ax.plot(xs, ys, color=style.PALETTE["contrast"], lw=1.5, zorder=4, label="lowess (frac = 0.6)")
    ax.axhspan(3.2, 3.4, color=style.PALETTE["band"], alpha=0.18, zorder=1)
    b = block["buffer"]
    ax.annotate(f"pH 3.2-3.4 (n = {b['band_n']:,}):\ntotal acidity {b['band_total_p5']:.1f}-{b['band_total_p95']:.1f} g/L",
                xy=(9.8, 3.34), xytext=(12.4, 3.63), fontsize=6.3, color="#333333",
                arrowprops=dict(arrowstyle="-", lw=0.6, color="#666666"))
    ax.text(4.8, 3.95, f"pH = a - {abs(b['slope']):.2f} log$_{{10}}$(acidity);  $R^2$ = {b['r2']:.2f}",
            fontsize=6.3, color="#333333")
    ax.set_xlabel("Total acidity (g/L)")
    ax.set_ylabel("pH")
    ax.set_xlim(4.5, 16.5)
    ax.set_ylim(2.7, 4.05)
    ax.legend(loc="lower left", handlelength=1.4, fontsize=6.3)


def panel_citric_volatile(ax, df: pd.DataFrame, block: dict, marker: float = 3.5) -> None:
    """Citric acid and volatile acidity trade off (same lactic-acid bacteria)."""
    ax.scatter(df.citric_acid, df.volatile_acidity, s=marker, alpha=0.25,
               color=style.PALETTE["third"], linewidths=0, zorder=2)
    rho = block["pairs"]["volatile_citric"]
    ax.text(0.52, 1.0, f"rho = {rho:+.2f}", fontsize=7.5, color="#222222")
    ax.text(0.08, 1.40, f"citric acid = 0 in {block['n_citric_zero']} wines", fontsize=6.3, color="#444444")
    ax.set_xlabel("Citric acid (g/L)")
    ax.set_ylabel("Volatile acidity (g/L)")
    ax.set_xlim(-0.05, 1.05)
    ax.set_ylim(0, 1.65)


def panel_so2_tier(ax, df: pd.DataFrame, block: dict, cfg: dict, legend: bool = True, fs: float = 1.0) -> None:
    tiers = cfg["params"]["tier_labels"]
    free = [block["tier"]["free_sulfur_dioxide"]["mean"][t] for t in tiers]
    bound = [block["tier"]["bound_SO2"]["mean"][t] for t in tiers]
    x = np.arange(len(tiers))
    ax.bar(x, free, width=0.56, color=style.PALETTE["primary"], label="Free SO$_2$ (active)", zorder=3)
    ax.bar(x, bound, width=0.56, bottom=free, color=style.PALETTE["band"],
           label="Bound SO$_2$ (total - free)", zorder=3)
    for i, t in enumerate(tiers):
        frac = block["tier"]["bound_fraction"]["mean"][t]
        ax.text(i, free[i] + bound[i] + 1.8, f"{free[i] + bound[i]:.0f}", ha="center", fontsize=7 * fs)
        ax.text(i, free[i] + bound[i] / 2, f"{frac * 100:.0f}%\nbound", ha="center", va="center",
                fontsize=7 * fs, color="#123B54")
        ax.text(i, free[i] / 2, f"{free[i]:.0f}", ha="center", va="center", fontsize=7 * fs, color="white")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{t}\n(n={ (df.quality_tier == t).sum():,})" for t in tiers], fontsize=7 * fs)
    ax.set_ylabel("SO$_2$ (mg/L)")
    ax.set_ylim(0, 82)
    if legend:
        ax.legend(loc="upper center", ncol=2, handlelength=1.1, fontsize=6.3,
                  columnspacing=0.8, borderpad=0.2)


def panel_so2_alcohol(ax, block: dict) -> None:
    xs = np.arange(4)
    total = [block["alcohol_quartiles"][str(q)]["total_sulfur_dioxide"] for q in range(4)]
    freeq = [block["alcohol_quartiles"][str(q)]["free_sulfur_dioxide"] for q in range(4)]
    ax.errorbar(xs, [v["mean"] for v in total],
                yerr=[[v["mean"] - v["lo"] for v in total], [v["hi"] - v["mean"] for v in total]],
                marker="o", ms=3.5, lw=1.4, color=style.PALETTE["primary"], capsize=2,
                label="Total SO$_2$", zorder=4)
    ax.errorbar(xs, [v["mean"] for v in freeq],
                yerr=[[v["mean"] - v["lo"] for v in freeq], [v["hi"] - v["mean"] for v in freeq]],
                marker="s", ms=3.5, lw=1.4, color=style.PALETTE["contrast"], capsize=2,
                label="Free SO$_2$", zorder=4)
    edges = block["alcohol_quartile_edges"]
    ax.set_xticks(xs)
    ax.set_xticklabels([f"{edges[q]:.1f}-{edges[q + 1]:.1f}" for q in range(4)], fontsize=6.3)
    ax.set_xlabel("Alcohol quartile (%vol)")
    ax.set_ylabel("SO$_2$ (mg/L)")
    ax.set_ylim(0, 75)
    ax.legend(loc="center left", handlelength=1.1, fontsize=6.3)
    ax.text(2.35, 58, f"rho = {block['rho_alcohol']['total_sulfur_dioxide']['rho']:+.2f}\nwith alcohol",
            fontsize=6.5, color="#333333")


def panel_molecular(ax, df: pd.DataFrame, block: dict, cfg: dict, marker: float = 3.5) -> None:
    ax.scatter(df.pH, df.molecular_SO2, s=marker, alpha=0.22, color=style.PALETTE["fourth"],
               linewidths=0, zorder=2)
    ph = np.linspace(2.85, 3.95, 120)
    ax.plot(ph, 20 / (1 + 10 ** (ph - cfg["params"]["pka_so2"])), color=style.PALETTE["accent"],
            lw=1.5, ls="--", zorder=4, label="20 mg/L free SO$_2$")
    target = cfg["params"]["molecular_target"]
    ax.axhline(target, color=style.PALETTE["grey"], lw=0.8, ls=":", zorder=3)
    ax.text(3.92, target * 1.10, f"{target} mg/L target", fontsize=6.3, ha="right", color="#444444")
    ax.set_yscale("log")
    ax.set_yticks([0.1, 0.25, 0.5, 1, 2, 4])
    ax.set_yticklabels(["0.1", "0.25", "0.5", "1", "2", "4"], fontsize=7)
    ax.set_xlabel("pH")
    ax.set_ylabel("Molecular SO$_2$ (mg/L, log)")
    ax.legend(loc="lower left", handlelength=1.4, fontsize=6.3)


def panel_free_total(ax, df: pd.DataFrame, marker: float = 3.5) -> None:
    """Conservation: total = free + bound, so points sit below the identity line."""
    ax.scatter(df.total_sulfur_dioxide, df.free_sulfur_dioxide, s=marker, alpha=0.25,
               color=style.PALETTE["primary"], linewidths=0, zorder=2)
    lim = np.array([0, 300])
    ax.plot(lim, lim, color=style.PALETTE["grey"], lw=0.9, ls="--", zorder=3, label="free = total")
    ax.legend(loc="upper left", handlelength=1.4, fontsize=6.3)
    ax.annotate("vertical gap\n= bound SO$_2$", xy=(120, 30), xytext=(150, 62),
                fontsize=6.3, color="#333333",
                arrowprops=dict(arrowstyle="->", lw=0.6, color="#666666"))
    ax.set_xlabel("Total SO$_2$ (mg/L)")
    ax.set_ylabel("Free SO$_2$ (mg/L)")
    ax.set_xlim(0, 300)
    ax.set_ylim(0, 80)


def panel_density(ax, df: pd.DataFrame, block: dict, marker: float = 4, fs: float = 1.0) -> None:
    """Alcohol and sugar are opposing levers on density."""
    sugar = df.residual_sugar.clip(upper=8)
    sc = ax.scatter(df.alcohol, df.density, c=sugar, cmap=style.sequential(), s=marker,
                    alpha=0.55, linewidths=0, vmin=0.5, vmax=8, zorder=2)
    coefs = block["model"]["coefs"]
    xs = np.linspace(8.4, 14.9, 50)
    for value, label in [(2.0, "2 g/L sugar"), (8.0, "8 g/L sugar")]:
        ys = (coefs["intercept"] + coefs["alcohol"] * xs + coefs["residual_sugar"] * value
              + coefs["fixed_acidity"] * df.fixed_acidity.median()
              + coefs["volatile_acidity"] * df.volatile_acidity.median())
        ax.plot(xs, ys, color="#333333", lw=0.9, ls="--", zorder=4)
        ax.text(xs[-1] - 0.15, ys[-1] - 0.0004, label, fontsize=6, ha="right", color="#333333",
                zorder=5, bbox=dict(facecolor="white", edgecolor="none", alpha=0.75, pad=0.8))
    ax.set_xlabel("Alcohol (%vol)")
    ax.set_ylabel("Density (g/cm$^3$)")
    ax.set_xlim(8.2, 15.1)
    cbar = ax.figure.colorbar(sc, ax=ax, fraction=0.045, pad=0.02)
    cbar.set_label("Residual sugar (g/L)", fontsize=6.5 * fs)
    cbar.ax.tick_params(labelsize=6 * fs)


def panel_heatmap(ax, df: pd.DataFrame, colorbar: bool = False) -> None:
    vars_ = ["fixed_acidity", "volatile_acidity", "citric_acid", "pH", "residual_sugar",
             "total_sulfur_dioxide", "alcohol", "density"]
    labels = ["Fixed acid.", "Volatile acid.", "Citric acid", "pH", "Residual sugar",
              "Total SO$_2$", "Alcohol", "Density"]
    corr = df[vars_].corr(method="spearman").to_numpy()
    im = ax.imshow(corr, cmap=style.diverging(), vmin=-0.8, vmax=0.8, aspect="auto")
    ax.set_xticks(range(len(vars_)))
    ax.set_xticklabels(labels, fontsize=6, rotation=45, ha="right", rotation_mode="anchor")
    ax.set_yticks(range(len(vars_)))
    ax.set_yticklabels(labels, fontsize=6)
    ax.grid(False)
    for i in range(len(vars_)):
        for j in range(len(vars_)):
            if i == j:
                label = "1"
            else:
                label = f"{corr[i, j]:+.2f}".replace("0.", ".")
            ax.text(j, i, label, ha="center", va="center", fontsize=5.2,
                    color="white" if abs(corr[i, j]) > 0.45 else "#222222")
    if colorbar:
        cbar = ax.figure.colorbar(im, ax=ax, fraction=0.045, pad=0.02)
        cbar.ax.tick_params(labelsize=6)


def panel_decomp(ax, block: dict, fs: float = 1.0) -> None:
    contrib = block["model"]["contributions"]
    order = ["alcohol", "fixed_acidity", "volatile_acidity", "residual_sugar"]
    nice = {"alcohol": "Alcohol", "fixed_acidity": "Fixed acid",
            "volatile_acidity": "Volatile acid", "residual_sugar": "Residual sugar"}
    vals = [contrib[t] * 1e4 for t in order]
    ys = np.arange(len(order))
    ax.barh(ys, vals, color=[style.PALETTE["contrast"] if v < 0 else style.PALETTE["primary"] for v in vals],
            height=0.58, zorder=3)
    ax.barh([len(order)], [block["model"]["density_gap"] * 1e4], height=0.58,
            color=style.PALETTE["grey"], zorder=3)
    ax.set_yticks(list(ys) + [len(order)])
    ax.set_yticklabels([nice[t] for t in order] + ["Observed gap"], fontsize=7 * fs)
    ax.axvline(0, color=style.PALETTE["grey"], lw=0.8)
    for y, v in zip(list(ys) + [len(order)], vals + [block["model"]["density_gap"] * 1e4]):
        ax.text(v + (0.75 if v >= 0 else -0.75), y, f"{v:+.1f}", va="center",
                ha="left" if v >= 0 else "right", fontsize=6.5 * fs)
    ax.set_xlabel("Contribution (x$10^{-4}$ g/cm$^3$)")
    ax.grid(axis="x", visible=False)
    ax.set_xlim(-17.5, 8.5)


def panel_sugar_ecdf(ax, df: pd.DataFrame, block: dict, cfg: dict) -> None:
    max_sugar = 8
    grid = np.linspace(0, max_sugar, 300)
    for tier in cfg["params"]["tier_labels"]:
        values = np.sort(df.loc[df.quality_tier == tier, "residual_sugar"].to_numpy())
        ecdf = np.searchsorted(values, grid, side="right") / len(values)
        ax.step(grid, ecdf, where="post", color=style.TIER_COLORS[tier], lw=1.4,
                label=f"{tier} ({block['sugar']['tier_median'][tier]:.1f})")
    ax.set_xlabel("Residual sugar (g/L)")
    ax.set_ylabel("Cumulative share of wines")
    ax.set_xlim(0, max_sugar)
    ax.set_ylim(0, 1.02)
    med = block["sugar"]["tier_median"]
    ax.legend(loc="lower right", title="tier (median sugar, g/L)", title_fontsize=6.2, fontsize=6.3,
              handlelength=1.2)


# --------------------------------------------------------------------------
# report figures (double column, 2x2)
# --------------------------------------------------------------------------
def _frame(figsize: tuple[float, float], suptitle: str, footnote: str, left: float = 0.085,
           wspace: float = 0.34):
    fig, axes = plt.subplots(2, 2, figsize=figsize)
    fig.subplots_adjust(top=0.875, bottom=0.135, left=left, right=0.985, hspace=0.56, wspace=wspace)
    fig.suptitle(suptitle, fontsize=10, fontweight="bold", y=0.972)
    style.footnote(fig, footnote, y=0.005)
    return fig, axes


def fig_acidity(df: pd.DataFrame, cfg: dict, block: dict) -> Path:
    fig, axes = _frame(
        (style.DOUBLE, 11.0 * style.CM),
        "Acidity: the amount barely matters, the composition decides",
        f"n = {len(df):,} red wines. rho = Spearman; bars = 95% BCa CI (10,000 resamples, seed 42); (a) quintile bins of ~300 wines.",
    )
    info = panel_acid_plane(axes[0, 0], df, cfg)
    axes[0, 0].set_title("(a) Share scoring 7+ (quintile bins)", fontsize=8, loc="left", pad=3)

    panel_rho_bars(axes[0, 1], block)
    axes[0, 1].set_title("(b) Rank correlation with score", fontsize=8, loc="left", pad=3)

    panel_buffer(axes[1, 0], df, block)
    axes[1, 0].set_title("(c) Buffering: pH is not acidity", fontsize=8, loc="left", pad=3)

    panel_citric_volatile(axes[1, 1], df, block)
    axes[1, 1].set_title("(d) Citric acid against volatile acidity", fontsize=8, loc="left", pad=3)
    return style.save(fig, ROOT / cfg["paths"]["figures"] / "fig_acidity.png")


def fig_so2(df: pd.DataFrame, cfg: dict, block: dict) -> Path:
    fig, axes = _frame(
        (style.DOUBLE, 11.0 * style.CM),
        "Sulphur dioxide: the signal sits in the bound pool, not in the active dose",
        f"n = {len(df):,}. Molecular SO$_2$ = free / (1 + 10^(pH - 1.81)); tier error bars = 95% bootstrap CI of the mean.",
    )
    panel_so2_tier(axes[0, 0], df, block, cfg)
    axes[0, 0].set_title("(a) Free and bound SO$_2$ by tier", fontsize=8, loc="left", pad=3)

    panel_so2_alcohol(axes[0, 1], block)
    axes[0, 1].set_title("(b) Stronger wines carry less SO$_2$", fontsize=8, loc="left", pad=3)

    panel_molecular(axes[1, 0], df, block, cfg)
    axes[1, 0].set_title("(c) The active dose depends on pH", fontsize=8, loc="left", pad=3)

    panel_free_total(axes[1, 1], df)
    axes[1, 1].set_title("(d) Conservation: total = free + bound", fontsize=8, loc="left", pad=3)
    return style.save(fig, ROOT / cfg["paths"]["figures"] / "fig_so2.png")


def fig_tradeoff(df: pd.DataFrame, cfg: dict, block: dict) -> Path:
    fig, axes = _frame(
        (style.DOUBLE, 11.0 * style.CM),
        "Strength raises alcohol and lowers density; sweetness only adds density",
        f"n = {len(df):,}. (a) dashed = constant-sugar sections of the density ~ composition fit, $R^2$ = {block['model']['r2']:.2f}; (c) gap = high minus low tier mean.",
        left=0.135, wspace=0.55,
    )
    panel_density(axes[0, 0], df, block)
    axes[0, 0].set_title("(a) Two opposing levers on density", fontsize=8, loc="left", pad=3)

    panel_heatmap(axes[0, 1], df)
    axes[0, 1].set_title("(b) Coupling matrix (Spearman rho)", fontsize=8, loc="left", pad=3)

    panel_decomp(axes[1, 0], block)
    axes[1, 0].set_title("(c) Why high-tier wines are lighter", fontsize=8, loc="left", pad=3)

    panel_sugar_ecdf(axes[1, 1], df, block, cfg)
    axes[1, 1].set_title("(d) Sweetness is flat across tiers", fontsize=8, loc="left", pad=3)
    return style.save(fig, ROOT / cfg["paths"]["figures"] / "fig_tradeoff.png")


# --------------------------------------------------------------------------
# slide-sized single panels
# --------------------------------------------------------------------------
SLIDE_RC = {
    "font.size": 11,
    "axes.titlesize": 13,
    "axes.labelsize": 11,
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "legend.fontsize": 9,
}


def slide_figures(df: pd.DataFrame, cfg: dict, blocks: dict) -> None:
    """Re-render the panels used in the deck at presentation size (no captions)."""
    out = ROOT / cfg["paths"]["slide_figures"]
    out.mkdir(parents=True, exist_ok=True)

    with plt.rc_context(SLIDE_RC):
        fig, ax = plt.subplots(figsize=(7.4, 4.2), layout="constrained")
        panel_rho_bars(ax, blocks["acidity"], fs=1.3)
        ax.tick_params(axis="y", labelsize=10.5)
        ax.set_xlabel("Spearman rho with sensory score", fontsize=11)
        style.save(fig, out / "slide_acidity_bars.png")

        fig, ax = plt.subplots(figsize=(6.2, 4.6), layout="constrained")
        panel_acid_plane(ax, df, cfg)
        ax.tick_params(labelsize=9)
        style.save(fig, out / "slide_acid_plane.png")

        fig, ax = plt.subplots(figsize=(6.0, 4.6), layout="constrained")
        panel_so2_tier(ax, df, blocks["so2"], cfg, fs=1.3)
        ax.tick_params(labelsize=9.5)
        style.save(fig, out / "slide_so2_composition.png")

        fig, ax = plt.subplots(figsize=(6.0, 4.6), layout="constrained")
        panel_molecular(ax, df, blocks["so2"], cfg, marker=11)
        ax.tick_params(labelsize=9.5)
        style.save(fig, out / "slide_so2_molecular.png")

        fig, ax = plt.subplots(figsize=(7.0, 4.3), layout="constrained")
        panel_density(ax, df, blocks["tradeoff"], marker=12, fs=1.45)
        ax.tick_params(labelsize=9.5)
        style.save(fig, out / "slide_tradeoff.png")

        fig, ax = plt.subplots(figsize=(5.4, 4.3), layout="constrained")
        panel_decomp(ax, blocks["tradeoff"], fs=1.55)
        ax.tick_params(labelsize=9.5)
        ax.set_xlabel("Contribution (x$10^{-4}$ g/cm$^3$)", fontsize=10.5)
        style.save(fig, out / "slide_density_decomp.png")

        fig, ax = plt.subplots(figsize=(5.8, 4.3), layout="constrained")
        panel_sugar_ecdf(ax, df, blocks["tradeoff"], cfg)
        ax.tick_params(labelsize=9.5)
        style.save(fig, out / "slide_sugar_ecdf.png")


# --------------------------------------------------------------------------
# tables and metrics
# --------------------------------------------------------------------------
def build_metrics(df: pd.DataFrame, cfg: dict, blocks: dict, audit: dict,
                  tier: pd.DataFrame, robust: pd.DataFrame) -> dict:
    tiers = cfg["params"]["tier_labels"]
    return {
        "audit": audit,
        "n": int(len(df)),
        "tier_n": {t: int((df.quality_tier == t).sum()) for t in tiers},
        "score_counts": {int(k): int(v) for k, v in df.quality.value_counts().sort_index().items()},
        "acidity": blocks["acidity"],
        "so2": blocks["so2"],
        "tradeoff": blocks["tradeoff"],
        "tier_table": tier.round(6).to_dict(orient="records"),
        "robustness": robust.round(6).to_dict(orient="records"),
        "rho_citric_volatile": float(df.citric_acid.corr(df.volatile_acidity, method="spearman")),
        "rho_so2_volatile": float(df.total_sulfur_dioxide.corr(df.volatile_acidity, method="spearman")),
        "rho_alcohol_quality": float(df.alcohol.corr(df.quality, method="spearman")),
    }


def write_chem_csv(blocks: dict, cfg: dict, df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for var, label in ACID_VARS.items():
        s = blocks["acidity"]["rho"][var]
        rows.append(dict(block="acidity", quantity=var, description=label, unit="rho",
                         estimate=s["rho"], ci_low=s["ci_low"], ci_high=s["ci_high"],
                         n=s["n"], method="Spearman, BCa 95%",
                         note=f"partial rho | alcohol = {blocks['acidity']['partial'][var]['rho']:+.3f}"))
    s = blocks["acidity"]["rho"]["fixed_over_volatile"]
    rows.append(dict(block="acidity", quantity="log10(fixed/volatile)",
                     description="Fixed-to-volatile ratio", unit="rho", estimate=s["rho"],
                     ci_low=s["ci_low"], ci_high=s["ci_high"], n=s["n"],
                     method="Spearman, BCa 95%", note="composition index"))

    for var in blocks["so2"]["rho"]:
        s = blocks["so2"]["rho"][var]
        rows.append(dict(block="so2", quantity=var, description=var.replace("_", " "), unit="rho",
                         estimate=s["rho"], ci_low=s["ci_low"], ci_high=s["ci_high"], n=s["n"],
                         method="Spearman, BCa 95%",
                         note=f"partial rho | alcohol = {blocks['so2']['partial'][var]['rho']:+.3f}"))
    for var in ["total_sulfur_dioxide", "free_sulfur_dioxide", "bound_SO2"]:
        s = blocks["so2"]["rho_alcohol"][var]
        rows.append(dict(block="so2", quantity=f"{var} ~ alcohol", description="SO2 against alcohol",
                         unit="rho", estimate=s["rho"], ci_low=s["ci_low"], ci_high=s["ci_high"],
                         n=s["n"], method="Spearman, BCa 95%",
                         note="substitution between alcohol and SO2"))

    for var in blocks["tradeoff"]["rho"]:
        s = blocks["tradeoff"]["rho"][var]
        rows.append(dict(block="tradeoff", quantity=var, description=var.replace("_", " "), unit="rho",
                         estimate=s["rho"], ci_low=s["ci_low"], ci_high=s["ci_high"], n=s["n"],
                         method="Spearman, BCa 95%", note=""))
    for pair, s in blocks["tradeoff"]["rho_pairs"].items():
        a, b = pair.split("__")
        rows.append(dict(block="tradeoff", quantity=pair, description=f"{a} vs {b}", unit="rho",
                         estimate=s["rho"], ci_low=s["ci_low"], ci_high=s["ci_high"], n=s["n"],
                         method="Spearman, BCa 95%", note="pairwise coupling"))

    m = blocks["tradeoff"]["model"]
    rows.append(dict(block="density", quantity="r2_composition", description="R2 of density ~ composition",
                     unit="fraction", estimate=m["r2"], ci_low=np.nan, ci_high=np.nan, n=len(df),
                     method="OLS (descriptive)", note="alcohol + sugar + fixed + volatile acidity"))
    for term, coef in m["coefs"].items():
        rows.append(dict(block="density", quantity=f"coef_{term}", description=f"density per unit {term}",
                         unit="g/cm3 per unit", estimate=coef, ci_low=np.nan, ci_high=np.nan, n=len(df),
                         method="OLS (descriptive)", note=""))
    for term, value in m["contributions"].items():
        rows.append(dict(block="density", quantity=f"contribution_{term}",
                         description=f"{term} share of the high-low density gap", unit="g/cm3",
                         estimate=value, ci_low=np.nan, ci_high=np.nan, n=len(df),
                         method="decomposition", note=f"mean shift {m['mean_shift'][term]:+.4f}"))
    table = pd.DataFrame(rows)
    path = ROOT / cfg["paths"]["tables"] / "chem.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    table.round(6).to_csv(path, index=False)
    return table


def main() -> None:
    cfg = load_config()
    style.apply()

    data = load_clean(ROOT / cfg["paths"]["raw"], cfg["params"]["pka_so2"],
                      tuple(cfg["params"]["tier_bins"]), tuple(cfg["params"]["tier_labels"]))
    df, dedup = data.raw, data.dedup

    tier = tier_table(df, cfg)
    robust = robustness_table(df, dedup, [
        ("alcohol", "quality"),
        ("volatile_acidity", "quality"),
        ("total_acidity", "quality"),
        ("bound_SO2", "quality"),
        ("free_fraction", "quality"),
        ("molecular_SO2", "quality"),
        ("residual_sugar", "quality"),
        ("density", "quality"),
    ])

    blocks = {
        "acidity": acidity_block(df, cfg),
        "so2": so2_block(df, cfg),
        "tradeoff": tradeoff_block(df, cfg),
    }

    fig_acidity(df, cfg, blocks["acidity"])
    fig_so2(df, cfg, blocks["so2"])
    fig_tradeoff(df, cfg, blocks["tradeoff"])
    slide_figures(df, cfg, blocks)

    tables_dir = ROOT / cfg["paths"]["tables"]
    tables_dir.mkdir(parents=True, exist_ok=True)
    tier.round(6).to_csv(tables_dir / "chem_by_tier.csv", index=False)
    robust.round(6).to_csv(tables_dir / "chem_robustness.csv", index=False)
    pd.DataFrame(
        [{"term": k, "coefficient": v} for k, v in blocks["tradeoff"]["model"]["coefs"].items()]
        + [{"term": "r2", "coefficient": blocks["tradeoff"]["model"]["r2"]}]
    ).round(8).to_csv(tables_dir / "density_model.csv", index=False)
    write_chem_csv(blocks, cfg, df)

    metrics = build_metrics(df, cfg, blocks, data.audit, tier, robust)
    metrics_path = ROOT / cfg["paths"]["metrics"]
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"raw n = {len(df):,} | dedup n = {len(dedup):,} | duplicates = {data.audit['n_duplicates']}")
    for var in ["volatile_acidity", "total_acidity", "pH", "molecular_SO2", "residual_sugar"]:
        s = (blocks["acidity"]["rho"].get(var) or blocks["so2"]["rho"].get(var)
             or blocks["tradeoff"]["rho"].get(var))
        print(f"  {var:22s} rho = {s['rho']:+.3f} [{s['ci_low']:+.3f}, {s['ci_high']:+.3f}]")
    print(f"figures written to {ROOT / cfg['paths']['figures']}")


if __name__ == "__main__":
    main()
