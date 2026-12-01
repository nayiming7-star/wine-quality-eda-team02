"""Unit tests for the reusable WP3 analysis helpers."""

from __future__ import annotations

import unittest

import numpy as np
import pandas as pd

from src.wp3_analysis import (
    FEATURES,
    fisher_confidence_interval,
    holm_adjust,
    key_robustness_table,
    pearson,
    spearman,
    variance_inflation_factors,
    wilson_interval,
)


class CorrelationTests(unittest.TestCase):
    def test_pearson_perfect_positive(self) -> None:
        self.assertAlmostEqual(pearson(np.array([1, 2, 3]), np.array([2, 4, 6])), 1.0)

    def test_spearman_handles_monotone_curve(self) -> None:
        self.assertAlmostEqual(
            spearman(np.array([1, 2, 3, 4]), np.array([1, 4, 9, 16])),
            1.0,
        )

    def test_fisher_interval_contains_estimate(self) -> None:
        lower, upper = fisher_confidence_interval(0.4, 100)
        self.assertLess(lower, 0.4)
        self.assertGreater(upper, 0.4)

    def test_holm_adjustment_is_monotone(self) -> None:
        adjusted = holm_adjust([0.01, 0.04, 0.03])
        self.assertTrue(np.all(adjusted >= np.array([0.01, 0.04, 0.03])))
        self.assertTrue(np.all(adjusted <= 1.0))

    def test_wilson_interval_contains_proportion(self) -> None:
        lower, upper = wilson_interval(20, 100)
        self.assertLess(lower, 0.2)
        self.assertGreater(upper, 0.2)


class VifTests(unittest.TestCase):
    def test_perfect_collinearity_is_flagged(self) -> None:
        random_generator = np.random.default_rng(42)
        predictors = random_generator.normal(size=(100, len(FEATURES)))
        predictors[:, 1] = 2.0 * predictors[:, 0]
        data = pd.DataFrame(predictors, columns=list(FEATURES))
        table = variance_inflation_factors(data)
        values = table.set_index("feature").loc[
            [FEATURES[0], FEATURES[1]], "vif"
        ]
        self.assertTrue((values > 100).all())


class RobustnessTests(unittest.TestCase):
    def test_percentage_point_comparison_uses_its_own_tolerance(self) -> None:
        raw_quality = pd.DataFrame(
            {
                "feature": [
                    "alcohol",
                    "volatile acidity",
                    "sulphates",
                    "citric acid",
                ],
                "pearson_r": [0.47, -0.39, 0.25, 0.22],
                "spearman_rho": [0.48, -0.38, 0.38, 0.21],
            }
        )
        deduplicated_quality = pd.DataFrame(
            {
                "feature": [
                    "alcohol",
                    "volatile acidity",
                    "sulphates",
                    "citric acid",
                ],
                "pearson_r": [0.48, -0.40, 0.25, 0.22],
                "spearman_rho": [0.49, -0.39, 0.38, 0.22],
            }
        )
        raw_threshold = {
            "rate_above": 0.44,
            "difference_pp": 36.0,
            "overall_high_quality_rate": 0.136,
        }
        deduplicated_threshold = {
            "rate_above": 0.43,
            "difference_pp": 35.0,
            "overall_high_quality_rate": 0.135,
        }
        table = key_robustness_table(
            raw_quality,
            deduplicated_quality,
            raw_threshold,
            deduplicated_threshold,
        )
        percentage_point_row = table.loc[
            table["estimate"] == "high-score rate difference (pp)"
        ].iloc[0]
        self.assertEqual(percentage_point_row["stability_tolerance"], 2.0)
        self.assertTrue(percentage_point_row["stable_within_tolerance"])


if __name__ == "__main__":
    unittest.main()
