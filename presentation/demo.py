"""Recompute the WP2 low-versus-high alcohol effect for the live demo."""

from math import isclose

import pandas as pd

from wp2.wp2_analysis import TABLES, TIERS, load_data, mean_and_d


def main() -> None:
    _, red, _ = load_data()
    low_tier, _, high_tier = TIERS
    low = red.loc[red["quality_tier"] == low_tier, "alcohol"].to_numpy()
    high = red.loc[red["quality_tier"] == high_tier, "alcohol"].to_numpy()
    _, effect = mean_and_d(low, high)

    effects = pd.read_csv(TABLES / "red_pairwise_effects.csv")
    matches = effects.loc[
        (effects["feature"] == "alcohol")
        & (effects["tier_a"] == low_tier)
        & (effects["tier_b"] == high_tier)
    ]
    if len(matches) != 1:
        raise SystemExit("Expected one saved low-versus-high alcohol contrast.")
    saved = matches.iloc[0]
    if not isclose(effect, saved["cohens_d"], abs_tol=1e-9):
        raise SystemExit("The live effect does not match the saved result.")

    print(f"Deduplicated red wines: {len(red):,}")
    print(f"Low tier: n={len(low)} | High tier: n={len(high)}")
    print(f"Alcohol Cohen's d (low minus high): {effect:+.3f} (recomputed)")
    print(f"Saved 95% BCa CI: [{saved.d_bca_low:+.3f}, {saved.d_bca_high:+.3f}]")
    print("PASS: recomputed effect matches the saved WP2 result.")


if __name__ == "__main__":
    main()
