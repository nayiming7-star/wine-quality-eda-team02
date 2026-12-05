"""Statistical helpers used by the WP4 (acidity / sulphur / trade-off) analysis.

All inferential numbers in the report use these functions, so the method is
declared once: Spearman rho is the primary measure, confidence intervals come
from a bias-corrected and accelerated (BCa) bootstrap with 10,000 resamples and
a fixed seed.  Nothing here is predictive: these are descriptive summaries with
uncertainty attached.
"""

from __future__ import annotations

import numpy as np
from scipy.stats import norm, rankdata, spearmanr


def _rho(rx: np.ndarray, ry: np.ndarray) -> float:
    """Spearman rho computed from already-ranked arrays (fast, vectorised)."""
    rx = rx - rx.mean()
    ry = ry - ry.mean()
    denom = np.sqrt((rx @ rx) * (ry @ ry))
    return float(rx @ ry / denom) if denom else np.nan


def spearman_bca(
    x: np.ndarray,
    y: np.ndarray,
    n_boot: int = 10_000,
    seed: int = 42,
    alpha: float = 0.05,
) -> dict:
    """Spearman rho with a BCa bootstrap confidence interval.

    Parameters
    ----------
    x, y : array-like
        Two numeric vectors of equal length.
    n_boot : int
        Number of bootstrap resamples (project standard: 10,000).
    seed : int
        Seed for the resampling generator (project standard: 42).
    alpha : float
        Two-sided error level; 0.05 gives a 95% interval.

    Returns
    -------
    dict
        ``rho``, ``p`` (asymptotic two-sided), ``ci_low``, ``ci_high``, ``n``.
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    n = len(x)
    rx, ry = rankdata(x), rankdata(y)
    theta = _rho(rx, ry)

    rng = np.random.default_rng(seed)
    boot = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.integers(0, n, n)
        boot[b] = _rho(rx[idx], ry[idx])

    # jackknife acceleration
    jack = np.empty(n)
    for i in range(n):
        jack[i] = _rho(np.delete(rx, i), np.delete(ry, i))
    jack_mean = jack.mean()
    d = jack_mean - jack
    denom = 6.0 * (np.sum(d**2) ** 1.5)
    accel = float(np.sum(d**3) / denom) if denom else 0.0

    share = np.mean(boot < theta)
    share = min(max(share, 1.0 / (n_boot + 1)), 1 - 1.0 / (n_boot + 1))
    z0 = norm.ppf(share)

    qs = []
    for a in (alpha / 2, 1 - alpha / 2):
        zq = norm.ppf(a)
        qs.append(norm.cdf(z0 + (z0 + zq) / (1 - accel * (z0 + zq))))
    ci_low, ci_high = np.quantile(boot, qs)

    return {
        "rho": float(theta),
        "p": float(spearmanr(x, y).pvalue),
        "ci_low": float(ci_low),
        "ci_high": float(ci_high),
        "n": int(n),
    }


def partial_spearman(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> dict:
    """Spearman correlation of x and y after removing z (rank-residual method).

    Ranks are residualised linearly on the rank of z, then correlated.  This is
    the rank analogue of a partial Pearson correlation and answers "is this
    association more than the alcohol association in disguise?".
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    z = np.asarray(z, dtype=float)
    rx, ry, rz = rankdata(x), rankdata(y), rankdata(z)
    ex = rx - np.polyval(np.polyfit(rz, rx, 1), rz)
    ey = ry - np.polyval(np.polyfit(rz, ry, 1), rz)
    res = spearmanr(ex, ey)
    return {"rho": float(res.statistic), "p": float(res.pvalue), "n": int(len(x))}


def cohens_d(a: np.ndarray, b: np.ndarray) -> float:
    """Standardised mean difference (pooled SD); positive means a > b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    n1, n2 = len(a), len(b)
    pooled = np.sqrt(((n1 - 1) * a.var(ddof=1) + (n2 - 1) * b.var(ddof=1)) / (n1 + n2 - 2))
    return float((a.mean() - b.mean()) / pooled)


def cliffs_delta(a: np.ndarray, b: np.ndarray) -> float:
    """Cliff's delta (dominance effect size); positive means a tends larger."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    diff = a[:, None] - b[None, :]
    return float((np.sum(diff > 0) - np.sum(diff < 0)) / diff.size)


def holm(pvalues: list[float]) -> list[float]:
    """Holm step-down adjustment, returned in the original order."""
    p = np.asarray(pvalues, float)
    order = np.argsort(p)
    adjusted = np.empty_like(p)
    running = 0.0
    for rank, idx in enumerate(order):
        value = min(1.0, (len(p) - rank) * p[idx])
        running = max(running, value)
        adjusted[idx] = running
    return adjusted.tolist()
