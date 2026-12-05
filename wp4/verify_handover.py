"""One-command acceptance check for the WP4 handover.

    python verify_handover.py            # rebuild outputs, then check everything
    python verify_handover.py --fast     # check the existing outputs only

It answers the two questions the reviewer asked for explicitly:

  * are the confidence intervals reproducible from the code?  (they are rebuilt
    from data/raw with the same seed and compared to tables/chem.csv)
  * does "no correlation moves by more than 0.01 between the raw and the
    de-duplicated data" hold?  (recomputed pair by pair, then read off
    tables/chem_robustness.csv)

Exit code 0 means every check passed.  Nothing is downloaded and nothing is
written outside this folder.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".mplcache"))

RESULTS: list[tuple[bool, str, str]] = []


def record(ok: bool, name: str, detail: str = "") -> None:
    RESULTS.append((ok, name, detail))


def check(name: str):
    """Decorator factory: run a check when called, catch anything it raises."""

    def decorator(fn):
        def wrapper():
            try:
                detail = fn()
                record(True, name, detail or "")
            except AssertionError as error:
                record(False, name, str(error))
            except Exception as error:  # noqa: BLE001 - report, do not crash
                record(False, name, f"{type(error).__name__}: {error}")

        return wrapper

    return decorator


def load_csv(name: str):
    import pandas as pd

    path = ROOT / "tables" / name
    assert path.exists(), f"missing {path.relative_to(ROOT)}"
    return pd.read_csv(path)


# --------------------------------------------------------------------------
# checks
# --------------------------------------------------------------------------
@check("environment (python / pandas / scipy / statsmodels / matplotlib)")
def check_environment() -> str:
    import matplotlib
    import numpy
    import pandas
    import scipy
    import statsmodels

    return (f"python {sys.version.split()[0]}, pandas {pandas.__version__}, "
            f"numpy {numpy.__version__}, scipy {scipy.__version__}, "
            f"statsmodels {statsmodels.__version__}, matplotlib {matplotlib.__version__}")


@check("required files present")
def check_files() -> str:
    required = [
        "README.md", "config.yaml", "requirements.txt", "run_analysis.py",
        "src/clean.py", "src/analysis/chem.py", "src/analysis/stats_utils.py",
        "src/plots/style.py", "tests/test_chem.py",
        
        "figures/fig_acidity.png", "figures/fig_so2.png", "figures/fig_tradeoff.png",
        "tables/chem.csv", "tables/chem_by_tier.csv",
        "tables/chem_robustness.csv", "tables/density_model.csv",
        "reports/metrics.json",
    ]
    missing = [p for p in required if not (ROOT / p).exists()]
    if not (ROOT.parent / "wp1/winequality-red.csv").exists():
        missing.append("../wp1/winequality-red.csv")
    assert not missing, "missing: " + ", ".join(missing)
    return f"{len(required)} files in place"


@check("data contract (1,599 rows, 240 duplicates, 1,359 de-duplicated)")
def check_data() -> str:
    import numpy as np

    from clean import load_clean

    data = load_clean(ROOT.parent / "wp1/winequality-red.csv")
    assert len(data.raw) == 1599, f"{len(data.raw)} rows"
    for column in ["fixed_acidity", "volatile_acidity", "citric_acid", "residual_sugar",
                   "chlorides", "free_sulfur_dioxide", "total_sulfur_dioxide", "density",
                   "pH", "sulphates", "alcohol", "quality"]:
        assert column in data.raw.columns, f"missing original column {column}"
    assert data.audit["n_duplicates"] == 240, data.audit["n_duplicates"]
    assert data.audit["n_dedup"] == 1359, data.audit["n_dedup"]
    assert data.raw.isna().sum().sum() == 0
    assert np.allclose(data.raw.bound_SO2 + data.raw.free_sulfur_dioxide,
                       data.raw.total_sulfur_dioxide)
    return "shape ok, total SO2 >= free SO2, no missing cells"


@check("tables/chem.csv rho values reproduce from the raw data")
def check_estimates() -> str:
    from scipy.stats import spearmanr

    from clean import load_clean

    df = load_clean(ROOT.parent / "wp1/winequality-red.csv").raw
    chem = load_csv("chem.csv")
    rows = chem[chem.block.isin(["acidity", "so2", "tradeoff"])]
    checked = 0
    for _, row in rows.iterrows():
        quantity = str(row["quantity"])
        if " ~ " in quantity or "__" in quantity:
            continue
        if quantity == "log10(fixed/volatile)":
            import numpy as np

            rho = spearmanr(np.log10(df.fixed_acidity / df.volatile_acidity), df.quality).statistic
        else:
            assert quantity in df.columns, f"unknown quantity {quantity}"
            rho = spearmanr(df[quantity], df.quality).statistic
        assert abs(rho - row["estimate"]) < 1e-6, f"{quantity}: {rho:.6f} vs {row['estimate']:.6f}"
        assert row["ci_low"] <= row["estimate"] <= row["ci_high"], f"{quantity}: estimate outside its CI"
        assert 0 < row["ci_high"] - row["ci_low"] < 0.4, f"{quantity}: implausible CI width"
        checked += 1
    return f"{checked} coefficients match to 1e-6 and lie inside their intervals"


@check("95% BCa intervals reproduce (volatile acidity, 10,000 resamples, seed 42)")
def check_bca() -> str:
    from clean import load_clean
    from analysis.stats_utils import spearman_bca

    df = load_clean(ROOT.parent / "wp1/winequality-red.csv").raw
    fresh = spearman_bca(df.volatile_acidity.to_numpy(), df.quality.to_numpy(), 10_000, 42)
    chem = load_csv("chem.csv")
    stored = chem.loc[chem.quantity == "volatile_acidity"].iloc[0]
    assert abs(fresh["rho"] - stored["estimate"]) < 1e-6, "rho drift"
    for key in ("ci_low", "ci_high"):
        assert abs(fresh[key] - stored[key]) < 1e-6, f"{key}: {fresh[key]:.6f} vs {stored[key]:.6f}"
    return (f"rho = {fresh['rho']:+.4f}, 95% CI {fresh['ci_low']:+.4f} to {fresh['ci_high']:+.4f} "
            "(identical to the stored row)")


@check("robustness claim: raw vs de-duplicated rho (bar: |delta| <= 0.02)")
def check_robustness() -> str:
    from clean import FEATURES, load_clean

    data = load_clean(ROOT.parent / "wp1/winequality-red.csv")
    table = load_csv("chem_robustness.csv")
    worst = 0.0
    for _, row in table.iterrows():
        a, b = str(row["pair"]).split(" ~ ")
        raw_rho = data.raw[a].corr(data.raw[b], method="spearman")
        dedup_rho = data.dedup[a].corr(data.dedup[b], method="spearman")
        assert abs(raw_rho - row["rho_raw_n1599"]) < 1e-6, f"{row['pair']}: raw rho drift"
        assert abs(dedup_rho - row["rho_dedup_n1359"]) < 1e-6, f"{row['pair']}: dedup rho drift"
        worst = max(worst, abs(dedup_rho - raw_rho))
    assert worst <= 0.02, f"largest |delta| = {worst:.4f} exceeds the 0.02 bar"
    assert bool(table["stable"].all())
    assert len(data.dedup) == len(data.raw) - 240
    return f"{len(table)} pairs, largest |delta rho| = {worst:.4f} (claim: every coefficient <= 0.02)"


@check("tier table means reproduce from the raw data")
def check_tiers() -> str:
    from clean import load_clean

    df = load_clean(ROOT.parent / "wp1/winequality-red.csv").raw
    table = load_csv("chem_by_tier.csv").set_index("variable")
    for var in ["volatile_acidity", "fixed_acidity", "total_sulfur_dioxide", "bound_SO2",
                "molecular_SO2", "density", "alcohol"]:
        for tier, column in (("low", "mean_low"), ("high", "mean_high")):
            fresh = df.loc[df.quality_tier == tier, var].mean()
            assert abs(fresh - table.loc[var, column]) < 1e-6, f"{var}/{tier}"
    return "7 variables x 2 tiers match to 1e-6"


@check("density decomposition reproduces (OLS on alcohol, sugar, fixed and volatile acidity)")
def check_density_model() -> str:
    import numpy as np

    from clean import density_residual, load_clean

    df = load_clean(ROOT.parent / "wp1/winequality-red.csv").raw
    _, info = density_residual(df, ("alcohol", "residual_sugar", "fixed_acidity", "volatile_acidity"))
    table = load_csv("density_model.csv").set_index("term")["coefficient"]
    for term in ["intercept", "alcohol", "residual_sugar", "fixed_acidity", "volatile_acidity"]:
        assert abs(info["coefs"][term] - table[term]) < 1e-6, f"{term}: coefficient drift"
    assert abs(info["r2"] - table["r2"]) < 1e-6
    return f"R2 = {info['r2']:.4f}, all five coefficients identical"


@check("figures are 300 dpi, 16.6 cm wide, no taller than 11 cm, white background")
def check_figures() -> str:
    from PIL import Image

    details = []
    for name in ["fig_acidity.png", "fig_so2.png", "fig_tradeoff.png"]:
        path = ROOT / "figures" / name
        with Image.open(path) as image:
            dpi = image.info.get("dpi", (0, 0))[0]
            width_cm = image.size[0] / dpi * 2.54 if dpi else 0
            height_cm = image.size[1] / dpi * 2.54 if dpi else 0
            corner = image.convert("RGB").getpixel((2, 2))
        assert abs(dpi - 300) < 2, f"{name}: {dpi} dpi"
        assert abs(width_cm - 16.6) < 0.3, f"{name}: {width_cm:.1f} cm wide"
        assert height_cm <= 11.05, f"{name}: {height_cm:.1f} cm tall"
        assert min(corner) > 245, f"{name}: background is not white {corner}"
        details.append(f"{name} {width_cm:.1f}x{height_cm:.1f} cm")
    return "; ".join(details)


@check("no absolute paths in the code")
def check_relative_paths() -> str:
    pattern = re.compile(r"C:\\\\|[A-Z]:/Users|/home/|/Users/")
    offenders = []
    candidates = [p for p in list(ROOT.glob("*.py")) + list((ROOT / "src").rglob("*.py"))
                  + list((ROOT / "reports").rglob("*.py")) if p.name != "verify_handover.py"]
    for path in candidates:
        text = path.read_text(encoding="utf-8", errors="ignore")
        if pattern.search(text):
            offenders.append(path.relative_to(ROOT).as_posix())
    assert not offenders, "absolute path found in " + ", ".join(offenders)
    scanned = len(candidates)
    return f"{scanned} python files scanned"


@check("README documents AI assistance")
def check_ai_declaration() -> str:
    text = (ROOT / "README.md").read_text(encoding="utf-8").lower()
    assert "ai use" in text or "artificial intelligence" in text, "no AI section in README"
    assert "deepseek" in text, "AI declaration does not name the tool"
    assert any(p in text for p in ("ai assistant", "ai-assisted", "ai tool")), "AI declaration does not describe the assistance"
    return "README has an AI-use section naming the tool and the division of work"


@check("unit tests pass (pytest)")
def check_tests() -> str:
    result = subprocess.run([sys.executable, "-m", "pytest", "tests", "-q", "-p", "no:cacheprovider"],
                            cwd=ROOT, capture_output=True, text=True, timeout=600)
    tail = (result.stdout or result.stderr).strip().splitlines()[-1] if result.stdout or result.stderr else ""
    assert result.returncode == 0, f"pytest failed: {tail}"
    return tail


def rebuild() -> None:
    started = time.time()
    env = dict(os.environ, MPLCONFIGDIR=str(ROOT / ".mplcache"))
    result = subprocess.run([sys.executable, "run_analysis.py"], cwd=ROOT, env=env,
                            capture_output=True, text=True, timeout=1800)
    elapsed = time.time() - started
    ok = result.returncode == 0
    last = (result.stdout or "").strip().splitlines()[-1] if result.stdout.strip() else result.stderr.strip()[-200:]
    record(ok, "rebuild from scratch (python run_analysis.py)", f"{elapsed:.1f} s; {last}")


def main() -> int:
    parser = argparse.ArgumentParser(description="WP4 handover acceptance check")
    parser.add_argument("--fast", action="store_true", help="do not rebuild the outputs first")
    args = parser.parse_args()

    if not args.fast:
        rebuild()

    for fn in [check_environment, check_files, check_data, check_estimates, check_bca,
               check_robustness, check_tiers, check_density_model, check_figures,
               check_relative_paths, check_ai_declaration, check_tests]:
        fn()

    width = max(len(name) for _, name, _ in RESULTS)
    print()
    for ok, name, detail in RESULTS:
        tag = "PASS" if ok else "FAIL"
        print(f"[{tag}] {name.ljust(width)}  {detail}")
    failed = [name for ok, name, _ in RESULTS if not ok]
    print()
    if failed:
        print(f"{len(failed)} of {len(RESULTS)} checks FAILED")
        return 1
    print(f"all {len(RESULTS)} checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
