"""Lesion-grouped train / validation / phantom-pool split, near-duplicate removal, and
skin-tone-stratified selection of the printed phantom set.

Leakage rules (why this script exists):
  1. Splits are grouped by lesion_id, so no lesion has images on both sides.
  2. Every phantom candidate is perceptual-hashed against every training image; near
     duplicates (Hamming <= phash_max_hamming) are dropped.
  3. Phantoms are chosen before any model sees data and never change afterwards.
Outputs: splits.csv (image, label, split), phantoms.csv (+ ITA), phantom_contact_sheet.jpg
for the manual artefact review (swap any phantom with ink, ruler, or heavy hair; log the swap).
"""
from __future__ import annotations

import argparse
import os
import sys

import cv2
import imagehash
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.model_selection import GroupShuffleSplit

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sunshift import ensure_dir, load_config  # noqa: E402
from sunshift.skin import ita, ita_category  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--labels", help="CSV with image,label (default: isic_dir/mel_nv_labels.csv)")
    ap.add_argument("--images", help="image folder (default: isic_dir/images)")
    ap.add_argument("--metadata", help="metadata CSV with lesion_id (optional)")
    args = ap.parse_args()
    cfg = load_config(args.config)
    P, D = cfg["paths"], cfg["dataset"]
    rng = np.random.default_rng(D["seed"])
    labels = pd.read_csv(args.labels or os.path.join(P["isic_dir"], "mel_nv_labels.csv"))
    img_dir = args.images or os.path.join(P["isic_dir"], "images")
    labels["path"] = [os.path.join(img_dir, f"{i}.jpg") for i in labels.image]
    labels = labels[[os.path.exists(p) for p in labels.path]].reset_index(drop=True)
    meta_path = args.metadata or os.path.join(P["isic_dir"], "ISIC_2019_Training_Metadata.csv")
    if os.path.exists(meta_path):
        md = pd.read_csv(meta_path)[["image", "lesion_id"]]
        labels = labels.merge(md, on="image", how="left")
    else:
        labels["lesion_id"] = np.nan
    labels["group"] = labels.lesion_id.astype(object).fillna(labels.image).astype(str)

    g1 = GroupShuffleSplit(1, test_size=D["phantom_pool_frac"], random_state=D["seed"])
    rest_idx, pool_idx = next(g1.split(labels, groups=labels.group))
    rest = labels.iloc[rest_idx]
    g2 = GroupShuffleSplit(1, test_size=D["val_frac"], random_state=D["seed"] + 1)
    tr_i, va_i = next(g2.split(rest, groups=rest.group))
    labels["split"] = "phantom_pool"
    labels.loc[rest.index[tr_i], "split"] = "train"
    labels.loc[rest.index[va_i], "split"] = "val"

    # near-duplicate screen: phantom pool vs train
    print("hashing ...")
    def ph(p):
        return imagehash.phash(Image.open(p).convert("RGB").resize((256, 256)))
    train_hashes = [ph(p) for p in labels.path[labels.split == "train"]]
    th = np.array([np.array(h.hash, bool).ravel() for h in train_hashes])
    pool = labels[labels.split == "phantom_pool"].copy()
    keep, sizes, itas = [], [], []
    for p in pool.path:
        h = np.array(ph(p).hash, bool).ravel()
        dmin = int((th != h).sum(1).min()) if len(th) else 64
        im = cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2RGB)
        side = min(im.shape[:2])
        sq = im[(im.shape[0] - side) // 2:(im.shape[0] + side) // 2, (im.shape[1] - side) // 2:(im.shape[1] + side) // 2]
        keep.append(dmin > D["phash_max_hamming"])
        sizes.append(side)
        itas.append(ita(sq))
    pool["min_hamming_to_train"] = [int(k) for k in keep]
    pool["side_px"], pool["ita"] = sizes, itas
    pool = pool[np.array(keep) & (pool.side_px >= D["min_side_px"]) & pool.ita.notna()]
    print(f"phantom candidates after screening: {len(pool)}")

    # skin-tone-stratified choice: within each class, sample evenly across ITA quintiles so the
    # (light-skewed) archive still yields the widest available spread
    chosen = []
    n = D["n_phantoms_per_class"]
    for lab, d in pool.groupby("label"):
        d = d.copy()
        d["q"] = pd.qcut(d.ita.rank(method="first"), q=min(5, len(d)), labels=False)
        per = int(np.ceil(n / d.q.nunique()))
        pick = d.groupby("q", group_keys=False).apply(lambda x: x.sample(min(len(x), per), random_state=D["seed"]))
        if len(pick) < n:
            extra = d.drop(pick.index)
            pick = pd.concat([pick, extra.sample(min(len(extra), n - len(pick)), random_state=D["seed"])])
        chosen.append(pick.sample(min(n, len(pick)), random_state=D["seed"]))
    short = {int(lab): int(len(c)) for lab, c in zip(sorted(pool.label.unique()), chosen) if len(c) < n}
    if short or pool.label.nunique() < 2:
        raise SystemExit(f"not enough screened phantom candidates per class (need {n}): {short or 'a class is missing'}; "
                         "raise phantom_pool_frac or check the pHash / size screens")
    ph_df = pd.concat(chosen).sample(frac=1, random_state=D["seed"]).reset_index(drop=True)
    ph_df["tile"] = np.arange(len(ph_df))
    ph_df["ita_cat"] = [ita_category(v) for v in ph_df.ita]
    labels.loc[labels.image.isin(ph_df.image), "split"] = "phantom"

    ensure_dir(os.path.dirname(P["splits_csv"]))
    labels[["image", "label", "group", "split", "path"]].to_csv(P["splits_csv"], index=False)
    ph_df[["tile", "image", "label", "ita", "ita_cat", "path"]].to_csv(P["phantoms_csv"], index=False)
    print(labels.split.value_counts().to_string())
    print(ph_df.groupby(["label", "ita_cat"]).size().to_string())

    # contact sheet for manual review
    th_px = 160
    cols = 12
    rows = int(np.ceil(len(ph_df) / cols))
    sheet = np.full((rows * (th_px + 24), cols * th_px, 3), 255, np.uint8)
    for i, r in ph_df.iterrows():
        im = cv2.imread(r.path)
        side = min(im.shape[:2])
        im = im[(im.shape[0] - side) // 2:(im.shape[0] + side) // 2, (im.shape[1] - side) // 2:(im.shape[1] + side) // 2]
        y, x = divmod(i, cols)
        sheet[y * (th_px + 24):y * (th_px + 24) + th_px, x * th_px:(x + 1) * th_px] = cv2.resize(im, (th_px, th_px))
        cv2.putText(sheet, f"{r.tile} {'MEL' if r.label else 'NV'} {r.ita:.0f}", (x * th_px + 4, y * (th_px + 24) + th_px + 17),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.imwrite(os.path.join(os.path.dirname(P["phantoms_csv"]), "phantom_contact_sheet.jpg"), sheet)


if __name__ == "__main__":
    main()
