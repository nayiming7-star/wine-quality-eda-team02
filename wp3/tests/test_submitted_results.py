"""Tests against the exact WP3 results submitted with the report."""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import struct
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "wp3_verifier", ROOT / "verify_submitted_results.py"
)
assert SPEC is not None and SPEC.loader is not None
VERIFIER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VERIFIER)


def read_csv(relative_path: str) -> tuple[list[str], list[dict[str, str]]]:
    """Read a submitted CSV using the standard library."""

    with (ROOT / relative_path).open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        return list(reader.fieldnames or []), rows


def one_row(
    rows: list[dict[str, str]], key: str, value: str
) -> dict[str, str]:
    """Return the single matching row."""

    matches = [row for row in rows if row.get(key) == value]
    if len(matches) != 1:
        raise AssertionError(f"Expected one {key}={value!r} row, found {len(matches)}.")
    return matches[0]


def png_size(relative_path: str) -> tuple[int, int]:
    """Read PNG dimensions from the IHDR header."""

    with (ROOT / relative_path).open("rb") as handle:
        header = handle.read(24)
    if header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise AssertionError(f"Invalid PNG header: {relative_path}")
    return struct.unpack(">II", header[16:24])


class SubmittedDataTests(unittest.TestCase):
    def test_raw_data_checksum_and_counts(self) -> None:
        raw_path = ROOT.parent / "wp1/winequality-red.csv"
        self.assertEqual(
            hashlib.sha256(raw_path.read_bytes()).hexdigest(),
            "4a402cf041b025d4566d954c3b9ba8635a3a8a01e039005d97d6a710278cf05e",
        )
        with raw_path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle, delimiter=";")
            rows = list(reader)
            columns = list(reader.fieldnames or [])
        self.assertEqual(len(rows), 1599)
        self.assertEqual(len(columns), 12)
        unique_rows = {tuple(row[column] for column in columns) for row in rows}
        self.assertEqual(len(unique_rows), 1359)
        records = [dict(zip(columns, values)) for values in unique_rows]
        self.assertEqual(sum(float(row["quality"]) >= 7 for row in records), 184)

    def test_package_cleanliness_ignores_python_caches(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            package = Path(temp_dir) / "wp3"
            cache = package / "src" / "__pycache__"
            cache.mkdir(parents=True)
            (cache / "generated.pyc").write_bytes(b"cache")
            (package / "result.tmp").write_text("temporary", encoding="utf-8")

            forbidden = VERIFIER.find_forbidden_files(package)

        self.assertEqual(forbidden, ["result.tmp"])


class SubmittedTableTests(unittest.TestCase):
    def test_expected_table_shapes(self) -> None:
        shapes = {
            "alcohol_deciles.csv": (10, 10),
            "corr_pearson_dedup.csv": (12, 13),
            "corr_quality_dedup.csv": (11, 13),
            "corr_quality_raw.csv": (11, 13),
            "corr_spearman_dedup.csv": (12, 13),
            "corr_top_method_differences.csv": (3, 6),
            "partial_corr_control_alcohol.csv": (10, 13),
            "pca_explained_variance.csv": (5, 3),
            "robustness_raw_vs_dedup.csv": (11, 8),
            "threshold_tests.csv": (2, 20),
            "vif.csv": (11, 5),
        }
        for file_name, expected in shapes.items():
            with self.subTest(file=file_name):
                columns, rows = read_csv(f"tables/{file_name}")
                self.assertEqual((len(rows), len(columns)), expected)
                header_tail = columns[1:] if file_name.startswith("corr_") else columns
                self.assertTrue(all(header_tail))

    def test_key_results(self) -> None:
        results = json.loads((ROOT / "key_results.json").read_text(encoding="utf-8"))
        expected = {
            "n_raw": 1599,
            "n_deduplicated": 1359,
            "alcohol_spearman": 0.4879646054459785,
            "alcohol_pearson": 0.4803428980019915,
            "volatile_acidity_spearman": -0.3874495381208037,
            "volatile_acidity_pearson": -0.39521368900984033,
            "sulphates_spearman": 0.3805814248370783,
            "sulphates_pearson": 0.24883513557788806,
            "sulphates_partial_spearman": 0.327066420857022,
            "highest_vif_feature": "fixed acidity",
            "highest_vif": 7.880951454779918,
            "threshold_rate_at_or_below": 0.0773286467486819,
            "threshold_rate_above": 0.4343891402714932,
            "threshold_difference_pp": 35.706049352281134,
            "threshold_bootstrap_ci_low_pp": 29.05487319978688,
            "threshold_bootstrap_ci_high_pp": 42.454343573308726,
            "threshold_permutation_p": 9.999000099990002e-05,
            "threshold_fisher_p": 1.3475283920276293e-35,
        }
        for key, value in expected.items():
            with self.subTest(key=key):
                if isinstance(value, str):
                    self.assertEqual(results[key], value)
                else:
                    self.assertAlmostEqual(float(results[key]), float(value), places=12)

    def test_quality_correlations_and_holm_counts(self) -> None:
        _, rows = read_csv("tables/corr_quality_dedup.csv")
        alcohol = one_row(rows, "feature", "alcohol")
        volatile = one_row(rows, "feature", "volatile acidity")
        sulphates = one_row(rows, "feature", "sulphates")
        self.assertAlmostEqual(float(alcohol["pearson_r"]), 0.4803428980019915)
        self.assertAlmostEqual(float(alcohol["spearman_rho"]), 0.4879646054459785)
        self.assertAlmostEqual(float(volatile["pearson_r"]), -0.39521368900984033)
        self.assertAlmostEqual(float(volatile["spearman_rho"]), -0.3874495381208037)
        self.assertAlmostEqual(float(sulphates["pearson_r"]), 0.24883513557788806)
        self.assertAlmostEqual(float(sulphates["spearman_rho"]), 0.3805814248370783)
        self.assertEqual(sum(float(row["pearson_p_holm"]) < 0.05 for row in rows), 8)
        self.assertEqual(sum(float(row["spearman_p_holm"]) < 0.05 for row in rows), 8)

    def test_partial_correlation_and_vif(self) -> None:
        _, partial_rows = read_csv("tables/partial_corr_control_alcohol.csv")
        sulphates = one_row(partial_rows, "feature", "sulphates")
        self.assertAlmostEqual(
            float(sulphates["partial_spearman_rho"]),
            0.327066420857022,
        )
        _, vif_rows = read_csv("tables/vif.csv")
        highest = max(vif_rows, key=lambda row: float(row["vif"]))
        self.assertEqual(highest["feature"], "fixed acidity")
        self.assertAlmostEqual(float(highest["vif"]), 7.880951454779918)

    def test_threshold_counts_rates_and_interval(self) -> None:
        _, rows = read_csv("tables/threshold_tests.csv")
        main = one_row(rows, "dataset", "deduplicated")
        self.assertEqual(int(main["n_at_or_below"]), 1138)
        self.assertEqual(int(main["high_quality_at_or_below"]), 88)
        self.assertEqual(int(main["n_above"]), 221)
        self.assertEqual(int(main["high_quality_above"]), 96)
        self.assertEqual(int(main["overall_high_quality"]), 184)
        self.assertAlmostEqual(float(main["rate_at_or_below"]), 0.0773286467486819)
        self.assertAlmostEqual(float(main["rate_above"]), 0.4343891402714932)
        self.assertAlmostEqual(float(main["difference_pp"]), 35.706049352281134)
        self.assertAlmostEqual(
            float(main["bootstrap_ci_low_pp"]),
            29.05487319978688,
        )
        self.assertAlmostEqual(
            float(main["bootstrap_ci_high_pp"]),
            42.454343573308726,
        )

    def test_duplicate_removal_robustness(self) -> None:
        _, rows = read_csv("tables/robustness_raw_vs_dedup.csv")
        self.assertTrue(all(row["stable_within_tolerance"] == "True" for row in rows))
        correlations = [row for row in rows if row["unit"] == "correlation"]
        maximum_change = max(
            abs(float(row["delta_dedup_minus_raw"])) for row in correlations
        )
        self.assertLessEqual(maximum_change, 0.01)
        self.assertAlmostEqual(maximum_change, 0.009433, places=6)

    def test_figures_have_expected_dimensions(self) -> None:
        expected = {
            "figures/fig_corr_heatmap.png": (2426, 1485),
            "figures/fig_pca_biplot.png": (1946, 1196),
            "figures/fig_threshold.png": (2229, 1186),
        }
        for file_name, dimensions in expected.items():
            with self.subTest(file=file_name):
                self.assertEqual(png_size(file_name), dimensions)


if __name__ == "__main__":
    unittest.main()
