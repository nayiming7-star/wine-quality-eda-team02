#!/usr/bin/env python
"""Verify the submitted WP3 data, tables, figures, values and checksums."""

from __future__ import annotations

import csv
import hashlib
import json
import struct
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
EXPECTED_DATA_SHA256 = (
    "4a402cf041b025d4566d954c3b9ba8635a3a8a01e039005d97d6a710278cf05e"
)
MANIFEST_COLUMNS = [
    "path",
    "purpose",
    "kind",
    "rows",
    "width_px",
    "height_px",
    "sha256",
    "verification",
]
TABLE_SHAPES = {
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
FIGURE_SIZES = {
    "fig_corr_heatmap.png": (2426, 1485),
    "fig_pca_biplot.png": (1946, 1196),
    "fig_threshold.png": (2229, 1186),
}
REQUIRED_FILES = {
    "README.md",
    "requirements.txt",
    "run_wp3.py",
    "src/wp3_analysis.py",
    "src/wp3_plots.py",
    "tests/test_wp3_analysis.py",
    "tests/test_submitted_results.py",
    "verify_submitted_results.py",
    "OUTPUT_MANIFEST.csv",
    "key_results.json",
    *{f"tables/{name}" for name in TABLE_SHAPES},
    *{f"figures/{name}" for name in FIGURE_SIZES},
}


class VerificationError(RuntimeError):
    """Raised when a submitted-output check fails."""


def require(condition: bool, message: str) -> None:
    """Raise a readable verification failure."""

    if not condition:
        raise VerificationError(message)


def sha256(path: Path) -> str:
    """Return a lowercase SHA-256 digest."""

    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    """Read a UTF-8 CSV using the standard library."""

    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        return list(reader.fieldnames or []), rows


def png_size(path: Path) -> tuple[int, int]:
    """Read PNG width and height directly from the IHDR header."""

    with path.open("rb") as handle:
        signature = handle.read(24)
    require(signature[:8] == b"\x89PNG\r\n\x1a\n", f"Invalid PNG header: {path}")
    require(signature[12:16] == b"IHDR", f"Missing PNG IHDR chunk: {path}")
    return struct.unpack(">II", signature[16:24])


def close(actual: float, expected: float, tolerance: float = 1e-9) -> bool:
    """Compare numeric values with an explicit tolerance."""

    return abs(float(actual) - float(expected)) <= tolerance


def get_row(
    rows: list[dict[str, str]], key: str, value: str
) -> dict[str, str]:
    """Return one uniquely identified table row."""

    matches = [row for row in rows if row.get(key) == value]
    require(len(matches) == 1, f"Expected exactly one {key}={value!r} row.")
    return matches[0]


def find_forbidden_files(root: Path) -> list[str]:
    """Return temporary files and environment/cache directories in a package."""

    return sorted(
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if (path.is_dir() and path.name == ".venv")
        or (path.is_file() and path.suffix.lower() in {".tmp", ".temp"})
    )


def verify_required_files() -> None:
    """Check package completeness and cleanliness."""

    missing = sorted(path for path in REQUIRED_FILES if not (ROOT / path).is_file())
    require(not missing, f"Missing required files: {missing}")
    forbidden = find_forbidden_files(ROOT)
    require(not forbidden, f"Temporary or environment files found: {forbidden}")


def verify_raw_data() -> None:
    """Check the raw file against the official submitted copy."""

    raw_path = ROOT.parent / "wp1/winequality-red.csv"
    require(
        sha256(raw_path) == EXPECTED_DATA_SHA256,
        "Raw wine-quality CSV checksum does not match.",
    )
    with raw_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=";")
        rows = list(reader)
        columns = list(reader.fieldnames or [])
    require(len(columns) == 12, f"Expected 12 raw columns, found {len(columns)}.")
    require(len(rows) == 1599, f"Expected 1,599 raw rows, found {len(rows):,}.")
    unique_rows = {tuple(row[column] for column in columns) for row in rows}
    require(
        len(unique_rows) == 1359,
        f"Expected 1,359 exact-unique rows, found {len(unique_rows):,}.",
    )
    high_quality = [
        row for row in unique_rows if float(dict(zip(columns, row))["quality"]) >= 7
    ]
    require(
        len(high_quality) == 184,
        f"Expected 184 de-duplicated high-score rows, found {len(high_quality)}.",
    )


def verify_table_shapes() -> None:
    """Check all submitted CSV dimensions and headers."""

    for file_name, expected_shape in TABLE_SHAPES.items():
        columns, rows = read_csv(ROOT / "tables" / file_name)
        shape = (len(rows), len(columns))
        require(
            shape == expected_shape,
            f"{file_name}: expected shape {expected_shape}, found {shape}.",
        )
        header_tail = columns[1:] if file_name.startswith("corr_") else columns
        require(
            all(column != "" for column in header_tail),
            f"{file_name}: unexpected blank header.",
        )
        require(
            all(len(row) == len(columns) for row in rows),
            f"{file_name}: malformed row width.",
        )


