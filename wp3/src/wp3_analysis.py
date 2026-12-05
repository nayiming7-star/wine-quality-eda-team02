"""Statistical analysis for the Wine Quality WP3 deliverable.

The module uses only pandas, NumPy, and the Python standard library.  Its
primary inferential device is a deterministic Monte Carlo permutation test;
bootstrapped confidence intervals are used for the alcohol-decile means and
the 11.5 %vol threshold contrast.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from math import ceil, exp, lgamma, sqrt
from statistics import NormalDist
from typing import Callable, Iterable

import numpy as np
import pandas as pd


FEATURES: tuple[str, ...] = (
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
)
QUALITY = "quality"
ALCOHOL = "alcohol"
THRESHOLD = 11.5

DISPLAY_NAMES: dict[str, str] = {
    "fixed acidity": "Fixed acidity",
    "volatile acidity": "Volatile acidity",
    "citric acid": "Citric acid",
    "residual sugar": "Residual sugar",
    "chlorides": "Chlorides",
    "free sulfur dioxide": "Free SO2",
    "total sulfur dioxide": "Total SO2",
    "density": "Density",
    "pH": "pH",
    "sulphates": "Sulphates",
    "alcohol": "Alcohol",
    "quality": "Quality",
}


@dataclass(frozen=True)
class AnalysisConfig:
    """Controls the reproducible Monte Carlo analysis."""

    seed: int = 42
    n_permutations: int = 10_000
    n_bootstrap: int = 10_000
    threshold: float = THRESHOLD
    lowess_fraction: float = 0.6


def load_wine_data(path: str | bytes | object) -> pd.DataFrame:
    """Load and validate the original UCI red-wine CSV."""

    data = pd.read_csv(path, sep=";")
    data.columns = [column.strip().strip('"') for column in data.columns]
    required = set(FEATURES) | {QUALITY}
    missing = required.difference(data.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    if len(data) != 1_599:
        raise ValueError(f"Expected 1,599 red-wine rows, found {len(data):,}.")
    if data.loc[:, list(FEATURES) + [QUALITY]].isna().any().any():
        raise ValueError("The UCI red-wine dataset should contain no missing values.")
    numeric = data.loc[:, list(FEATURES) + [QUALITY]].apply(
        pd.to_numeric, errors="coerce"
    )
    if numeric.isna().any().any():
        raise ValueError("All wine measurements and quality scores must be numeric.")
    data = data.copy()
    data.loc[:, list(FEATURES) + [QUALITY]] = numeric
    return data


def deduplicate_wines(data: pd.DataFrame) -> pd.DataFrame:
    """Return one row for each exact 12-column assay record."""

    return data.drop_duplicates(
        subset=list(FEATURES) + [QUALITY], keep="first"
    ).reset_index(drop=True)


def rank_average(values: Iterable[float]) -> np.ndarray:
    """Return average ranks, matching the usual Spearman convention."""

    return pd.Series(values).rank(method="average").to_numpy(dtype=float)


def pearson(x: np.ndarray, y: np.ndarray) -> float:
    """Return the Pearson correlation for two equal-length vectors."""

    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if x.size != y.size or x.size < 2:
        raise ValueError("Pearson correlation requires two vectors of equal length.")
    x_centered = x - x.mean()
    y_centered = y - y.mean()
    denominator = sqrt(np.dot(x_centered, x_centered) * np.dot(y_centered, y_centered))
    if denominator == 0:
        return float("nan")
    return float(np.dot(x_centered, y_centered) / denominator)


def spearman(x: np.ndarray, y: np.ndarray) -> float:
    """Return the Spearman rank correlation."""

    return pearson(rank_average(x), rank_average(y))


def _standardize(values: np.ndarray) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    centered = values - values.mean(axis=0)
    scale = centered.std(axis=0, ddof=0)
    scale = np.where(scale == 0, 1.0, scale)
    return centered / scale


def _normal_ppf(probability: float) -> float:
    clipped = min(max(probability, 1e-12), 1.0 - 1e-12)
    return NormalDist().inv_cdf(clipped)


def fisher_confidence_interval(
    coefficient: float, n: int, n_controls: int = 0, confidence: float = 0.95
) -> tuple[float, float]:
    """Approximate a correlation CI with the Fisher z transformation."""

    if not np.isfinite(coefficient) or n - n_controls - 3 <= 0:
        return float("nan"), float("nan")
    bounded = min(max(coefficient, -0.999999), 0.999999)
    z_value = np.arctanh(bounded)
    standard_error = 1.0 / sqrt(n - n_controls - 3)
    critical = _normal_ppf(0.5 + confidence / 2.0)
    return (
        float(np.tanh(z_value - critical * standard_error)),
        float(np.tanh(z_value + critical * standard_error)),
    )


def holm_adjust(p_values: Iterable[float]) -> np.ndarray:
    """Holm family-wise error adjustment."""

    values = np.asarray(list(p_values), dtype=float)
    count = values.size
    if count == 0:
        return values
    order = np.argsort(values)
    adjusted = np.empty(count, dtype=float)
    running = 0.0
    for rank, index in enumerate(order):
        candidate = min(1.0, (count - rank) * values[index])
        running = max(running, candidate)
        adjusted[index] = running
    return adjusted


def permutation_correlations(
    data: pd.DataFrame,
    n_permutations: int,
    seed: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Return observed and permutation p-values for Pearson and Spearman."""

    feature_values = data.loc[:, list(FEATURES)].to_numpy(dtype=float)
    quality_values = data.loc[:, QUALITY].to_numpy(dtype=float)
    ranked_features = np.column_stack(
        [rank_average(feature_values[:, index]) for index in range(feature_values.shape[1])]
    )
    ranked_quality = rank_average(quality_values)

    standardized_features = _standardize(feature_values)
    standardized_quality = _standardize(quality_values)
    standardized_ranked_features = _standardize(ranked_features)
    standardized_ranked_quality = _standardize(ranked_quality)

    observed_pearson = np.array(
        [pearson(feature_values[:, i], quality_values) for i in range(len(FEATURES))]
    )
    observed_spearman = np.array(
        [pearson(ranked_features[:, i], ranked_quality) for i in range(len(FEATURES))]
    )
    pearson_extreme = np.zeros(len(FEATURES), dtype=np.int64)
    spearman_extreme = np.zeros(len(FEATURES), dtype=np.int64)
    denominator = feature_values.shape[0] - 1
    random_generator = np.random.default_rng(seed)

    for _ in range(n_permutations):
        permutation = random_generator.permutation(feature_values.shape[0])
        null_pearson = (
            standardized_features.T @ standardized_quality[permutation]
        ) / denominator
        null_spearman = (
            standardized_ranked_features.T @ standardized_ranked_quality[permutation]
        ) / denominator
        pearson_extreme += np.abs(null_pearson) >= np.abs(observed_pearson) - 1e-12
        spearman_extreme += np.abs(null_spearman) >= np.abs(observed_spearman) - 1e-12

    pearson_p = (pearson_extreme + 1.0) / (n_permutations + 1.0)
    spearman_p = (spearman_extreme + 1.0) / (n_permutations + 1.0)
    return observed_pearson, observed_spearman, pearson_p, spearman_p


