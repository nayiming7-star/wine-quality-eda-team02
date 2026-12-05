"""Regression checks for the full UCI cleaning entry point."""

from pathlib import Path
import tempfile
import unittest

import pandas as pd

from wp1.clean_wine import run

ROOT = Path(__file__).resolve().parent


class CleaningPipelineTests(unittest.TestCase):
    def test_official_source_reproduces_frozen_team_data(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir)
            audit = run(ROOT, output)
            generated = pd.read_csv(output / "cleaned_wine.csv")
            reference = pd.read_csv(ROOT / "cleaned_wine.csv")

        self.assertEqual(
            audit["source_sha256"]["winequality-red.csv"],
            "4a402cf041b025d4566d954c3b9ba8635a3a8a01e039005d97d6a710278cf05e",
        )

        self.assertEqual(audit["output_rows"], 5320)
        self.assertEqual(len(generated), 5320)
        self.assertEqual(len(reference), 5320)
        self.assertEqual(generated.wine_type.value_counts().to_dict(), {"white": 3961, "red": 1359})
        self.assertEqual(generated.groupby("wine_type").quality_tier.value_counts().sum(), 5320)

        comparable_columns = [
            "wine_type",
            "fixed_acidity",
            "volatile_acidity",
            "citric_acid",
            "residual_sugar",
            "chlorides",
            "free_sulfur_dioxide",
            "total_sulfur_dioxide",
            "density",
            "ph",
            "sulphates",
            "alcohol",
            "quality",
        ]
        reference = reference.rename(columns={"pH": "ph"})
        pd.testing.assert_frame_equal(
            generated[comparable_columns],
            reference[comparable_columns],
            check_exact=False,
            rtol=1e-8,
            atol=1e-8,
        )

    def test_red_duplicate_audit_and_tiers(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            audit = run(ROOT, Path(temp_dir))["audit"]
        red = next(item for item in audit if item["wine_type"] == "red")
        self.assertEqual(red["n_raw"], 1599)
        self.assertEqual(red["n_exact_duplicates_removed"], 240)
        self.assertEqual(red["n_duplicate_groups"], 220)
        self.assertEqual(red["n_cleaned"], 1359)

    def test_derived_identities(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir)
            run(ROOT, output)
            data = pd.read_csv(output / "cleaned_wine.csv")
        self.assertTrue((data.bound_SO2 == data.total_sulfur_dioxide - data.free_sulfur_dioxide).all())
        expected = data.free_sulfur_dioxide / (1 + 10 ** (data.ph - 1.81))
        self.assertTrue((abs(data.molecular_SO2 - expected) < 1e-9).all())
        self.assertTrue(((data.total_acidity - data.fixed_acidity - data.volatile_acidity).abs() < 1e-9).all())


if __name__ == "__main__":
    unittest.main()
