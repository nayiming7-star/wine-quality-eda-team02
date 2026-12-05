"""Publication-ready figures for the Wine Quality WP3 deliverable."""

from __future__ import annotations

from pathlib import Path
from typing import Mapping

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle

from .wp3_analysis import DISPLAY_NAMES, FEATURES, QUALITY


BLUE = "#0072B2"
ORANGE = "#D55E00"
GREEN = "#009E73"
PINK = "#CC79A7"
YELLOW = "#E69F00"
SKY = "#56B4E9"
INK = "#222222"
MID_GREY = "#666666"
LIGHT_GREY = "#D9D9D9"
WHITE = "#FFFFFF"

CMAP = LinearSegmentedColormap.from_list(
    "wp3_orange_white_blue",
    [ORANGE, "#F7F7F7", BLUE],
)


def configure_matplotlib() -> None:
    """Apply the team visual standard."""

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 8,
            "axes.titlesize": 10,
            "axes.labelsize": 9,
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "legend.fontsize": 8,
            "text.color": INK,
            "axes.labelcolor": INK,
            "axes.edgecolor": MID_GREY,
            "axes.linewidth": 0.8,
            "xtick.color": INK,
            "ytick.color": INK,
            "figure.facecolor": WHITE,
            "axes.facecolor": WHITE,
            "savefig.facecolor": WHITE,
            "savefig.dpi": 300,
            "savefig.bbox": "tight",
            "axes.grid": False,
        }
    )


def save_correlation_heatmap(
    pearson_matrix: pd.DataFrame,
    spearman_matrix: pd.DataFrame,
    method_differences: pd.DataFrame,
    output_path: Path,
) -> None:
    """Combine Pearson and Spearman matrices in one lower/upper triangle."""

    labels = list(FEATURES) + [QUALITY]
    pearson_values = pearson_matrix.loc[labels, labels].to_numpy(dtype=float)
    spearman_values = spearman_matrix.loc[labels, labels].to_numpy(dtype=float)
    combined = np.where(
        np.triu(np.ones_like(pearson_values, dtype=bool), k=1),
        pearson_values,
        spearman_values,
    )
    np.fill_diagonal(combined, 1.0)

    figure, axis = plt.subplots(figsize=(6.8, 5.15))
    image = axis.imshow(
        combined,
        cmap=CMAP,
        vmin=-1.0,
        vmax=1.0,
        aspect="equal",
    )
    tick_labels = [DISPLAY_NAMES[label] for label in labels]
    axis.set_xticks(np.arange(len(labels)), tick_labels, rotation=48, ha="right")
    axis.set_yticks(np.arange(len(labels)), tick_labels)
    axis.tick_params(length=0, pad=2)
    axis.set_xticks(np.arange(-0.5, len(labels), 1), minor=True)
    axis.set_yticks(np.arange(-0.5, len(labels), 1), minor=True)
    axis.grid(which="minor", color=WHITE, linewidth=0.7)
    axis.tick_params(which="minor", bottom=False, left=False)

    quality_index = labels.index(QUALITY)
    for feature_index, feature in enumerate(FEATURES):
        upper_value = combined[feature_index, quality_index]
        lower_value = combined[quality_index, feature_index]
        axis.text(
            quality_index,
            feature_index,
            f"{upper_value:.2f}",
            ha="center",
            va="center",
            fontsize=5.2,
            color=WHITE if abs(upper_value) > 0.55 else INK,
        )
        axis.text(
            feature_index,
            quality_index,
            f"{lower_value:.2f}",
            ha="center",
            va="center",
            fontsize=5.2,
            color=WHITE if abs(lower_value) > 0.55 else INK,
        )

    for _, row in method_differences.iterrows():
        first = labels.index(str(row["feature_1"]))
        second = labels.index(str(row["feature_2"]))
        low, high = sorted((first, second))
        for x_index, y_index in ((high, low), (low, high)):
            axis.add_patch(
                Rectangle(
                    (x_index - 0.5, y_index - 0.5),
                    1.0,
                    1.0,
                    fill=False,
                    edgecolor=INK,
                    linewidth=0.9,
                    linestyle=(0, (2, 1.4)),
                )
            )

    axis.set_title(
        "Alcohol and volatile acidity show the strongest quality associations",
        loc="left",
        pad=28,
        fontweight="bold",
    )
    axis.text(
        0.0,
        1.005,
        "Pearson | upper triangle",
        transform=axis.transAxes,
        ha="left",
        va="bottom",
        fontsize=7,
        color=MID_GREY,
    )
    axis.text(
        1.0,
        1.005,
        "Spearman | lower triangle",
        transform=axis.transAxes,
        ha="right",
        va="bottom",
        fontsize=7,
        color=MID_GREY,
    )
    colorbar = figure.colorbar(image, ax=axis, fraction=0.035, pad=0.035)
    colorbar.set_label("Correlation coefficient", fontsize=8)
    colorbar.ax.tick_params(labelsize=7, length=2)
    figure.text(
        0.02,
        0.018,
        "Dashed cells mark the three feature pairs with the largest Pearson-Spearman gap "
        f"(n = {int(round(pearson_matrix.attrs.get('n', 1359))):,}).",
        fontsize=6.5,
        color=MID_GREY,
        ha="left",
    )
    figure.subplots_adjust(left=0.23, right=0.88, bottom=0.27, top=0.84)
    figure.savefig(output_path, dpi=300)
    plt.close(figure)


