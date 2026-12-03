"""Run every trained model (and optionally MONET) on every QC-passed capture.

Also scores the ORIGINAL digital phantom images, so the analysis can report the print-and-
recapture gap (digital vs bare-print AUROC) before interpreting any film effect.
Output: predictions.csv (one row per image x model), embeddings_<model>.npz, monet_scores.csv.
"""
from __future__ import annotations

import argparse
import glob
import os
import sys

import cv2
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sunshift import device as pick_device, ensure_dir, load_config  # noqa: E402
from sunshift.models import MonetProbe, load_checkpoint, predict  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    args = ap.parse_args()
    cfg = load_config(args.config)
    P = cfg["paths"]
    dev = pick_device()
    qc = pd.read_csv(P["qc_csv"])
    caps = qc[(qc.status == "ok") & qc.qc_pass.astype(bool) & qc.kind.isin(["phantom", "invivo"])].copy()
    ph = pd.read_csv(P["phantoms_csv"])
    dig_dir = ensure_dir(os.path.join(P["results_dir"], "digital_phantoms"))
    dig = []
    for _, r in ph.iterrows():   # same square crop that was printed
        im = cv2.imread(r.path)
        s = min(im.shape[:2])
        y, x = (im.shape[0] - s) // 2, (im.shape[1] - s) // 2
        out = os.path.join(dig_dir, f"T{int(r.tile):03d}.png")
        cv2.imwrite(out, im[y:y + s, x:x + s])
        dig.append({"kind": "digital", "lesion_id": f"T{int(r.tile):03d}", "label": int(r.label), "product": "digital",
                    "dose_mg_cm2": 0.0, "plate_id": "digital", "pass_rep": 1, "day": 0, "rectified": out})
    table = pd.concat([caps, pd.DataFrame(dig)], ignore_index=True)
    table["img_idx"] = np.arange(len(table))
    out_rows = []
    for ck in sorted(glob.glob(os.path.join(P["models_dir"], "*.pt"))):
        model, meta = load_checkpoint(ck, dev)
        name = os.path.splitext(os.path.basename(ck))[0]
        z, emb = predict(model, table.rectified.tolist(), meta["img_size"], dev, temperature=meta["temperature"])
        np.savez_compressed(os.path.join(P["results_dir"], f"embeddings_{name}.npz"), emb=emb, idx=table.img_idx.values)
        t = table.copy()
        t["model"], t["logit"], t["prob"] = name, z, 1 / (1 + np.exp(-z))
        t["threshold"], t["film_aug"] = meta["threshold"], meta.get("film_aug", "none")
        t["flag"] = (z >= meta["threshold"]).astype(int)
        out_rows.append(t)
        print(f"{name}: {len(t)} images scored")
    if not out_rows:
        raise SystemExit("no checkpoints found in models_dir")
    pred = pd.concat(out_rows, ignore_index=True)
    ensure_dir(os.path.dirname(P["predictions_csv"]))
    pred.to_csv(P["predictions_csv"], index=False)
    if cfg["monet"]["enabled"]:
        probe = MonetProbe(cfg["monet"]["hf_id"], dev)
        sc = probe.scores(table.rectified.tolist(), cfg["monet"]["concepts"])
        pd.concat([table[["img_idx", "kind", "lesion_id", "label", "product", "dose_mg_cm2", "plate_id", "pass_rep"]]
                   .reset_index(drop=True), sc], axis=1).to_csv(os.path.join(P["results_dir"], "monet_scores.csv"), index=False)
        print("MONET concept scores written")


if __name__ == "__main__":
    main()
