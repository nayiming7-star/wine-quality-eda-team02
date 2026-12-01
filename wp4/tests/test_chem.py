"""Tests for the cleaning rules and the WP4 chemistry invariants.

    python -m pytest tests -q

The cleaning tests pin the rules agreed at the data freeze; the chemistry tests
pin the identities and bounds that section 3.3 relies on, so a silent change in
the derived columns fails loudly.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from clean import (  # noqa: E402
    PKA_SO2,
    add_derived,
    audit,
    density_residual,
    load_clean,
    load_raw,
    molecular_so2,
)

RAW = ROOT / "data" / "raw" / "winequality-red.csv"


@pytest.fixture(scope="module")
def data():
    return load_clean(RAW)


def test_shape_and_dtypes():
    df = load_raw(RAW)
    assert df.shape == (1599, 12)
    assert all(np.issubdtype(t, np.number) for t in df.dtypes)
    assert df.isna().sum().sum() == 0


def test_duplicate_fingerprint():
    report = audit(load_raw(RAW))
    assert report["n_duplicates"] == 240
    assert report["n_dedup"] == 1359
    assert report["n_duplicate_groups"] == 220
    assert report["max_group_size"] <= 4


def test_derived_columns_exist(data):
    for column in ["bound_SO2", "molecular_SO2", "total_acidity", "density_residual", "quality_tier"]:
        assert column in data.raw.columns


def test_sulphur_conservation(data):
    df = data.raw
    assert (df.total_sulfur_dioxide >= df.free_sulfur_dioxide).all()
    assert np.allclose(df.bound_SO2 + df.free_sulfur_dioxide, df.total_sulfur_dioxide)
    assert df.bound_fraction.between(0, 1).all()


def test_molecular_so2_decreases_with_ph():
    """A fixed free dose must be less effective as pH rises - this is the sign the
    v1.0 data dictionary gets wrong."""
    free = pd.Series([20.0, 20.0, 20.0])
    ph = pd.Series([3.0, 3.3, 3.7])
    values = molecular_so2(free, ph)
    assert values.is_monotonic_decreasing
    assert values.iloc[0] == pytest.approx(20 / (1 + 10 ** (3.0 - PKA_SO2)))
    assert values.iloc[0] / values.iloc[2] > 4


def test_quality_tier_bins(data):
    df = data.raw
    assert (df.loc[df.quality_tier == "low", "quality"] <= 5).all()
    assert (df.loc[df.quality_tier == "mid", "quality"] == 6).all()
    assert (df.loc[df.quality_tier == "high", "quality"] >= 7).all()
    assert df.quality_tier.value_counts().to_dict() == {"low": 744, "mid": 638, "high": 217}


def test_density_residual_is_orthogonal_to_terms(data):
    resid, info = density_residual(data.raw, ("alcohol", "residual_sugar"))
    for term in ("alcohol", "residual_sugar"):
        assert abs(np.corrcoef(resid, data.raw[term])[0, 1]) < 1e-9
    assert 0 < info["r2"] < 1


def test_total_acidity_is_sum(data):
    df = data.raw
    assert np.allclose(df.total_acidity, df.fixed_acidity + df.volatile_acidity)


def test_dedup_set_is_smaller(data):
    from clean import FEATURES

    assert len(data.dedup) == len(data.raw) - 240
    assert data.dedup[FEATURES].duplicated().sum() == 0


def test_key_spearman_signs():
    """The three load-bearing associations of section 3.3 keep their sign."""
    from scipy.stats import spearmanr

    df = add_derived(load_raw(RAW))
    assert spearmanr(df.total_acidity, df.quality).statistic < 0.10
    assert spearmanr(df.volatile_acidity, df.quality).statistic < -0.30
    assert spearmanr(df.alcohol, df.density).statistic < -0.40