def save_threshold_figure(
    data: pd.DataFrame,
    deciles: pd.DataFrame,
    lowess_x: np.ndarray,
    lowess_y: np.ndarray,
    threshold_results: Mapping[str, float | int | str],
    output_path: Path,
) -> None:
    """Plot decile uncertainty, LOWESS, and the 11.5 %vol contrast."""

    figure, (left, right) = plt.subplots(
        1,
        2,
        figsize=(6.55, 3.85),
        gridspec_kw={"width_ratios": (1.45, 0.75)},
    )
    left.errorbar(
        deciles["alcohol_mean"],
        deciles["quality_mean"],
        yerr=[
            deciles["quality_mean"] - deciles["quality_ci_low"],
            deciles["quality_ci_high"] - deciles["quality_mean"],
        ],
        fmt="o",
        markersize=4.2,
        capsize=2.4,
        linewidth=1.0,
        color=BLUE,
        ecolor=MID_GREY,
        label="Decile mean (95% BCa CI)",
        zorder=3,
    )
    left.plot(
        lowess_x,
        lowess_y,
        color=ORANGE,
        linewidth=1.6,
        label="LOWESS (span = 0.60)",
        zorder=2,
    )
    left.axvline(
        float(threshold_results["threshold_pct_vol"]),
        color=YELLOW,
        linewidth=1.4,
        linestyle="--",
        zorder=1,
    )
    left.text(
        float(threshold_results["threshold_pct_vol"]) + 0.08,
        3.15,
        "11.5 %vol",
        color=INK,
        fontsize=7,
        va="bottom",
    )
    left.set_xlabel("Alcohol (%vol)")
    left.set_ylabel("Taster score (points)")
    left.set_title("A  Quality is higher at higher alcohol deciles", loc="left")
    left.set_ylim(2.8, 8.1)
    left.grid(axis="y", color=LIGHT_GREY, linewidth=0.7, linestyle="--", alpha=0.7)
    left.legend(loc="upper left", frameon=False, handlelength=2.2)

    rates = np.array(
        [
            float(threshold_results["rate_at_or_below"]),
            float(threshold_results["rate_above"]),
        ]
    )
    lower = np.array(
        [
            rates[0] - float(threshold_results["wilson_low_at_or_below"]),
            rates[1] - float(threshold_results["wilson_low_above"]),
        ]
    )
    upper = np.array(
        [
            float(threshold_results["wilson_high_at_or_below"]) - rates[0],
            float(threshold_results["wilson_high_above"]) - rates[1],
        ]
    )
    positions = np.arange(2)
    bars = right.bar(
        positions,
        rates,
        width=0.62,
        color=[ORANGE, BLUE],
        edgecolor=WHITE,
        linewidth=0.7,
    )
    right.errorbar(
        positions,
        rates,
        yerr=np.vstack([lower, upper]),
        fmt="none",
        ecolor=INK,
        capsize=3,
        linewidth=0.9,
    )
    overall_rate = float(threshold_results["overall_high_quality_rate"])
    for bar, rate, upper_bound in zip(
        bars,
        rates,
        [
            float(threshold_results["wilson_high_at_or_below"]),
            float(threshold_results["wilson_high_above"]),
        ],
    ):
        if rate < overall_rate:
            label_x = bar.get_x() + bar.get_width() * 0.72
            label_y = rate / 2.0
            label_colour = WHITE
            vertical_alignment = "center"
        else:
            label_x = bar.get_x() + bar.get_width() / 2
            label_y = max(rate, upper_bound) + 0.018
            label_colour = INK
            vertical_alignment = "bottom"
        right.text(
            label_x,
            label_y,
            f"{100 * rate:.1f}%",
            ha="center",
            va=vertical_alignment,
            fontsize=7,
            fontweight="bold" if rate < overall_rate else "normal",
            color=label_colour,
        )
    right.axhline(
        overall_rate,
        color=YELLOW,
        linewidth=1.1,
        linestyle=":",
        zorder=1,
    )
    right.set_xticks(
        positions,
        (
            f"At or below\n11.5 %vol\n(n = {int(threshold_results['n_at_or_below']):,})",
            f"Above\n11.5 %vol\n(n = {int(threshold_results['n_above']):,})",
        ),
    )
    right.set_ylabel("Wines rated >= 7 (%)")
    right.set_ylim(0, 0.72)
    right.set_yticks(
        np.arange(0, 0.71, 0.1),
        [f"{int(value * 100)}" for value in np.arange(0, 0.71, 0.1)],
    )
    right.set_title("B  High-score share by threshold group", loc="left")
    right.grid(axis="y", color=LIGHT_GREY, linewidth=0.7, linestyle="--", alpha=0.7)
    right.text(
        0.5,
        0.655,
        (
            f"Difference: +{float(threshold_results['difference_pp']):.1f} pp\n"
            f"95% bootstrap CI {float(threshold_results['bootstrap_ci_low_pp']):.1f}"
            f" to {float(threshold_results['bootstrap_ci_high_pp']):.1f} pp"
        ),
        ha="center",
        va="center",
        fontsize=7,
        color=INK,
    )

    figure.suptitle(
        "Alcohol is associated with taster scores and a higher high-score share",
        x=0.01,
        ha="left",
        fontsize=10,
        fontweight="bold",
    )
    figure.text(
        0.01,
        0.01,
        f"Main analysis: n = {len(data):,} unique wines; dotted line = overall high-score "
        f"share ({100 * overall_rate:.1f}%). Error bars: 95% bootstrap or Wilson intervals.",
        fontsize=6.5,
        color=MID_GREY,
        ha="left",
    )
    figure.tight_layout(rect=(0, 0.06, 1, 0.94), w_pad=1.5)
    figure.savefig(output_path, dpi=300)
    plt.close(figure)


