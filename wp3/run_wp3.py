#!/usr/bin/env python
"""Run the Wine Quality correlation and threshold analysis."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.wp3_analysis import (
    AnalysisConfig,
    load_wine_data,
    results_as_json,
    run_all_analyses,
    save_tables,
)
from src.wp3_plots import save_all_figures


def parse_arguments() -> argparse.Namespace:
    """Parse command-line arguments with relative-path defaults."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data",
        type=Path,
        default=Path("data/raw/winequality-red.csv"),
        help="Path to the original semicolon-separated UCI red-wine file.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("outputs"),
        help="Directory for generated tables, figures, and key results.",
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--permutations", type=int, default=10_000)
    parser.add_argument("--bootstrap", type=int, default=10_000)
    return parser.parse_args()


def main() -> None:
    """Execute the analysis and report the headline findings."""

    arguments = parse_arguments()
    config = AnalysisConfig(
        seed=arguments.seed,
        n_permutations=arguments.permutations,
        n_bootstrap=arguments.bootstrap,
    )
    raw_data = load_wine_data(arguments.data)
    results = run_all_analyses(raw_data, config)

    tables_directory = arguments.output / "tables"
    figures_directory = arguments.output / "figures"
    save_tables(results, tables_directory)
    save_all_figures(results, figures_directory)

    summary = results_as_json(results)
    arguments.output.mkdir(parents=True, exist_ok=True)
    with (arguments.output / "key_results.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2, ensure_ascii=True)
        handle.write("\n")

    print(f"Raw rows: {summary['n_raw']:,}")
    print(f"De-duplicated rows: {summary['n_deduplicated']:,}")
    print(
        "Alcohol-quality Spearman rho: "
        f"{summary['alcohol_spearman']:.3f}"
    )
    print(
        "Volatile acidity-quality Spearman rho: "
        f"{summary['volatile_acidity_spearman']:.3f}"
    )
    print(
        "High-quality rate above 11.5 %vol: "
        f"{100 * summary['threshold_rate_above']:.1f}% versus "
        f"{100 * summary['threshold_rate_at_or_below']:.1f}% below/equal."
    )
    print(
        "Threshold difference: "
        f"{summary['threshold_difference_pp']:.1f} percentage points "
        f"(95% CI {summary['threshold_bootstrap_ci_low_pp']:.1f} to "
        f"{summary['threshold_bootstrap_ci_high_pp']:.1f})."
    )


if __name__ == "__main__":
    main()
