"""Download ISIC 2019 training data (CC BY-NC 4.0) and extract only melanoma (MEL) and nevus (NV) images.

Source (verified 2026-12-02): https://isic-archive.s3.amazonaws.com/challenges/2019/
  ISIC_2019_Training_Input.zip        9,771,618,190 bytes, 25,331 images
  ISIC_2019_Training_GroundTruth.csv  (MEL 4,522; NV 12,875)
  ISIC_2019_Training_Metadata.csv     (age, site, lesion_id, sex)

Cite: Tschandl et al. 2018 (HAM10000); Codella et al. 2018 (ISIC 2017); Combalia et al. 2019 (BCN20000).
Usage: python scripts/00_download_isic.py [--max-per-class 300]   (small subset for a quick pilot)
"""
from __future__ import annotations

import argparse
import os
import sys
import urllib.request
import zipfile

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sunshift import ensure_dir, load_config  # noqa: E402

BASE = "https://isic-archive.s3.amazonaws.com/challenges/2019/"
FILES = ["ISIC_2019_Training_GroundTruth.csv", "ISIC_2019_Training_Metadata.csv", "ISIC_2019_Training_Input.zip"]


def fetch(url: str, dest: str) -> None:
    """Resumable download with a progress line."""
    have = os.path.getsize(dest) if os.path.exists(dest) else 0
    req = urllib.request.Request(url, headers={"Range": f"bytes={have}-"} if have else {})
    try:
        r = urllib.request.urlopen(req)
    except urllib.error.HTTPError as e:
        if e.code == 416:          # already complete
            return
        raise
    total = int(r.headers.get("Content-Length", 0)) + have
    mode = "ab" if have and r.status == 206 else "wb"
    done = have if mode == "ab" else 0
    with open(dest, mode) as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
            done += len(chunk)
            if total:
                print(f"\r{os.path.basename(dest)}: {done / 1e9:.2f} / {total / 1e9:.2f} GB", end="")
    print()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--max-per-class", type=int, default=0, help="0 = all")
    args = ap.parse_args()
    cfg = load_config(args.config)
    out = ensure_dir(cfg["paths"]["isic_dir"])
    for f in FILES[:2]:
        fetch(BASE + f, os.path.join(out, f))
    gt = pd.read_csv(os.path.join(out, FILES[0]))
    keep = gt[(gt.MEL == 1) | (gt.NV == 1)].copy()
    keep["label"] = (keep.MEL == 1).astype(int)
    if args.max_per_class:
        keep = keep.groupby("label", group_keys=False).apply(
            lambda d: d.sample(min(len(d), args.max_per_class), random_state=cfg["dataset"]["seed"]))
    wanted = set(keep.image)
    print(f"keeping {len(wanted)} images (MEL {int(keep.label.sum())}, NV {int((1 - keep.label).sum())})")
    zpath = os.path.join(out, FILES[2])
    fetch(BASE + FILES[2], zpath)
    img_dir = ensure_dir(os.path.join(out, "images"))
    with zipfile.ZipFile(zpath) as z:
        for n in z.namelist():
            stem = os.path.splitext(os.path.basename(n))[0]
            if stem in wanted and not os.path.exists(os.path.join(img_dir, stem + ".jpg")):
                with z.open(n) as src, open(os.path.join(img_dir, stem + ".jpg"), "wb") as dst:
                    dst.write(src.read())
    keep[["image", "label"]].to_csv(os.path.join(out, "mel_nv_labels.csv"), index=False)
    print("done ->", img_dir)


if __name__ == "__main__":
    main()