def verify_key_results() -> dict[str, Any]:
    """Check every headline number in key_results.json."""

    with (ROOT / "key_results.json").open("r", encoding="utf-8") as handle:
        results: dict[str, Any] = json.load(handle)
    expected: dict[str, float | int | str] = {
        "n_raw": 1599,
        "n_deduplicated": 1359,
        "alcohol_spearman": 0.4879646054459785,
        "alcohol_pearson": 0.4803428980019915,
        "volatile_acidity_spearman": -0.3874495381208037,
        "volatile_acidity_pearson": -0.39521368900984033,
        "sulphates_spearman": 0.3805814248370783,
        "sulphates_pearson": 0.24883513557788806,
        "sulphates_partial_spearman": 0.327066420857022,
        "citric_partial_spearman": 0.20145988800206138,
        "highest_vif_feature": "fixed acidity",
        "highest_vif": 7.880951454779918,
        "threshold_rate_at_or_below": 0.0773286467486819,
        "threshold_rate_above": 0.4343891402714932,
        "threshold_overall_rate": 0.13539367181751288,
        "threshold_difference_pp": 35.706049352281134,
        "threshold_bootstrap_ci_low_pp": 29.05487319978688,
        "threshold_bootstrap_ci_high_pp": 42.454343573308726,
        "threshold_permutation_p": 9.999000099990002e-05,
        "threshold_fisher_p": 1.3475283920276293e-35,
        "raw_threshold_difference_pp": 36.06819866567828,
        "decile_quality_min": 5.173076923076923,
        "decile_quality_max": 6.4375,
        "pc1_explained_percent": 28.29398904259563,
        "pc2_explained_percent": 17.347504845990454,
    }
    require(results.keys() >= expected.keys(), "key_results.json is missing fields.")
    for name, required_value in expected.items():
        actual_value = results[name]
        if isinstance(required_value, str):
            require(actual_value == required_value, f"{name}: value mismatch.")
        elif isinstance(required_value, int):
            require(int(actual_value) == required_value, f"{name}: value mismatch.")
        else:
            require(
                close(actual_value, required_value, 1e-12),
                f"{name}: expected {required_value}, found {actual_value}.",
            )
    return results


def verify_result_values() -> None:
    """Cross-check key values against their detailed result tables."""

    _, quality_rows = read_csv(ROOT / "tables/corr_quality_dedup.csv")
    alcohol = get_row(quality_rows, "feature", "alcohol")
    volatile = get_row(quality_rows, "feature", "volatile acidity")
    sulphates = get_row(quality_rows, "feature", "sulphates")
    require(close(alcohol["pearson_r"], 0.4803428980019915, 1e-12), "Alcohol r.")
    require(close(alcohol["spearman_rho"], 0.4879646054459785, 1e-12), "Alcohol rho.")
    require(
        close(volatile["pearson_r"], -0.39521368900984033, 1e-12),
        "Volatile acidity r.",
    )
    require(
        close(volatile["spearman_rho"], -0.3874495381208037, 1e-12),
        "Volatile acidity rho.",
    )
    require(close(sulphates["pearson_r"], 0.24883513557788806, 1e-12), "Sulphates r.")
    require(
        close(sulphates["spearman_rho"], 0.3805814248370783, 1e-12),
        "Sulphates rho.",
    )
    pearson_significant = sum(
        float(row["pearson_p_holm"]) < 0.05 for row in quality_rows
    )
    spearman_significant = sum(
        float(row["spearman_p_holm"]) < 0.05 for row in quality_rows
    )
    require(pearson_significant == 8, "Expected eight Holm-significant Pearson tests.")
    require(
        spearman_significant == 8,
        "Expected eight Holm-significant Spearman tests.",
    )

    _, partial_rows = read_csv(ROOT / "tables/partial_corr_control_alcohol.csv")
    partial_sulphates = get_row(partial_rows, "feature", "sulphates")
    require(
        close(
            partial_sulphates["partial_spearman_rho"],
            0.327066420857022,
            1e-12,
        ),
        "Sulphates partial Spearman rho.",
    )

    _, threshold_rows = read_csv(ROOT / "tables/threshold_tests.csv")
    threshold = get_row(threshold_rows, "dataset", "deduplicated")
    require(int(threshold["n_at_or_below"]) == 1138, "At-or-below group size.")
    require(int(threshold["high_quality_at_or_below"]) == 88, "At-or-below count.")
    require(int(threshold["n_above"]) == 221, "Above group size.")
    require(int(threshold["high_quality_above"]) == 96, "Above count.")
    require(int(threshold["overall_high_quality"]) == 184, "Overall high-score count.")
    require(close(threshold["rate_at_or_below"], 0.0773286467486819, 1e-12), "Rate low.")
    require(close(threshold["rate_above"], 0.4343891402714932, 1e-12), "Rate high.")
    require(close(threshold["difference_pp"], 35.706049352281134, 1e-12), "Difference.")
    require(
        close(threshold["bootstrap_ci_low_pp"], 29.05487319978688, 1e-12),
        "Bootstrap lower endpoint.",
    )
    require(
        close(threshold["bootstrap_ci_high_pp"], 42.454343573308726, 1e-12),
        "Bootstrap upper endpoint.",
    )

    _, vif_rows = read_csv(ROOT / "tables/vif.csv")
    highest_vif = max(vif_rows, key=lambda row: float(row["vif"]))
    require(highest_vif["feature"] == "fixed acidity", "Highest VIF feature.")
    require(close(highest_vif["vif"], 7.880951454779918, 1e-12), "Highest VIF.")

    _, robustness_rows = read_csv(ROOT / "tables/robustness_raw_vs_dedup.csv")
    require(
        all(row["stable_within_tolerance"] == "True" for row in robustness_rows),
        "At least one robustness comparison is outside tolerance.",
    )
    correlation_rows = [
        row for row in robustness_rows if row["unit"] == "correlation"
    ]
    max_correlation_change = max(
        abs(float(row["delta_dedup_minus_raw"])) for row in correlation_rows
    )
    require(
        max_correlation_change <= 0.01,
        f"Correlation changed by {max_correlation_change:.6f}; expected <= 0.01.",
    )