def save_pca_biplot(
    data: pd.DataFrame,
    scores: np.ndarray,
    loadings: np.ndarray,
    explained: pd.DataFrame,
    output_path: Path,
) -> None:
    """Plot a descriptive PCA biplot coloured by quality tier."""

    quality = data[QUALITY].to_numpy(dtype=float)
    colours = np.where(quality >= 7, BLUE, np.where(quality == 6, GREEN, ORANGE))
    figure, axis = plt.subplots(figsize=(6.55, 4.1))
    for label, colour, mask in (
        ("Low (<= 5)", ORANGE, quality <= 5),
        ("Medium (6)", GREEN, quality == 6),
        ("High (>= 7)", BLUE, quality >= 7),
    ):
        axis.scatter(
            scores[mask, 0],
            scores[mask, 1],
            s=10,
            alpha=0.55,
            color=colour,
            linewidth=0,
            label=f"{label}, n = {mask.sum():,}",
            zorder=2,
        )

    arrow_scale = 2.8 / max(float(np.abs(loadings).max()), 1e-9)
    label_positions = {
        "fixed acidity": (3.0, 1.12),
        "volatile acidity": (-1.58, -1.10),
        "citric acid": (2.90, 0.55),
        "residual sugar": (0.45, -1.45),
        "chlorides": (1.42, -0.68),
        "free sulfur dioxide": (-0.22, -2.25),
        "total sulfur dioxide": (0.35, -2.60),
        "density": (2.42, -1.35),
        "pH": (-2.65, 0.22),
        "sulphates": (1.64, 0.40),
        "alcohol": (-0.80, 2.02),
    }
    for index, feature in enumerate(FEATURES):
        x_value = loadings[index, 0] * arrow_scale
        y_value = loadings[index, 1] * arrow_scale
        axis.annotate(
            "",
            xy=(x_value, y_value),
            xytext=(0, 0),
            arrowprops={"arrowstyle": "-|>", "color": INK, "lw": 0.8},
            zorder=3,
        )
        label_x, label_y = label_positions[feature]
        axis.text(
            label_x,
            label_y,
            DISPLAY_NAMES[feature],
            fontsize=6.2,
            color=INK,
            ha="right"
            if feature
            in {
                "volatile acidity",
                "residual sugar",
                "free sulfur dioxide",
                "pH",
                "alcohol",
            }
            else "left",
            va="center",
            bbox={
                "boxstyle": "round,pad=0.15",
                "facecolor": WHITE,
                "edgecolor": "none",
                "alpha": 0.82,
            },
            zorder=4,
        )

    axis.axhline(0, color=LIGHT_GREY, linewidth=0.7, zorder=1)
    axis.axvline(0, color=LIGHT_GREY, linewidth=0.7, zorder=1)
    axis.set_xlabel(
        f"PC1 ({explained.iloc[0]['explained_variance_percent']:.1f}% of variance)"
    )
    axis.set_ylabel(
        f"PC2 ({explained.iloc[1]['explained_variance_percent']:.1f}% of variance)"
    )
    axis.set_title(
        "PCA shows broad overlap among quality tiers",
        loc="left",
        fontweight="bold",
    )
    axis.legend(loc="best", frameon=False, markerscale=1.3)
    axis.grid(color=LIGHT_GREY, linewidth=0.6, linestyle="--", alpha=0.55)
    figure.text(
        0.02,
        0.018,
        "Descriptive standardized PCA of the eleven physicochemical measurements; "
        "no predictive or clustering interpretation is intended.",
        fontsize=6.5,
        color=MID_GREY,
        ha="left",
    )
    figure.subplots_adjust(left=0.1, right=0.98, bottom=0.17, top=0.89)
    figure.savefig(output_path, dpi=300)
    plt.close(figure)


