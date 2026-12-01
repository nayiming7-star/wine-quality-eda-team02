"""One-command rebuild of the WP4 (acidity / sulphur / trade-off) outputs.

    python run_analysis.py

Reads data/raw/winequality-red.csv, writes figures/, tables/ and reports/metrics.json.
Requirements: pandas, numpy, scipy, statsmodels, matplotlib, PyYAML.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from analysis import chem  # noqa: E402

if __name__ == "__main__":
    chem.main()
