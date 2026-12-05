"""Reproduce the team's UCI red/white wine cleaning and derived fields.

The main analysis dataset preserves the team's established rule: identify
duplicates by the 11 physicochemical measurements, keep the first record, and
retain original quality scores. No observations are trimmed or imputed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
RAW_FILES = {"red": "winequality-red.csv", "white": "winequality-white.csv"}
MEASURE_COLUMNS = [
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
]
SOURCE_COLUMNS = MEASURE_COLUMNS + ["quality"]


def load_raw(path: Path, wine_type: str) -> pd.DataFrame:
    """Read a semicolon-delimited UCI file and standardize its column names."""
    data = pd.read_csv(path, sep=";")
    data.columns = [column.strip().replace(" ", "_").lower() for column in data.columns]
    if list(data.columns) != SOURCE_COLUMNS:
        raise ValueError(f"Unexpected source columns in {path.name}: {data.columns.tolist()}")
    if data.isna().any().any() or not np.isfinite(data.to_numpy(dtype=float)).all():
        raise ValueError(f"Missing or non-finite source values in {path.name}")
    data.insert(0, "wine_type", wine_type)
    return data


def clean_wine(data: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Audit and deduplicate one wine type, then add documented derived fields."""
    if data[MEASURE_COLUMNS + ["quality"]].isna().any().any():
        raise ValueError("Required analysis fields contain missing values")
    if (data.total_sulfur_dioxide < data.free_sulfur_dioxide).any():
        raise ValueError("Total SO2 is below free SO2")

    duplicate_mask = data.duplicated(subset=MEASURE_COLUMNS, keep="first")
    duplicate_rows = int(duplicate_mask.sum())
    duplicate_groups = int(data.loc[duplicate_mask, MEASURE_COLUMNS].drop_duplicates().shape[0])
    cleaned = data.loc[~duplicate_mask].copy().reset_index(drop=True)

    cleaned["bound_SO2"] = cleaned.total_sulfur_dioxide - cleaned.free_sulfur_dioxide
    cleaned["molecular_SO2"] = cleaned.free_sulfur_dioxide / (
        1 + 10 ** (cleaned.ph - 1.81)
    )
    cleaned["total_acidity"] = cleaned.fixed_acidity + cleaned.volatile_acidity
    cleaned["density_residual"] = density_residual(cleaned)
    cleaned["quality_tier"] = pd.cut(
        cleaned.quality,
        bins=[0, 5, 6, 10],
        labels=["low", "medium", "high"],
        include_lowest=True,
    )

    audit = {
        "wine_type": str(data.wine_type.iloc[0]),
        "n_raw": int(len(data)),
        "n_exact_duplicates_removed": duplicate_rows,
        "n_duplicate_groups": duplicate_groups,
        "n_cleaned": int(len(cleaned)),
        "n_missing_cells": int(data.isna().sum().sum()),
        "duplicate_key": MEASURE_COLUMNS,
        "kept_duplicate": "first record in source order",
        "outliers": "retained; no trimming or imputation",
        "molecular_SO2_formula": "free_sulfur_dioxide / (1 + 10 ** (ph - 1.81))",
        "quality_tiers": {"low": "quality <= 5", "medium": "quality == 6", "high": "quality >= 7"},
    }
    return cleaned, audit


def density_residual(data: pd.DataFrame) -> pd.Series:
    """Return density residuals from an OLS decomposition on alcohol and sugar."""
    design = np.column_stack(
        [np.ones(len(data)), data.alcohol.to_numpy(), data.residual_sugar.to_numpy()]
    )
    coefficients, *_ = np.linalg.lstsq(design, data.density.to_numpy(), rcond=None)
    return pd.Series(data.density.to_numpy() - design @ coefficients, index=data.index)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def run(raw_dir: Path, output: Path) -> dict:
    cleaned_frames = []
    audits = []
    source_hashes = {}
    for wine_type, filename in RAW_FILES.items():
        raw_path = raw_dir / filename
        if not raw_path.exists():
            raise FileNotFoundError(f"Missing source file: {raw_path}")
        raw_data = load_raw(raw_path, wine_type)
        cleaned, audit = clean_wine(raw_data)
        cleaned_frames.append(cleaned)
        audits.append(audit)
        source_hashes[filename] = sha256(raw_path)

    output.mkdir(parents=True, exist_ok=True)
    result = pd.concat(cleaned_frames, ignore_index=True)
    csv_path = output / "cleaned_wine.csv"
    result.to_csv(csv_path, index=False, float_format="%.10g")
    report = {"source_sha256": source_hashes, "audit": audits, "output_rows": int(len(result))}
    (output / "cleaning_audit.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=ROOT)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "processed")
    args = parser.parse_args()
    report = run(args.raw_dir, args.output_dir)
    for audit in report["audit"]:
        print(
            f"{audit['wine_type']}: raw={audit['n_raw']}, "
            f"duplicates={audit['n_exact_duplicates_removed']}, "
            f"cleaned={audit['n_cleaned']}"
        )
    print(f"Wrote {report['output_rows']} rows to {args.output_dir / 'cleaned_wine.csv'}")


if __name__ == "__main__":
    main()
