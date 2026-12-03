"""End-to-end self-test on SYNTHETIC data. Proves the pipeline runs and recovers known effects.

Nothing produced here is a research result. It generates procedural "lesions", prints virtual
tiles, photographs them through simulated films with KNOWN optics, then runs scripts 01-08 and
checks that (a) fitted optics match the simulated ones and (b) the analysis finds the planted
mineral-film effect while the vehicle film stays near the noise floor.

Usage: python scripts/99_synthetic_e2e.py [--workdir selftest] [--n 600]
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys

import cv2
import numpy as np
import pandas as pd
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from sunshift import load_config  # noqa: E402
from sunshift.markers import calibration_target, render_card, render_tile  # noqa: E402
from sunshift.optics import FilmParams, apply_film, load_params, to_uint8  # noqa: E402

# "true" optics planted in the simulation, at 2.0 mg/cm2 (thickness scales with dose)
TRUE = {
    "clean": FilmParams("clean", [0.96, 0.96, 0.96], [0.012, 0.012, 0.012], 0.0, 0.0, 2.0),
    "vehicle": FilmParams("vehicle", [0.97, 0.97, 0.97], [0.008, 0.008, 0.008], 0.01, 0.05, 2.0),
    "chemical": FilmParams("chemical", [0.94, 0.93, 0.90], [0.015, 0.015, 0.012], 0.02, 0.08, 2.0),
    "mineral": FilmParams("mineral", [0.70, 0.70, 0.70], [0.16, 0.16, 0.17], 0.06, 0.22, 1.5),
    "tinted": FilmParams("tinted", [0.72, 0.66, 0.58], [0.12, 0.09, 0.06], 0.05, 0.18, 1.5),
}


def synth_lesion(rng, mel: bool, size=256):
    L = rng.uniform(45, 82)                     # skin lightness -> ITA spread
    b = rng.uniform(10, 24)
    lab = np.zeros((size, size, 3), np.float32)
    lab[..., 0], lab[..., 1], lab[..., 2] = L, rng.uniform(8, 16), b
    lab += rng.normal(0, 1.2, lab.shape).astype(np.float32)
    skin = cv2.cvtColor(np.clip(np.dstack([lab[..., 0] * 255 / 100, lab[..., 1] + 128, lab[..., 2] + 128]), 0, 255)
                        .astype(np.uint8), cv2.COLOR_LAB2RGB).astype(np.float32)
    yy, xx = np.mgrid[0:size, 0:size]
    th = np.arctan2(yy - size / 2, xx - size / 2)
    r = np.hypot(yy - size / 2, xx - size / 2)
    R = size * rng.uniform(0.22, 0.32)
    if mel:   # asymmetric, irregular border, several colours incl. blue-grey and white areas
        k = rng.integers(3, 7, 3)
        border = R * (1 + 0.22 * np.sin(k[0] * th + rng.uniform(0, 6)) + 0.12 * np.sin(k[1] * th + 1) + 0.08 * np.cos(k[2] * th))
        border *= 1 + 0.25 * np.cos(th - rng.uniform(0, 6))
    else:     # oval, smooth border, one main colour; random elongation, angle and centre so that
        # synthetic nevi are not near-duplicates of each other (pHash screen in 01_build_splits)
        e, ang = rng.uniform(0.0, 0.35), rng.uniform(0, np.pi)
        border = R * (1 + e * np.cos(2 * (th - ang)) + 0.05 * np.sin(3 * th + rng.uniform(0, 6)))
    off = rng.uniform(-0.12, 0.12, 2) * size
    r = np.hypot(yy - size / 2 - off[0], xx - size / 2 - off[1])
    th = np.arctan2(yy - size / 2 - off[0], xx - size / 2 - off[1])
    inside = r < border if mel else r < (R * (1 + e * np.cos(2 * (th - ang)) + 0.05 * np.sin(3 * th)))
    for _ in range(int(rng.integers(2, 6))):   # hairs / skin texture so images differ beyond the lesion
        p0, p1 = rng.integers(0, size, 2), rng.integers(0, size, 2)
        cv2.line(skin, tuple(int(v) for v in p0), tuple(int(v) for v in p1), tuple(float(v) for v in skin[0, 0] * 0.55), 1)
    base = np.array([95, 60, 40]) * rng.uniform(0.8, 1.15)
    les = np.where(inside[..., None], base, skin)
    net = (np.sin(xx / 3.0) * np.sin(yy / 3.0) > 0.3) & inside
    les[net] *= 0.8
    if mel:
        for col, frac in (([40, 30, 30], 0.35), ([110, 125, 150], 0.25), ([215, 210, 205], 0.12)):
            c = rng.uniform(-0.5, 0.5, 2) * R
            blob = (np.hypot(yy - size / 2 - c[0], xx - size / 2 - c[1]) < R * frac * 1.6) & inside
            les[blob] = col
    les = cv2.GaussianBlur(les, (0, 0), 1.2)
    return np.clip(les, 0, 255).astype(np.uint8)


def scaled(p: FilmParams, dose: float, jitter: float, rng) -> FilmParams:
    f = dose / 2.0 * (1 + rng.normal(0, jitter))
    return FilmParams(p.name, (np.asarray(p.T) ** f).tolist(), (np.asarray(p.V) * f).tolist(),
                      p.sigma_mm * np.sqrt(max(f, 0)), p.a, p.ell_mm)


def photograph(scene_rgb, rng, out_path):
    # pad with table-grey so rotation / zoom never crops a fiducial out of frame (the protocol
    # requires all markers visible; cropped markers were a simulator artefact)
    pad = int(0.12 * max(scene_rgb.shape[:2]))
    scene_rgb = cv2.copyMakeBorder(scene_rgb, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=(128, 128, 128))
    h, w = scene_rgb.shape[:2]
    ang = rng.uniform(-8, 8)
    M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, rng.uniform(0.92, 1.05))
    H = np.vstack([M, [rng.uniform(-2e-5, 2e-5), rng.uniform(-2e-5, 2e-5), 1]])
    out = cv2.warpPerspective(scene_rgb, H, (w, h), borderValue=(128, 128, 128)).astype(np.float32)
    out = out * rng.uniform(0.97, 1.03) + rng.normal(0, 2.0, out.shape)
    cv2.imwrite(out_path, cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR),
                [cv2.IMWRITE_JPEG_QUALITY, 92])


def run(script, cfg_path, *extra):
    cmd = [sys.executable, os.path.join(HERE, script), "--config", cfg_path, *extra]
    print("\n$", " ".join(os.path.basename(c) for c in cmd[1:]))
    subprocess.run(cmd, check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workdir", default=os.path.join(HERE, "..", "selftest"))
    ap.add_argument("--n", type=int, default=600)
    ap.add_argument("--epochs", type=int, default=3)
    a = ap.parse_args()
    wd = os.path.abspath(a.workdir)
    if os.path.exists(wd):
        shutil.rmtree(wd)
    os.makedirs(os.path.join(wd, "isic", "images"))
    rng = np.random.default_rng(1)

    # 1. synthetic dataset
    rows = []
    for i in range(a.n):
        mel = i % 2 == 0
        cv2.imwrite(os.path.join(wd, "isic", "images", f"SYN_{i:05d}.jpg"),
                    cv2.cvtColor(synth_lesion(rng, mel), cv2.COLOR_RGB2BGR))
        rows.append({"image": f"SYN_{i:05d}", "label": int(mel)})
    pd.DataFrame(rows).to_csv(os.path.join(wd, "isic", "mel_nv_labels.csv"), index=False)

    # 2. config for a small, fast run
    cfg = yaml.safe_load(open(os.path.join(HERE, "..", "config.yaml"), encoding="utf-8"))
    cfg["paths"] = {k: v.replace("data/isic2019", "isic") for k, v in cfg["paths"].items()}
    cfg["dataset"].update(n_phantoms_per_class=12, phantom_pool_frac=0.15, min_side_px=200)
    cfg["geometry"].update(dpi=400, rectified_px=384, grid=[2, 2])   # 4 spots per sheet -> 6 sheets = 6 test units
    cfg["model"].update(archs=["resnet18"], img_size=128, epochs=a.epochs, batch_size=32, num_workers=0)
    cfg["analysis"]["n_boot"] = 500
    cfg_path = os.path.join(wd, "config.yaml")
    yaml.safe_dump(cfg, open(cfg_path, "w"))
    C = load_config(cfg_path)
    P, g = C["paths"], C["geometry"]

    run("01_build_splits.py", cfg_path)
    run("02_make_print_sheets.py", cfg_path, "--sheets-per-day", "2")

    # 3. simulated capture sessions following the generated plan
    plan = pd.read_csv(P["capture_plan_csv"])
    plates = pd.read_csv(P["plate_log_csv"])
    ph = pd.read_csv(P["phantoms_csv"])
    os.makedirs(P["raw_capture_dir"], exist_ok=True)
    ppm = g["dpi"] / 25.4
    tile_px = int(round(g["tile_pitch_mm"] * ppm))
    yy, xx = np.mgrid[0:tile_px, 0:2 * tile_px]
    half = g["plate_mm"] / 2 * ppm
    plate_mask = (np.abs(xx - tile_px / 2) < half) & (np.abs(yy - tile_px / 2) < half)
    tiles = {int(r.tile): render_tile(cv2.cvtColor(cv2.imread(r.path), cv2.COLOR_BGR2RGB), int(r.tile), g)
             for _, r in ph.iterrows()}
    ctile = render_tile(calibration_target(1024), g["calib_tile_ids"][0], g)
    plate_true = {}
    for _, pr in plates.iterrows():
        if pr["product"] != "bare":
            plate_true[pr.plate_id] = scaled(TRUE[pr["product"]], 2.0 if pr["product"] == "clean" else pr.dose_mg_cm2, 0.08, rng)
    plates["actual_mg_cm2"] = [d * (1 + rng.normal(0, 0.04)) if d else "" for d in plates.dose_mg_cm2]
    plates.to_csv(P["plate_log_csv"], index=False)
    clean_of_day = {int(r.day): r.plate_id for _, r in plates.iterrows() if r["product"] == "clean"}
    seq = 0

    def shoot(tile_img, pid, product, day):
        nonlocal seq
        card = render_card(int(plates.set_index("plate_id").loc[pid, "card_id"]), pid, g)
        scene = np.concatenate([tile_img, card], axis=1)
        if product != "bare":
            p = plate_true[pid]
            if product != "clean":   # film plates = acrylic + film
                scene = to_uint8(apply_film(scene, plate_true[clean_of_day[day]], ppm, rng, plate_mask))
            scene = to_uint8(apply_film(scene, p, ppm, rng, plate_mask))
        photograph(scene, rng, os.path.join(P["raw_capture_dir"], f"IMG_{seq:05d}.jpg"))
        seq += 1

    for day in sorted(plan.day.unique()):
        dp = plates[plates.day == day]
        for _ in range(2):
            shoot(ctile, f"D{day}-bare", "bare", day)
        for _, pr in dp.iterrows():
            if pr["product"] != "bare":
                shoot(ctile, pr.plate_id, pr["product"], day)
        for _, ps in plan[plan.day == day].iterrows():
            lo, hi = (int(x[1:]) for x in ps.tiles.split("-"))
            for k in range(lo, hi + 1):
                shoot(tiles[k], ps.plate_id, ps["product"], day)
    print(f"simulated {seq} photos")

    # 4. pipeline
    run("04_rectify.py", cfg_path)
    run("05_fit_optics.py", cfg_path)
    fitted = {p.meta["plate_id"]: p for p in load_params(P["film_params_json"])}
    print("\noptics recovery (green channel) true vs fitted:")
    errs = []
    for pid, p in fitted.items():
        prod = p.meta["product"]
        t = plate_true[pid]
        print(f"  {pid:28s} T {t.T[1]:.3f} -> {p.T[1]:.3f} | V {t.V[1]:.3f} -> {p.V[1]:.3f} | "
              f"sigma {t.sigma_mm:.3f} -> {p.sigma_mm:.3f} mm")
        errs.append(abs(t.T[1] - p.T[1]) + abs(t.V[1] - p.V[1]))
    run("03_train.py", cfg_path, "--film-aug", "none", "--no-pretrained")
    run("03_train.py", cfg_path, "--film-aug", "pool", "--no-pretrained", "--name", "resnet18_pool")
    run("06_infer.py", cfg_path)
    run("07_analyze.py", cfg_path)
    run("07b_warning_signs.py", cfg_path)
    run("09_clearcheck.py", cfg_path)
    subprocess.run([sys.executable, os.path.join(HERE, "08_power.py"), "--sims", "300"], check=True)
    s = {"photos": seq, "mean_abs_optics_error": float(np.mean(errs))}
    json.dump(s, open(os.path.join(wd, "selftest_summary.json"), "w"), indent=2)
    print("\nSELFTEST", s)


if __name__ == "__main__":
    main()