def save_all_figures(results: dict[str, object], output_directory: str | Path) -> None:
    """Generate every WP3 figure from computed analysis outputs."""

    configure_matplotlib()
    output_path = Path(output_directory)
    output_path.mkdir(parents=True, exist_ok=True)
    pearson = results["pearson_matrix"]
    spearman = results["spearman_matrix"]
    assert isinstance(pearson, pd.DataFrame)
    assert isinstance(spearman, pd.DataFrame)
    pearson.attrs["n"] = int(results["n_deduplicated"])

    save_correlation_heatmap(
        pearson,
        spearman,
        results["method_differences"],  # type: ignore[arg-type]
        output_path / "fig_corr_heatmap.png",
    )
    save_threshold_figure(
        results["deduplicated_data"],  # type: ignore[arg-type]
        results["deciles"],  # type: ignore[arg-type]
        results["lowess_x"],  # type: ignore[arg-type]
        results["lowess_y"],  # type: ignore[arg-type]
        results["threshold"],  # type: ignore[arg-type]
        output_path / "fig_threshold.png",
    )
    save_pca_biplot(
        results["deduplicated_data"],  # type: ignore[arg-type]
        results["pca_scores"],  # type: ignore[arg-type]
        results["pca_loadings"],  # type: ignore[arg-type]
        results["pca"],  # type: ignore[arg-type]
        output_path / "fig_pca_biplot.png",
    )