def quality_correlation_table(
    data: pd.DataFrame, config: AnalysisConfig
) -> pd.DataFrame:
    """Summarize feature-quality associations with CIs and Holm p-values."""

    observed_pearson, observed_spearman, pearson_p, spearman_p = (
        permutation_correlations(
            data,
            n_permutations=config.n_permutations,
            seed=config.seed,
        )
    )
    rows: list[dict[str, float | str | int]] = []
    for index, feature in enumerate(FEATURES):
        pearson_ci = fisher_confidence_interval(observed_pearson[index], len(data))
        spearman_ci = fisher_confidence_interval(observed_spearman[index], len(data))
        rows.append(
            {
                "feature": feature,
                "n": len(data),
                "pearson_r": observed_pearson[index],
                "pearson_ci_low": pearson_ci[0],
                "pearson_ci_high": pearson_ci[1],
                "pearson_p_perm": pearson_p[index],
                "pearson_p_holm": holm_adjust(pearson_p)[index],
                "spearman_rho": observed_spearman[index],
                "spearman_ci_low": spearman_ci[0],
                "spearman_ci_high": spearman_ci[1],
                "spearman_p_perm": spearman_p[index],
                "spearman_p_holm": holm_adjust(spearman_p)[index],
                "spearman_minus_pearson": (
                    observed_spearman[index] - observed_pearson[index]
                ),
            }
        )
    return pd.DataFrame(rows).sort_values(
        "spearman_rho", key=lambda values: values.abs(), ascending=False
    )


