"""Cleaning and feature derivation (mirrors WP1.4 / WP1.6).

This module is a *stand-in* for the official `src/clean.py` owned by member 1.
When the frozen pipeline lands, delete this file and import the same three
functions from it; the analysis code only relies on
`load_clean()` returning the raw and de-duplicated frames plus an audit dict.

Rules implemented (agreed at the 27 Nov data freeze):
  * shape is (1599, 12), all numeric, zero missing cells;
  * total SO2 >= free SO2 everywhere;
  * citric acid = 0 is a true zero, not a missing value;
  * 240 duplicate rows (220 groups, at most 4 rows per group, never with
    conflicting scores) -> main analysis = de-duplicated set (1,359 rows),
    robustness check = raw set (1,599 rows);
  * derived columns: bound_SO2, molecular_SO2, total_acidity, density_residual,
    quality_tier (+ free_fraction, va_share for the chemistry section).
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

RAW_COLUMNS = [
    "fixed acidity",
    "volatile acidity",
    "citric acid",
    "residual sugar",
    "chlorides",
    "free sulfur dioxide",
    "total sulfur dioxide",
    "density",
    "pH",
    "sulphates",
    "alcohol",
    "quality",
]
FEATURES = [c.replace(" ", "_") for c in RAW_COLUMNS[:-1]]
NORM_COLUMNS = [c.replace(" ", "_") for c in RAW_COLUMNS]
DERIVED = [
    "bound_SO2",
    "molecular_SO2",
    "total_acidity",
    "density_residual",
    "quality_tier",
    "free_fraction",
    "bound_fraction",
    "va_share",
]
PKA_SO2 = 1.81  # first dissociation constant of H2SO3, 20 degC


def load_raw(path: str | Path) -> pd.DataFrame:
    """Read the semicolon-separated UCI file and normalise column names."""
    df = pd.read_csv(path, sep=";")
    df.columns = [c.strip().replace(" ", "_") for c in df.columns]
    return df


def audit(df: pd.DataFrame) -> dict:
    """Structural checks that must hold before any analysis runs."""
    assert df.shape == (1599, 12), f"unexpected shape {df.shape}"
    assert list(df.columns) == NORM_COLUMNS
    assert df.isna().sum().sum() == 0, "missing cells found"
    assert all(np.issubdtype(t, np.number) for t in df.dtypes), "non-numeric column"
    assert (df.total_sulfur_dioxide >= df.free_sulfur_dioxide).all(), "total SO2 < free SO2"
    assert df.quality.between(3, 8).all(), "score outside 3-8"

    fingerprint = df[FEATURES].astype(str).agg("|".join, axis=1)
    hashed = fingerprint.map(lambda s: hashlib.sha1(s.encode()).hexdigest())
    dup_mask = hashed.duplicated(keep="first")
    groups = hashed[hashed.duplicated(keep=False)].value_counts()

    return {
        "n_rows": int(len(df)),
        "n_duplicates": int(dup_mask.sum()),
        "n_duplicate_groups": int(groups.size),
        "max_group_size": int(groups.max()) if groups.size else 0,
        "duplicate_by_grade": {int(k): int(v) for k, v in df.loc[dup_mask, "quality"].value_counts().sort_index().items()},
        "n_dedup": int((~dup_mask).sum()),
        "missing_cells": int(df.isna().sum().sum()),
    }


def molecular_so2(free_so2: pd.Series, ph: pd.Series, pka: float = PKA_SO2) -> pd.Series:
    """Active (molecular) SO2, mg/L.

    SO2 in wine partitions between bisulphite and the undissociated, antimicrobially
    active form; the fraction that is molecular is

        f = 1 / (1 + 10 ** (pH - pKa))

    so a fixed free-SO2 dose is roughly twice as potent at pH 3.2 as at pH 3.5.
    NOTE: the v1.0 dictionary printed this as ``1.81 - pH``; that sign flip is an
    error (it would make molecular SO2 rise with pH).  See docs/MOLECULAR_SO2.md.
    """
    return free_so2 / (1.0 + 10.0 ** (ph - pka))


def density_residual(
    df: pd.DataFrame, terms: tuple[str, ...] = ("alcohol", "residual_sugar")
) -> tuple[pd.Series, dict]:
    """Residual of density regressed on the given composition terms.

    Density is the sum of contributions from ethanol (lighter than water),
    residual sugar and dissolved solids; the residual is a rough proxy for the
    non-alcohol, non-sugar dry matter ("extract").  It is a descriptive
    decomposition, not a model of quality.
    """
    X = np.column_stack([np.ones(len(df))] + [df[t].to_numpy() for t in terms])
    beta, *_ = np.linalg.lstsq(X, df.density.to_numpy(), rcond=None)
    fitted = X @ beta
    resid = df.density - fitted
    ss_res = float(np.sum((df.density - fitted) ** 2))
    ss_tot = float(np.sum((df.density - df.density.mean()) ** 2))
    coefs = {"intercept": float(beta[0]), **{t: float(b) for t, b in zip(terms, beta[1:])}}
    return resid, {"coefs": coefs, "r2": 1 - ss_res / ss_tot, "terms": list(terms)}


def add_derived(
    df: pd.DataFrame,
    pka: float = PKA_SO2,
    tier_bins: tuple[float, float, float, float] = (0, 5, 6, 10),
    tier_labels: tuple[str, str, str] = ("low", "mid", "high"),
) -> pd.DataFrame:
    """Attach the five agreed derived columns plus three helpers for WP4."""
    out = df.copy()
    out["bound_SO2"] = out.total_sulfur_dioxide - out.free_sulfur_dioxide
    out["molecular_SO2"] = molecular_so2(out.free_sulfur_dioxide, out.pH, pka)
    out["total_acidity"] = out.fixed_acidity + out.volatile_acidity
    out["free_fraction"] = out.free_sulfur_dioxide / out.total_sulfur_dioxide
    out["bound_fraction"] = out.bound_SO2 / out.total_sulfur_dioxide
    out["va_share"] = out.volatile_acidity / out.total_acidity
    out["quality_tier"] = pd.cut(out.quality, list(tier_bins), labels=list(tier_labels))
    resid, _ = density_residual(out)
    out["density_residual"] = resid
    return out


@dataclass
class CleanData:
    raw: pd.DataFrame
    dedup: pd.DataFrame
    audit: dict = field(default_factory=dict)


def load_clean(
    path: str | Path,
    pka: float = PKA_SO2,
    tier_bins: tuple[float, float, float, float] = (0, 5, 6, 10),
    tier_labels: tuple[str, str, str] = ("low", "mid", "high"),
) -> CleanData:
    """Entry point used by the analysis modules."""
    raw = load_raw(path)
    report = audit(raw)
    raw = add_derived(raw, pka, tier_bins, tier_labels)
    dedup = add_derived(
        raw.drop_duplicates(subset=FEATURES, keep="first").reset_index(drop=True),
        pka,
        tier_bins,
        tier_labels,
    )
    return CleanData(raw=raw, dedup=dedup, audit=report)