def verify_figures() -> None:
    """Check image integrity and submitted dimensions."""

    for file_name, expected_size in FIGURE_SIZES.items():
        actual_size = png_size(ROOT / "figures" / file_name)
        require(
            actual_size == expected_size,
            f"{file_name}: expected {expected_size}, found {actual_size}.",
        )


def verify_manifest() -> None:
    """Check manifest completeness, dimensions, row counts and digests."""

    manifest_path = ROOT / "OUTPUT_MANIFEST.csv"
    with manifest_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        require(reader.fieldnames == MANIFEST_COLUMNS, "Manifest header mismatch.")
        rows = list(reader)
    expected_paths = {
        *(f"tables/{name}" for name in TABLE_SHAPES),
        *(f"figures/{name}" for name in FIGURE_SIZES),
        "key_results.json",
        "../wp1/winequality-red.csv",
        }
    manifest_paths = {row["path"] for row in rows}
    require(
        manifest_paths == expected_paths,
        f"Manifest coverage mismatch. Missing={sorted(expected_paths-manifest_paths)}, "
        f"extra={sorted(manifest_paths-expected_paths)}",
    )
    require(len(rows) == len(manifest_paths), "Duplicate manifest paths.")
    for row in rows:
        relative_path = Path(row["path"])
        target = (ROOT / relative_path).resolve()
        require(target.is_file(), f"Manifest target missing: {relative_path}")
        require(
            row["sha256"] == sha256(target),
            f"Manifest checksum mismatch: {relative_path}",
        )
        if row["kind"] == "table":
            columns, table_rows = read_csv(target)
            require(int(row["rows"]) == len(table_rows), f"Row count: {relative_path}")
            header_tail = (
                columns[1:] if relative_path.name.startswith("corr_") else columns
            )
            require(
                len(columns) > 0 and all(header_tail),
                f"Table header: {relative_path}",
            )
        elif row["kind"] == "figure":
            width, height = png_size(target)
            require(
                (int(row["width_px"]), int(row["height_px"])) == (width, height),
                f"Figure dimensions: {relative_path}",
            )
        elif row["kind"] == "data":
            with target.open("r", encoding="utf-8", newline="") as handle:
                data_rows = list(csv.DictReader(handle, delimiter=";"))
            require(int(row["rows"]) == len(data_rows), "Raw-data row count.")


def main() -> int:
    """Run all submitted-result checks and print a concise summary."""

    checks = [
        ("required files and clean package", verify_required_files),
        ("raw data identity and counts", verify_raw_data),
        ("table dimensions and headers", verify_table_shapes),
        ("key headline values", verify_key_results),
        ("detailed result values", verify_result_values),
        ("figure dimensions and PNG integrity", verify_figures),
        ("manifest checksums and coverage", verify_manifest),
    ]
    try:
        for label, verification in checks:
            verification()
            print(f"PASS: {label}")
    except (OSError, ValueError, KeyError, VerificationError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print(
        "PASS: WP3 submitted results, tables, figures, data and manifest verified."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
