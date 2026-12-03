"""Measure each plate's optical fingerprint from rectified calibration-target photos.

Reference for a film plate = the CLEAN plate of the same day (so the fit isolates the film,
not the acrylic). Reference for the clean plate = BARE paper. For each plate:
  T, V   per-channel transmission and veil      (24 patches, NNLS, R^2 reported)
  sigma  forward-scatter blur in mm              (slanted edge)
  a, ell film thickness non-uniformity            (uniform grey patch)
Outputs film_params.json (used by 03_train.py --film-aug pool) and results/optics_summary.csv.
These optical fingerprints are a result in their own right: they describe, in physical units,
what each sunscreen class does to the light reaching the camera.
"""
from __future__ import annotations

import argparse
import os
import sys

import cv2
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sunshift import ensure_dir, load_config  # noqa: E402
from sunshift.markers import calibration_layout  # noqa: E402
from sunshift.optics import (FilmParams, fit_affine_color, fit_blur_sigma, fit_nonuniformity,  # noqa: E402
                             save_params, srgb_to_linear)


def load_mean(rows, ring_ref):
    """Mean of rectified photos in linear light, each scaled to a common exposure.

    ring_lin = brightness of the paper ring outside the plate, which no film covers; dividing by it
    removes lamp / exposure drift between photos so it cannot be mistaken for film transmission."""
    ims = []
    for p, rl in zip(rows.rectified, rows.ring_lin):
        lin = srgb_to_linear(cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2RGB).astype(np.float32) / 255)
        ims.append(lin * (ring_ref / rl if np.isfinite(rl) and rl > 0 else 1.0))
    return np.mean(ims, 0)


def patch_means(lin, lay, shrink=0.2):
    out = []
    for (r0, r1, c0, c1), _ in lay["patches"]:
        dr, dc = int((r1 - r0) * shrink), int((c1 - c0) * shrink)
        out.append(lin[r0 + dr:r1 - dr, c0 + dc:c1 - dc].reshape(-1, 3).mean(0))
    return np.array(out)


def roi(lin, box):
    r0, r1, c0, c1 = box
    return lin[r0:r1, c0:c1]


def fit_pair(ref_lin, film_lin, px_per_mm, lay):
    T, V, r2 = fit_affine_color(patch_means(ref_lin, lay), patch_means(film_lin, lay))
    r0, r1, c0, c1 = lay["edge_roi"]
    yy, xx = np.mgrid[r0:r1, c0:c1].astype(np.float64)
    th = np.deg2rad(lay["edge_angle_deg"])
    dist = (xx - lay["edge_center"][0]) * np.cos(th) + (yy - lay["edge_center"][1]) * np.sin(th)
    s_mm, rmse = fit_blur_sigma(roi(ref_lin, lay["edge_roi"]), roi(film_lin, lay["edge_roi"]), dist, px_per_mm)
    flat_ref = roi(ref_lin, lay["flat_roi"]).reshape(-1, 3).mean(0)
    a, ell = fit_nonuniformity(roi(film_lin, lay["flat_roi"]), flat_ref, T, V, px_per_mm)
    return T, V, r2, s_mm, rmse, a, ell


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    args = ap.parse_args()
    cfg = load_config(args.config)
    P, g = cfg["paths"], cfg["geometry"]
    qc = pd.read_csv(P["qc_csv"])
    cal = qc[(qc.status == "ok") & (qc.kind == "calib") & qc.qc_pass.astype(bool)]
    if cal.empty:
        raise SystemExit("no calibration captures passed QC")
    px = g["rectified_px"]
    ppm = px / g["image_mm"]
    lay = calibration_layout(px)
    plate_log = pd.read_csv(P["plate_log_csv"]).set_index("plate_id")
    params, rows = [], []
    for day, dd in cal.groupby("day"):
        bare = dd[dd["product"] == "bare"]
        clean = dd[dd["product"] == "clean"]
        if bare.empty or clean.empty:
            print(f"day {day}: need bare and clean calibration photos, skipping")
            continue
        ring_ref = float(dd.ring_lin.median())
        bare_lin, clean_lin = load_mean(bare, ring_ref), load_mean(clean, ring_ref)
        for pid, pp in dd.groupby("plate_id"):
            prod = pp["product"].iloc[0]
            if prod == "bare":
                continue
            ref = bare_lin if prod == "clean" else clean_lin
            T, V, r2, s_mm, rmse, a, ell = fit_pair(ref, load_mean(pp, ring_ref), ppm, lay)
            actual = plate_log.loc[pid, "actual_mg_cm2"] if pid in plate_log.index else np.nan
            meta = {"plate_id": pid, "product": prod, "dose_mg_cm2": float(pp.dose_mg_cm2.iloc[0]),
                    "actual_mg_cm2": None if pd.isna(actual) else float(actual), "day": int(day),
                    "r2_rgb": r2.round(4).tolist(), "edge_rmse": rmse, "n_photos": len(pp)}
            params.append(FilmParams(pid, T.round(5).tolist(), V.round(5).tolist(), round(s_mm, 4),
                                     round(a, 4), round(ell, 3), meta))
            rows.append({**{k: v for k, v in meta.items() if k != "r2_rgb"}, "T_r": T[0], "T_g": T[1], "T_b": T[2],
                         "V_r": V[0], "V_g": V[1], "V_b": V[2], "sigma_mm": s_mm, "a": a, "ell_mm": ell,
                         "r2_min": float(r2.min())})
    if not rows:
        raise SystemExit("no plate could be fitted: each day needs QC-passed bare AND clean calibration photos")
    save_params(params, P["film_params_json"])
    df = pd.DataFrame(rows)
    ensure_dir(P["results_dir"])
    df.to_csv(os.path.join(P["results_dir"], "optics_per_plate.csv"), index=False)
    summ = df.groupby(["product", "dose_mg_cm2"]).agg(
        n=("plate_id", "count"), T_mean=("T_g", "mean"), T_sd=("T_g", "std"), V_mean=("V_g", "mean"),
        V_sd=("V_g", "std"), sigma_mm=("sigma_mm", "mean"), a=("a", "mean"), r2_min=("r2_min", "min")).round(4)
    summ.to_csv(os.path.join(P["results_dir"], "optics_summary.csv"))
    print(summ.to_string())


if __name__ == "__main__":
    main()