def correlation_matrices(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return the 12 x 12 Pearson and Spearman matrices."""

    selected = data.loc[:, list(FEATURES) + [QUALITY]]
    return selected.corr(method="pearson"), selected.corr(method="spearman")


def largest_method_differences(
    pearson_matrix: pd.DataFrame, spearman_matrix: pd.DataFrame, top_n: int = 3
) -> pd.DataFrame:
    """Return feature pairs with the largest absolute Pearson-Spearman gap."""

    rows: list[dict[str, float | str]] = []
    for first, second in combinations(FEATURES, 2):
        pearson_value = float(pearson_matrix.loc[first, second])
        spearman_value = float(spearman_matrix.loc[first, second])
        rows.append(
            {
                "feature_1": first,
                "feature_2": second,
                "pearson_r": pearson_value,
                "spearman_rho": spearman_value,
                "spearman_minus_pearson": spearman_value - pearson_value,
                "absolute_difference": abs(spearman_value - pearson_value),
            }
        )
    return (
        pd.DataFrame(rows)
        .sort_values("absolute_difference", ascending=False)
        .head(top_n)
        .reset_index(drop=True)
    )


def _residualize(values: np.ndarray, controls: np.ndarray) -> np.ndarray:
    design = np.column_stack([np.ones(len(controls)), controls])
    coefficients, *_ = np.linalg.lstsq(design, values, rcond=None)
    return values - design @ coefficients


def partial_correlation_table(
    data: pd.DataFrame, config: AnalysisConfig
) -> pd.DataFrame:
    """Control alcohol and recompute feature-quality associations."""

    feature_values = data.loc[:, list(FEATURES)].to_numpy(dtype=float)
    quality_values = data.loc[:, QUALITY].to_numpy(dtype=float)
    alcohol_values = data.loc[:, ALCOHOL].to_numpy(dtype=float)
    ranked_features = np.column_stack(
        [rank_average(feature_values[:, index]) for index in range(feature_values.shape[1])]
    )
    ranked_quality = rank_average(quality_values)
    ranked_alcohol = rank_average(alcohol_values)

    pearson_residuals = np.column_stack(
        [
            _residualize(feature_values[:, index], alcohol_values)
            for index in range(feature_values.shape[1])
        ]
    )
    rank_residuals = np.column_stack(
        [
            _residualize(ranked_features[:, index], ranked_alcohol)
            for index in range(len(FEATURES))
        ]
    )
    quality_residual = _residualize(quality_values, alcohol_values)
    ranked_quality_residual = _residualize(ranked_quality, ranked_alcohol)

    observed_pearson = np.array(
        [
            pearson(pearson_residuals[:, index], quality_residual)
            for index in range(len(FEATURES))
        ]
    )
    observed_spearman = np.array(
        [
            pearson(rank_residuals[:, index], ranked_quality_residual)
            for index in range(len(FEATURES))
        ]
    )

    pearson_z = _standardize(pearson_residuals)
    rank_z = _standardize(rank_residuals)
    quality_z = _standardize(quality_residual)
    ranked_quality_z = _standardize(ranked_quality_residual)
    denominator = len(data) - 1
    pearson_extreme = np.zeros(len(FEATURES), dtype=np.int64)
    spearman_extreme = np.zeros(len(FEATURES), dtype=np.int64)
    random_generator = np.random.default_rng(config.seed + 101)
    for _ in range(config.n_permutations):
        permutation = random_generator.permutation(len(data))
        null_pearson = (pearson_z.T @ quality_z[permutation]) / denominator
        null_spearman = (rank_z.T @ ranked_quality_z[permutation]) / denominator
        pearson_extreme += np.abs(null_pearson) >= np.abs(observed_pearson) - 1e-12
        spearman_extreme += np.abs(null_spearman) >= np.abs(observed_spearman) - 1e-12

    pearson_p = (pearson_extreme + 1.0) / (config.n_permutations + 1.0)
    spearman_p = (spearman_extreme + 1.0) / (config.n_permutations + 1.0)
    pearson_holm = holm_adjust(pearson_p)
    spearman_holm = holm_adjust(spearman_p)
    rows: list[dict[str, float | str | int]] = []
    for index, feature in enumerate(FEATURES):
        if feature == ALCOHOL:
            continue
        pearson_ci = fisher_confidence_interval(
            observed_pearson[index], len(data), n_controls=1
        )
        spearman_ci = fisher_confidence_interval(
            observed_spearman[index], len(data), n_controls=1
        )
        rows.append(
            {
                "feature": feature,
                "control": ALCOHOL,
                "n": len(data),
                "partial_pearson_r": observed_pearson[index],
                "partial_pearson_ci_low": pearson_ci[0],
                "partial_pearson_ci_high": pearson_ci[1],
                "partial_pearson_p_perm": pearson_p[index],
                "partial_pearson_p_holm": pearson_holm[index],
                "partial_spearman_rho": observed_spearman[index],
                "partial_spearman_ci_low": spearman_ci[0],
                "partial_spearman_ci_high": spearman_ci[1],
                "partial_spearman_p_perm": spearman_p[index],
                "partial_spearman_p_holm": spearman_holm[index],
            }
        )
    return pd.DataFrame(rows).sort_values(
        "partial_spearman_rho",
        key=lambda values: values.abs(),
        ascending=False,
    )


def variance_inflation_factors(data: pd.DataFrame) -> pd.DataFrame:
    """Calculate VIF for each predictor using the other ten predictors."""

    predictors = data.loc[:, list(FEATURES)].to_numpy(dtype=float)
    rows: list[dict[str, float | str | bool]] = []
    for index, feature in enumerate(FEATURES):
        target = predictors[:, index]
        others = np.delete(predictors, index, axis=1)
        design = np.column_stack([np.ones(len(others)), others])
        coefficients, *_ = np.linalg.lstsq(design, target, rcond=None)
        predictions = design @ coefficients
        residual_sum = np.square(target - predictions).sum()
        total_sum = np.square(target - target.mean()).sum()
        r_squared = 1.0 - residual_sum / total_sum
        vif = float("inf") if r_squared >= 1.0 else 1.0 / (1.0 - r_squared)
        rows.append(
            {
                "feature": feature,
                "vif": vif,
                "tolerance": 0.0 if np.isinf(vif) else 1.0 / vif,
                "r_squared_with_other_predictors": r_squared,
                "vif_gt_5": bool(vif > 5.0),
            }
        )
    return pd.DataFrame(rows).sort_values("vif", ascending=False).reset_index(drop=True)


def _bootstrap_bca_mean(
    values: np.ndarray,
    n_bootstrap: int,
    random_generator: np.random.Generator,
) -> tuple[float, float]:
    """Return a 95% BCa bootstrap interval for a sample mean."""

    values = np.asarray(values, dtype=float)
    count = values.size
    observed = float(values.mean())
    boot_indices = random_generator.integers(0, count, size=(n_bootstrap, count))
    bootstrap_means = values[boot_indices].mean(axis=1)
    jackknife_means = np.array(
        [np.delete(values, index).mean() for index in range(count)]
    )
    jackknife_average = jackknife_means.mean()
    numerator = np.power(jackknife_average - jackknife_means, 3).sum()
    denominator = 6.0 * np.power(
        np.square(jackknife_average - jackknife_means).sum(), 1.5
    )
    acceleration = 0.0 if denominator == 0 else numerator / denominator
    proportion_less = np.clip(np.mean(bootstrap_means < observed), 1e-12, 1 - 1e-12)
    bias_correction = _normal_ppf(float(proportion_less))
    alpha = 0.05
    lower_alpha = _normal_ppf(alpha / 2.0)
    upper_alpha = _normal_ppf(1.0 - alpha / 2.0)
    denominator_lower = 1.0 - acceleration * (bias_correction + lower_alpha)
    denominator_upper = 1.0 - acceleration * (bias_correction + upper_alpha)
    adjusted_lower = _normal_ppf(
        float(
            NormalDist().cdf(
                bias_correction
                + (bias_correction + lower_alpha) / denominator_lower
            )
        )
    )
    adjusted_upper = _normal_ppf(
        float(
            NormalDist().cdf(
                bias_correction
                + (bias_correction + upper_alpha) / denominator_upper
            )
        )
    )
    lower = float(np.quantile(bootstrap_means, NormalDist().cdf(adjusted_lower)))
    upper = float(np.quantile(bootstrap_means, NormalDist().cdf(adjusted_upper)))
    return lower, upper


def alcohol_deciles(
    data: pd.DataFrame, config: AnalysisConfig
) -> pd.DataFrame:
    """Summarize quality across equal-frequency alcohol deciles."""

    working = data.loc[:, [ALCOHOL, QUALITY]].copy()
    working["alcohol_decile"] = (
        pd.qcut(
            working[ALCOHOL],
            q=10,
            labels=False,
            duplicates="drop",
        )
        + 1
    )
    random_generator = np.random.default_rng(config.seed + 202)
    rows: list[dict[str, float | int]] = []
    for decile, group in working.groupby("alcohol_decile", sort=True):
        values = group[QUALITY].to_numpy(dtype=float)
        lower, upper = _bootstrap_bca_mean(
            values, config.n_bootstrap, random_generator
        )
        rows.append(
            {
                "alcohol_decile": int(decile),
                "n": len(group),
                "alcohol_min": float(group[ALCOHOL].min()),
                "alcohol_mean": float(group[ALCOHOL].mean()),
                "alcohol_max": float(group[ALCOHOL].max()),
                "quality_mean": float(values.mean()),
                "quality_median": float(np.median(values)),
                "quality_ci_low": lower,
                "quality_ci_high": upper,
                "high_quality_rate": float((values >= 7).mean()),
            }
        )
    return pd.DataFrame(rows)


def _tricube_weights(distances: np.ndarray, bandwidth: float) -> np.ndarray:
    scaled = distances / bandwidth
    weights = np.where(scaled < 1.0, np.power(1.0 - np.power(scaled, 3), 3), 0.0)
    return weights


def lowess_curve(
    x: np.ndarray,
    y: np.ndarray,
    fraction: float = 0.6,
    grid_size: int = 200,
) -> tuple[np.ndarray, np.ndarray]:
    """Fit a local-linear smoother equivalent to a LOWESS span of 0.6."""

    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    order = np.argsort(x)
    x = x[order]
    y = y[order]
    grid = np.linspace(float(x.min()), float(x.max()), grid_size)
    neighbor_count = min(len(x), max(3, ceil(fraction * len(x))))
    fitted = np.empty_like(grid)
    for index, location in enumerate(grid):
        distances = np.abs(x - location)
        bandwidth = np.partition(distances, neighbor_count - 1)[neighbor_count - 1]
        bandwidth = max(float(bandwidth), 1e-9)
        weights = _tricube_weights(distances, bandwidth)
        design = np.column_stack([np.ones(len(x)), x - location])
        weighted_design = design * np.sqrt(weights)[:, None]
        weighted_response = y * np.sqrt(weights)
        coefficients, *_ = np.linalg.lstsq(
            weighted_design, weighted_response, rcond=None
        )
        fitted[index] = coefficients[0]
    return grid, fitted


def wilson_interval(successes: int, total: int, z_value: float = 1.959964) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion."""

    if total == 0:
        return float("nan"), float("nan")
    proportion = successes / total
    denominator = 1.0 + z_value**2 / total
    center = (proportion + z_value**2 / (2.0 * total)) / denominator
    margin = (
        z_value
        * sqrt(
            proportion * (1.0 - proportion) / total
            + z_value**2 / (4.0 * total**2)
        )
        / denominator
    )
    return center - margin, center + margin


def fisher_exact_two_sided(a: int, b: int, c: int, d: int) -> float:
    """Return Fisher's exact two-sided p-value for a 2 x 2 table."""

    row_one = a + b
    row_two = c + d
    column_one = a + c
    total = row_one + row_two
    minimum = max(0, column_one - row_two)
    maximum = min(row_one, column_one)

    def log_probability(first_cell: int) -> float:
        return (
            lgamma(row_one + 1)
            - lgamma(first_cell + 1)
            - lgamma(row_one - first_cell + 1)
            + lgamma(row_two + 1)
            - lgamma(column_one - first_cell + 1)
            - lgamma(row_two - column_one + first_cell + 1)
            - lgamma(total + 1)
            + lgamma(column_one + 1)
            + lgamma(total - column_one + 1)
        )

    observed_log_probability = log_probability(a)
    tail_log_probabilities = [
        log_probability(first_cell)
        for first_cell in range(minimum, maximum + 1)
        if log_probability(first_cell) <= observed_log_probability + 1e-12
    ]
    maximum_log_probability = max(tail_log_probabilities)
    p_value = exp(maximum_log_probability) * sum(
        exp(value - maximum_log_probability) for value in tail_log_probabilities
    )
    return float(min(1.0, p_value))


def threshold_comparison(
    data: pd.DataFrame,
    config: AnalysisConfig,
    *,
    dataset_label: str,
) -> tuple[dict[str, float | int | str], dict[str, np.ndarray]]:
    """Compare high-quality rates on either side of the alcohol threshold."""

    below = data.loc[data[ALCOHOL] <= config.threshold, QUALITY].to_numpy(dtype=float)
    above = data.loc[data[ALCOHOL] > config.threshold, QUALITY].to_numpy(dtype=float)
    if below.size == 0 or above.size == 0:
        raise ValueError("Both sides of the alcohol threshold must contain observations.")

    below_high = int((below >= 7).sum())
    above_high = int((above >= 7).sum())
    below_rate = below_high / below.size
    above_rate = above_high / above.size
    overall_high = below_high + above_high
    overall_rate = overall_high / (below.size + above.size)
    observed_difference = above_rate - below_rate
    below_wilson = wilson_interval(below_high, below.size)
    above_wilson = wilson_interval(above_high, above.size)

    random_generator = np.random.default_rng(config.seed + 303)
    bootstrap_differences = np.empty(config.n_bootstrap, dtype=float)
    for index in range(config.n_bootstrap):
        below_sample = random_generator.choice(below, size=below.size, replace=True) >= 7
        above_sample = random_generator.choice(above, size=above.size, replace=True) >= 7
        bootstrap_differences[index] = above_sample.mean() - below_sample.mean()
    bootstrap_lower, bootstrap_upper = np.quantile(
        bootstrap_differences, [0.025, 0.975]
    )

    pooled = np.concatenate([below, above]) >= 7
    permutation_extreme = 0
    for _ in range(config.n_permutations):
        permutation = random_generator.permutation(pooled.size)
        permuted_below = pooled[permutation[: below.size]]
        permuted_above = pooled[permutation[below.size :]]
        difference = permuted_above.mean() - permuted_below.mean()
        if abs(difference) >= abs(observed_difference) - 1e-12:
            permutation_extreme += 1
    permutation_p = (permutation_extreme + 1.0) / (config.n_permutations + 1.0)
    fisher_p = fisher_exact_two_sided(
        below_high,
        below.size - below_high,
        above_high,
        above.size - above_high,
    )

    result: dict[str, float | int | str] = {
        "dataset": dataset_label,
        "threshold_pct_vol": config.threshold,
        "n_at_or_below": int(below.size),
        "high_quality_at_or_below": below_high,
        "rate_at_or_below": below_rate,
        "wilson_low_at_or_below": below_wilson[0],
        "wilson_high_at_or_below": below_wilson[1],
        "n_above": int(above.size),
        "high_quality_above": above_high,
        "rate_above": above_rate,
        "wilson_low_above": above_wilson[0],
        "wilson_high_above": above_wilson[1],
        "overall_high_quality": overall_high,
        "overall_high_quality_rate": overall_rate,
        "difference_vs_overall_pp": 100.0 * (above_rate - overall_rate),
        "difference_pp": 100.0 * observed_difference,
        "bootstrap_ci_low_pp": 100.0 * bootstrap_lower,
        "bootstrap_ci_high_pp": 100.0 * bootstrap_upper,
        "permutation_p": permutation_p,
        "fisher_exact_p": fisher_p,
    }
    arrays = {
        "below": below,
        "above": above,
        "bootstrap_differences": bootstrap_differences,
    }
    return result, arrays


def pca_summary(
    data: pd.DataFrame, explained_components: int = 5
) -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    """Return a descriptive standardized PCA of the eleven predictors."""

    values = data.loc[:, list(FEATURES)].to_numpy(dtype=float)
    standardized = _standardize(values)
    left_vectors, singular_values, right_vectors = np.linalg.svd(
        standardized, full_matrices=False
    )
    scores = left_vectors * singular_values
    explained = np.square(singular_values) / np.square(singular_values).sum()
    table = pd.DataFrame(
        {
            "component": np.arange(1, explained_components + 1),
            "explained_variance_fraction": explained[:explained_components],
            "explained_variance_percent": 100.0 * explained[:explained_components],
        }
    )
    loading_arrows = (
        right_vectors[:2].T * singular_values[:2] / sqrt(len(data) - 1)
    )
    return table, scores[:, :2], loading_arrows


def key_robustness_table(
    raw_quality: pd.DataFrame,
    deduplicated_quality: pd.DataFrame,
    raw_threshold: dict[str, float | int | str],
    deduplicated_threshold: dict[str, float | int | str],
) -> pd.DataFrame:
    """Compare headline associations between raw and de-duplicated data."""

    key_features = ("alcohol", "volatile acidity", "sulphates", "citric acid")
    rows: list[dict[str, float | str | bool]] = []
    for feature in key_features:
        raw_row = raw_quality.loc[raw_quality["feature"] == feature].iloc[0]
        deduplicated_row = deduplicated_quality.loc[
            deduplicated_quality["feature"] == feature
        ].iloc[0]
        for label, column in (
            ("Pearson r", "pearson_r"),
            ("Spearman rho", "spearman_rho"),
        ):
            raw_value = float(raw_row[column])
            deduplicated_value = float(deduplicated_row[column])
            delta = deduplicated_value - raw_value
            rows.append(
                {
                    "comparison": f"{feature} vs quality",
                    "estimate": label,
                    "raw_value": raw_value,
                    "dedup_value": deduplicated_value,
                    "delta_dedup_minus_raw": delta,
                    "unit": "correlation",
                    "stability_tolerance": 0.02,
                    "stable_within_tolerance": abs(delta) <= 0.02,
                }
            )
    for label, unit, tolerance, raw_value, deduplicated_value in (
        (
            "high-score rate above 11.5 %vol",
            "proportion",
            0.02,
            float(raw_threshold["rate_above"]),
            float(deduplicated_threshold["rate_above"]),
        ),
        (
            "high-score rate difference (pp)",
            "percentage points",
            2.0,
            float(raw_threshold["difference_pp"]),
            float(deduplicated_threshold["difference_pp"]),
        ),
        (
            "overall high-score rate",
            "proportion",
            0.02,
            float(raw_threshold["overall_high_quality_rate"]),
            float(deduplicated_threshold["overall_high_quality_rate"]),
        ),
    ):
        delta = deduplicated_value - raw_value
        rows.append(
            {
                "comparison": "threshold contrast",
                "estimate": label,
                "raw_value": raw_value,
                "dedup_value": deduplicated_value,
                "delta_dedup_minus_raw": delta,
                "unit": unit,
                "stability_tolerance": tolerance,
                "stable_within_tolerance": abs(delta) <= tolerance,
            }
        )
    return pd.DataFrame(rows)


def run_all_analyses(
    raw_data: pd.DataFrame,
    config: AnalysisConfig,
) -> dict[str, object]:
    """Run the complete WP3 analysis and return tables and plot inputs."""

    deduplicated = deduplicate_wines(raw_data)
    if len(raw_data) - len(deduplicated) != 240:
        raise ValueError(
            "Expected 240 exact duplicate red-wine records in the UCI file."
        )

    pearson_matrix, spearman_matrix = correlation_matrices(deduplicated)
    deduplicated_quality = quality_correlation_table(deduplicated, config)
    raw_quality = quality_correlation_table(raw_data, config)
    method_differences = largest_method_differences(
        pearson_matrix, spearman_matrix
    )
    partial = partial_correlation_table(deduplicated, config)
    vif = variance_inflation_factors(deduplicated)
    deciles = alcohol_deciles(deduplicated, config)
    lowess_x, lowess_y = lowess_curve(
        deduplicated[ALCOHOL].to_numpy(dtype=float),
        deduplicated[QUALITY].to_numpy(dtype=float),
        fraction=config.lowess_fraction,
    )
    deduplicated_threshold, threshold_arrays = threshold_comparison(
        deduplicated,
        config,
        dataset_label="deduplicated",
    )
    raw_threshold, _ = threshold_comparison(
        raw_data,
        config,
        dataset_label="raw",
    )
    robustness = key_robustness_table(
        raw_quality,
        deduplicated_quality,
        raw_threshold,
        deduplicated_threshold,
    )
    pca, pca_scores, pca_loadings = pca_summary(deduplicated)

    return {
        "raw_data": raw_data,
        "deduplicated_data": deduplicated,
        "pearson_matrix": pearson_matrix,
        "spearman_matrix": spearman_matrix,
        "quality_correlations": deduplicated_quality,
        "raw_quality_correlations": raw_quality,
        "method_differences": method_differences,
        "partial_correlations": partial,
        "vif": vif,
        "deciles": deciles,
        "lowess_x": lowess_x,
        "lowess_y": lowess_y,
        "threshold": deduplicated_threshold,
        "raw_threshold": raw_threshold,
        "threshold_arrays": threshold_arrays,
        "robustness": robustness,
        "pca": pca,
        "pca_scores": pca_scores,
        "pca_loadings": pca_loadings,
        "n_raw": len(raw_data),
        "n_deduplicated": len(deduplicated),
    }


def save_tables(results: dict[str, object], output_directory: str | object) -> None:
    """Write all machine-readable WP3 tables."""

    from pathlib import Path

    output_path = Path(output_directory)
    output_path.mkdir(parents=True, exist_ok=True)
    table_mapping: dict[str, pd.DataFrame] = {
        "corr_pearson_dedup.csv": results["pearson_matrix"],  # type: ignore[arg-type]
        "corr_spearman_dedup.csv": results["spearman_matrix"],  # type: ignore[arg-type]
        "corr_quality_dedup.csv": results["quality_correlations"],  # type: ignore[arg-type]
        "corr_quality_raw.csv": results["raw_quality_correlations"],  # type: ignore[arg-type]
        "corr_top_method_differences.csv": results["method_differences"],  # type: ignore[arg-type]
        "partial_corr_control_alcohol.csv": results["partial_correlations"],  # type: ignore[arg-type]
        "vif.csv": results["vif"],  # type: ignore[arg-type]
        "alcohol_deciles.csv": results["deciles"],  # type: ignore[arg-type]
        "threshold_tests.csv": pd.DataFrame(
            [results["threshold"], results["raw_threshold"]]
        ),
        "robustness_raw_vs_dedup.csv": results["robustness"],  # type: ignore[arg-type]
        "pca_explained_variance.csv": results["pca"],  # type: ignore[arg-type]
    }
    matrix_tables = {
        "corr_pearson_dedup.csv",
        "corr_spearman_dedup.csv",
    }
    for file_name, table in table_mapping.items():
        table.to_csv(output_path / file_name, index=file_name in matrix_tables)


def results_as_json(results: dict[str, object]) -> dict[str, object]:
    """Convert the headline quantities into JSON-serializable values."""

    threshold = results["threshold"]
    raw_threshold = results["raw_threshold"]
    quality = results["quality_correlations"]
    partial = results["partial_correlations"]
    vif = results["vif"]
    deciles = results["deciles"]
    pca = results["pca"]
    assert isinstance(threshold, dict)
    assert isinstance(raw_threshold, dict)
    assert isinstance(quality, pd.DataFrame)
    assert isinstance(partial, pd.DataFrame)
    assert isinstance(vif, pd.DataFrame)
    assert isinstance(deciles, pd.DataFrame)
    assert isinstance(pca, pd.DataFrame)
    alcohol_row = quality.loc[quality["feature"] == "alcohol"].iloc[0]
    volatile_row = quality.loc[quality["feature"] == "volatile acidity"].iloc[0]
    sulphate_row = quality.loc[quality["feature"] == "sulphates"].iloc[0]
    partial_sulphate = partial.loc[partial["feature"] == "sulphates"].iloc[0]
    partial_citric = partial.loc[partial["feature"] == "citric acid"].iloc[0]
    highest_vif = vif.iloc[0]
    return {
        "n_raw": results["n_raw"],
        "n_deduplicated": results["n_deduplicated"],
        "alcohol_spearman": float(alcohol_row["spearman_rho"]),
        "alcohol_pearson": float(alcohol_row["pearson_r"]),
        "volatile_acidity_spearman": float(volatile_row["spearman_rho"]),
        "volatile_acidity_pearson": float(volatile_row["pearson_r"]),
        "sulphates_spearman": float(sulphate_row["spearman_rho"]),
        "sulphates_pearson": float(sulphate_row["pearson_r"]),
        "sulphates_partial_spearman": float(
            partial_sulphate["partial_spearman_rho"]
        ),
        "citric_partial_spearman": float(partial_citric["partial_spearman_rho"]),
        "highest_vif_feature": str(highest_vif["feature"]),
        "highest_vif": float(highest_vif["vif"]),
        "threshold_rate_at_or_below": float(threshold["rate_at_or_below"]),
        "threshold_rate_above": float(threshold["rate_above"]),
        "threshold_overall_rate": float(threshold["overall_high_quality_rate"]),
        "threshold_difference_vs_overall_pp": float(
            threshold["difference_vs_overall_pp"]
        ),
        "threshold_difference_pp": float(threshold["difference_pp"]),
        "threshold_bootstrap_ci_low_pp": float(threshold["bootstrap_ci_low_pp"]),
        "threshold_bootstrap_ci_high_pp": float(threshold["bootstrap_ci_high_pp"]),
        "threshold_permutation_p": float(threshold["permutation_p"]),
        "threshold_fisher_p": float(threshold["fisher_exact_p"]),
        "raw_threshold_difference_pp": float(raw_threshold["difference_pp"]),
        "decile_quality_min": float(deciles["quality_mean"].min()),
        "decile_quality_max": float(deciles["quality_mean"].max()),
        "pc1_explained_percent": float(pca.iloc[0]["explained_variance_percent"]),
        "pc2_explained_percent": float(pca.iloc[1]["explained_variance_percent"]),
    }
