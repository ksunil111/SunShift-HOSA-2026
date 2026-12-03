"""Turn raw phone photos into an analysis-ready, self-labelled image table.

For every photo in raw_capture_dir (processed in filename order = shooting order):
  * find the plate card (ArUco id 480-799) -> plate_id, product, dose, capture day
  * find the tile markers -> tile k -> lesion (phantom), calibration target or in-vivo frame
  * warp the 30 mm lesion window (20 mm for in-vivo frames) to a fixed square
  * compute QC (sharpness, clipping, reprojection error)
  * number repeated bare / clean passes of the same tile (rep 1 = first, rep 2 = second)
Writes rectified PNGs and qc.csv. Photos with no card or no tile are listed with a reason so
nothing disappears silently. Rows failing QC are flagged, never deleted.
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
from sunshift.markers import detect, quality, rectify  # noqa: E402

CARD_LO, CARD_HI = 480, 800
EXTS = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".heic")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--min-ring-sharpness-frac", type=float, default=0.5,
                    help="QC: ring sharpness must be >= this fraction of the day/kind median (film-independent)")
    ap.add_argument("--max-reproj", type=float, default=3.0)
    args = ap.parse_args()
    cfg = load_config(args.config)
    P, g = cfg["paths"], cfg["geometry"]
    plates = pd.read_csv(P["plate_log_csv"]).set_index("card_id")
    phantoms = pd.read_csv(P["phantoms_csv"]).set_index("tile")
    out = ensure_dir(P["rectified_dir"])
    calib_ids = set(g["calib_tile_ids"])
    f0 = g["frame_tile_ids_start"]
    rows = []
    files = sorted(f for f in os.listdir(P["raw_capture_dir"]) if f.lower().endswith(EXTS))
    for seq, fn in enumerate(files):
        img = cv2.imread(os.path.join(P["raw_capture_dir"], fn))
        if img is None:
            rows.append({"file": fn, "status": "unreadable"})
            continue
        _, ids = detect(img, g["aruco_dict"])
        cards = sorted({i for i in ids if CARD_LO <= i < CARD_HI})
        if len(cards) != 1:
            rows.append({"file": fn, "seq": seq, "status": f"card_count_{len(cards)}"})
            continue
        card = cards[0]
        if card not in plates.index:
            rows.append({"file": fn, "seq": seq, "status": f"unknown_card_{card}"})
            continue
        pmeta = plates.loc[card]
        found = [r for r in rectify(img, g) if r["tile"] < CARD_LO // 4 or r["tile"] in calib_ids
                 or f0 <= r["tile"] < f0 + 40]
        if not found:
            rows.append({"file": fn, "seq": seq, "status": "no_tile", "plate_id": pmeta.plate_id})
            continue
        for r in found:
            k = r["tile"]
            if k in calib_ids:
                kind, lesion, label = "calib", f"CAL{k}", np.nan
            elif f0 <= k < f0 + 40:
                kind, lesion, label = "invivo", f"F{k - f0:02d}", np.nan
                r = next((x for x in rectify(img, g, window_mm=g["frame_window_mm"],
                                             inner_mm=g["frame_window_mm"] / 2 + 1.0) if x["tile"] == k), r)
            elif k in phantoms.index:
                kind, lesion, label = "phantom", f"T{k:03d}", int(phantoms.loc[k, "label"])
            else:
                rows.append({"file": fn, "seq": seq, "status": f"tile_not_in_phantoms_{k}"})
                continue
            name = f"{lesion}__{pmeta.plate_id}__{seq:05d}.png"
            cv2.imwrite(os.path.join(out, name), r["image"])
            rows.append({"file": fn, "seq": seq, "status": "ok", "kind": kind, "lesion_id": lesion, "label": label,
                         "tile": k, "plate_id": pmeta.plate_id, "day": int(pmeta.day), "product": pmeta["product"],
                         "dose_mg_cm2": float(pmeta.dose_mg_cm2), "plate_rep": int(pmeta.rep),
                         "rectified": os.path.join(out, name), "n_markers": r["n_markers"],
                         "reproj_rmse_px": r["reproj_rmse_px"], "ring_sharpness": r["ring_sharpness"], "ring_lin": r["ring_lin"],
                         **quality(r["image"])})
    qc = pd.DataFrame(rows)
    if "status" in qc and (qc.status == "ok").any():
        ok = qc.status == "ok"
        # repeated bare/clean passes of a tile within a day -> rep 1, 2, ...
        qc.loc[ok, "pass_rep"] = qc[ok].groupby(["lesion_id", "plate_id"]).cumcount() + 1
        # Focus QC uses the fiducial ring outside the plate, judged against the median of the same day and
        # kind, so a film's own blur can never cause a rejection. Lesion-window "sharpness" is kept as a
        # descriptive column (it is partly an OUTCOME of the film), never as an exclusion rule.
        med = qc[ok].groupby(["day", "kind"]).ring_sharpness.transform("median")
        qc["ring_sharp_rel"] = qc.ring_sharpness / med
        qc["qc_pass"] = ok & (qc.ring_sharp_rel >= args.min_ring_sharpness_frac) \
            & (qc.reproj_rmse_px <= args.max_reproj) & (qc.clip_hi_frac < 0.02)             & ((qc.kind != "calib") | (qc.n_markers >= 3))   # optics need the most accurate geometry
    qc.to_csv(P["qc_csv"], index=False)
    print(qc.status.value_counts().to_string())
    if "qc_pass" in qc:
        print(f"QC pass: {int(qc.qc_pass.sum())} / {int((qc.status == 'ok').sum())}")


if __name__ == "__main__":
    main()
