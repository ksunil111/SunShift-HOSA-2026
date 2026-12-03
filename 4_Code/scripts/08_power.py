"""Simulation power analysis for the PRIMARY test, matching the real design.

Design: lesions are printed 12 per sheet. Every sheet is photographed through its own clean plate and
one plate per film condition, so all lesions on a sheet share those plates' random quirks. The primary
test therefore averages (film - clean) % change within each sheet and runs a Wilcoxon signed-rank test
across sheets (07b_warning_signs.py).

  diff_i = (plate_film[sheet] - plate_clean[sheet]) + mu + u_i + e_i
      mu        true average effect of the film (% change in colour contrast)
      u_i       lesion-to-lesion variation in the effect, SD tau
      e_i       photo noise of a difference, SD sw * sqrt(2)
      plate_*   plate-to-plate variation (spreading), SD sd_plate

All inputs are ASSUMPTIONS, not data. After the pilot (Day 6), re-run with the pilot's measured
noise:  python scripts/08_power.py --sw <bare-repeat SD> --sd-plate <plate SD>
"""
from __future__ import annotations

import argparse

import numpy as np
from scipy import stats as st


def simulate(n_lesions, mu, tau, sw, sd_plate, per_sheet=12, sims=2000, alpha=0.05, seed=0, lesion_level=False):
    rng = np.random.default_rng(seed)
    n_sheets = int(np.ceil(n_lesions / per_sheet))
    sheet_of = np.arange(n_lesions) // per_sheet
    hits = 0
    for _ in range(sims):
        plate = rng.normal(0, sd_plate, n_sheets) - rng.normal(0, sd_plate, n_sheets)
        diff = plate[sheet_of] + mu + rng.normal(0, tau, n_lesions) + rng.normal(0, sw * np.sqrt(2), n_lesions)
        x = diff if lesion_level else np.bincount(sheet_of, diff) / np.bincount(sheet_of)
        hits += st.wilcoxon(x).pvalue < alpha
    return hits / sims


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sw", type=float, default=3.0, help="bare-repeat noise SD, %% (measure in pilot)")
    ap.add_argument("--tau", type=float, default=5.0, help="lesion-to-lesion SD of the effect, %%")
    ap.add_argument("--sd-plate", type=float, default=4.0, help="plate-to-plate SD, %%")
    ap.add_argument("--per-sheet", type=int, default=12)
    ap.add_argument("--sims", type=int, default=2000)
    a = ap.parse_args()
    ns = [60, 120, 180, 240]
    mus = [0.0, 2.0, 5.0, 10.0, 20.0]
    print(f"ASSUMED (hypothetical) sw={a.sw}%, tau={a.tau}%, sd_plate={a.sd_plate}%, {a.per_sheet} spots per sheet")
    print("power of the sheet-level Wilcoxon (rows: true average change in colour contrast)")
    print("true change | " + " | ".join(f"N={n} ({int(np.ceil(n / a.per_sheet))} sheets)" for n in ns))
    for mu in mus:
        print(f"{mu:>10.1f}% | " + " | ".join(
            f"{simulate(n, -mu, a.tau, a.sw, a.sd_plate, a.per_sheet, a.sims):.2f}".ljust(len(f'N={n} ({int(np.ceil(n / a.per_sheet))} sheets)'))
            for n in ns))
    print("\nFalse-positive check under a TRUE NULL (mu=0, tau=0, plates still vary); should be about 0.05 or less:")
    print("  sheet-level test : " + " | ".join(
        f"N={n}: {simulate(n, 0.0, 0.0, a.sw, a.sd_plate, a.per_sheet, a.sims):.3f}" for n in ns))
    print("  lesion-level test: " + " | ".join(
        f"N={n}: {simulate(n, 0.0, 0.0, a.sw, a.sd_plate, a.per_sheet, a.sims, lesion_level=True):.3f}" for n in ns)
        + "   <- why lesions are NOT the unit")


if __name__ == "__main__":
    main()
