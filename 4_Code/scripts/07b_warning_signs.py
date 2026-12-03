"""PRIMARY ANALYSIS: does sunscreen hide melanoma's visual warning signs?

Measured straight from the aligned photos, no AI involved. For every lesion, the lesion outline is
found once on its bare photos; because every capture is pixel-aligned by the ArUco markers, the SAME
outline is reused on every film photo of that lesion. Three warning-sign measures, matching the
dermoscopy ABCD rule:

  C  colour contrast      CIE76 colour difference (Delta E) between the spot and the skin around it
  B  border sharpness     mean brightness gradient across the spot's border (L* units per mm)
  D  pattern detail       spread of fine brightness detail inside the spot (network, dots, globules),
                          L* minus a 1 mm blur, standard deviation

Outcome = % change versus the same lesion photographed bare (mean of the bare passes).
Noise floor = % difference between the two bare passes (repeatability coefficient, RC).
Pre-registered primary test: colour contrast, mineral 2.0 mg/cm^2 vs clean plate, Wilcoxon signed-rank on
SHEET averages (each sheet has its own plates, so sheets are the independent units).
Writes results/warning_signs.csv, warning_signs_conditions.csv, warning_signs_summary.md and
fig_warning_signs.png.
"""
from __future__ import annotations

import argparse
import os
import sys

import cv2
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sunshift import ensure_dir, load_config  # noqa: E402
from sunshift.stats import (cluster_bootstrap_ci, holm, repeatability, sheet_level_wilcoxon,  # noqa: E402
                            wilcoxon_paired)

FEATURES = {"C_colour_contrast": "Colour contrast (C)", "B_border_sharpness": "Border sharpness (B)",
            "D_pattern_detail": "Pattern detail (D)"}


def lab_of(path: str) -> np.ndarray:
    rgb = cv2.cvtColor(cv2.imread(path), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)          # L 0-100, a/b signed


def disk(r_px: float) -> np.ndarray:
    r = max(1, int(round(r_px)))
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def segment(lab_bare: np.ndarray, ppm: float) -> np.ndarray | None:
    """Lesion mask from the bare photo: Otsu on smoothed L*, darker side, largest central component."""
    L = cv2.GaussianBlur(lab_bare[..., 0], (0, 0), 0.3 * ppm)
    u8 = np.clip(L * 2.55, 0, 255).astype(np.uint8)
    _, m = cv2.threshold(u8, 0, 1, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, disk(0.3 * ppm))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, disk(0.3 * ppm))
    n, lab, stats, cent = cv2.connectedComponentsWithStats(m)
    if n <= 1:
        return None
    h, w = m.shape
    best, score = None, -1
    for i in range(1, n):
        cx, cy = cent[i]
        central = abs(cx - w / 2) < w / 4 and abs(cy - h / 2) < h / 4
        s = stats[i, cv2.CC_STAT_AREA] * (2 if central else 1)
        if s > score:
            best, score = i, s
    mask = (lab == best).astype(np.uint8)
    ff = mask.copy()                                       # fill holes
    cv2.floodFill(ff, np.zeros((h + 2, w + 2), np.uint8), (0, 0), 1)
    mask = mask | (1 - ff)
    frac = mask.mean()
    if not 0.03 <= frac <= 0.85:                           # no usable skin ring or no lesion found
        return None
    return mask.astype(bool)


def regions(mask: np.ndarray, ppm: float) -> dict:
    h, w = mask.shape
    edge = int(round(0.5 * ppm))
    inner = np.zeros_like(mask)
    inner[edge:h - edge, edge:w - edge] = True
    m8 = mask.astype(np.uint8)
    dil = cv2.dilate(m8, disk(0.6 * ppm)).astype(bool)
    core = cv2.erode(m8, disk(0.6 * ppm)).astype(bool)
    band = cv2.dilate(m8, disk(0.3 * ppm)).astype(bool) & ~cv2.erode(m8, disk(0.3 * ppm)).astype(bool)
    return {"skin": ~dil & inner, "core": core, "band": band & inner}


def features(lab: np.ndarray, R: dict, ppm: float) -> dict:
    out = {k: np.nan for k in FEATURES}
    if R["skin"].sum() > 200 and R["core"].sum() > 200:
        out["C_colour_contrast"] = float(np.linalg.norm(lab[R["core"]].mean(0) - lab[R["skin"]].mean(0)))
    L = lab[..., 0]
    if R["band"].sum() > 100:
        gx = cv2.Sobel(L, cv2.CV_32F, 1, 0, ksize=3) / 8
        gy = cv2.Sobel(L, cv2.CV_32F, 0, 1, ksize=3) / 8
        out["B_border_sharpness"] = float(np.hypot(gx, gy)[R["band"]].mean() * ppm)
    if R["core"].sum() > 200:
        hp = L - cv2.GaussianBlur(L, (0, 0), 1.0 * ppm)
        out["D_pattern_detail"] = float(hp[R["core"]].std())
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    args = ap.parse_args()
    cfg = load_config(args.config)
    P, g, A = cfg["paths"], cfg["geometry"], cfg["analysis"]
    out = ensure_dir(P["results_dir"])
    ppm = g["rectified_px"] / g["image_mm"]
    per_page = g["grid"][0] * g["grid"][1]   # lesions on one sheet share plates -> sheet = test unit
    qc = pd.read_csv(P["qc_csv"])
    q = qc[(qc.status == "ok") & (qc.kind == "phantom") & qc.qc_pass.astype(bool)].copy()

    rows, n_fail = [], 0
    for lesion, d in q.groupby("lesion_id"):
        bare = d[d["product"] == "bare"]
        if bare.empty:
            continue
        labs = {p: lab_of(p) for p in d.rectified}
        mask = segment(np.mean([labs[p] for p in bare.rectified], 0), ppm)
        if mask is None:
            n_fail += 1
            continue
        R = regions(mask, ppm)
        for _, r in d.iterrows():
            rows.append({"lesion_id": lesion, "label": int(r.label), "product": r["product"],
                         "dose_mg_cm2": float(r.dose_mg_cm2), "plate_id": r.plate_id, "pass_rep": r.pass_rep,
                         "lesion_area_frac": float(mask.mean()), **features(labs[r.rectified], R, ppm)})
    df = pd.DataFrame(rows)
    if df.empty:
        raise SystemExit("no lesion could be measured")
    # % change vs the same lesion's bare mean
    for f in FEATURES:
        ref = df[df["product"] == "bare"].groupby("lesion_id")[f].mean()
        df[f + "_pct"] = 100 * (df[f] / df.lesion_id.map(ref) - 1)
    df.to_csv(os.path.join(out, "warning_signs.csv"), index=False)

    lines = ["# Does sunscreen hide melanoma warning signs? (auto-generated: do not edit numbers by hand)", "",
             f"Lesions measured: {df.lesion_id.nunique()} (outline could not be found on {n_fail}; excluded).",
             "Values are % change versus the same lesion photographed bare. Negative = the sign is harder to see.", ""]
    bare = df[df["product"] == "bare"]
    noise = {}
    for f, name in FEATURES.items():
        b = bare.pivot_table(index="lesion_id", columns="pass_rep", values=f + "_pct")
        if b.shape[1] >= 2:
            rp = repeatability(b.iloc[:, 0].values, b.iloc[:, 1].values)
            noise[f] = rp["RC"]
            lines.append(f"- Noise floor, {name}: two bare photos of the same spot differ by up to "
                         f"{rp['RC']:.1f}% (repeatability coefficient, n={rp['n']}).")
    lines.append("")

    per = df[~df["product"].isin(["bare"])].groupby(["lesion_id", "label", "product", "dose_mg_cm2"])[
        [f + "_pct" for f in FEATURES]].mean().reset_index()
    clean = per[per["product"] == "clean"].set_index("lesion_id")
    conds = [(p, d) for p, d in per[["product", "dose_mg_cm2"]].drop_duplicates().itertuples(index=False)
             if p != "clean"]
    crow = []
    for f, name in FEATURES.items():
        tmp = []
        for p, d in conds:
            x = per[(per["product"] == p) & (per.dose_mg_cm2 == d)].set_index("lesion_id")
            common = x.index.intersection(clean.index)
            sheets = np.array([int(str(i)[1:]) // per_page for i in common])
            w = sheet_level_wilcoxon(x.loc[common, f + "_pct"].values - clean.loc[common, f + "_pct"].values, sheets)
            wl = wilcoxon_paired(x.loc[common, f + "_pct"].values, clean.loc[common, f + "_pct"].values)
            est, lo, hi = cluster_bootstrap_ci(x[f + "_pct"].values, x.index.values, n_boot=A["n_boot"])
            extra = x.loc[common, f + "_pct"] - clean.loc[common, f + "_pct"]    # sunscreen effect beyond plastic
            xe, xlo, xhi = cluster_bootstrap_ci(extra.values, extra.index.values, n_boot=A["n_boot"])
            mel = x[x.label == 1][f + "_pct"]
            tmp.append({"feature": f, "condition": f"{p} {d:g}", "product": p, "dose": d, "n": len(x),
                        "mean_pct": est, "ci_lo": lo, "ci_hi": hi, "mel_mean_pct": float(mel.mean()),
                        "extra_vs_clean": xe, "extra_lo": xlo, "extra_hi": xhi,
                        "pct_beyond_noise": float(100 * (extra.abs() > noise.get(f, np.inf)).mean()),
                        "p_vs_clean": w["p"], "n_sheets": w["n_sheets"],
                        "rank_biserial": wl["rank_biserial"]})
        for t, ph in zip(tmp, holm([t["p_vs_clean"] for t in tmp])):
            t["p_holm"] = ph
        cm = clean[f + "_pct"]
        crow.append({"feature": f, "condition": "clean 0", "product": "clean", "dose": 0.0, "n": len(cm),
                     "mean_pct": float(cm.mean()), "ci_lo": np.nan, "ci_hi": np.nan,
                     "extra_vs_clean": 0.0, "extra_lo": np.nan, "extra_hi": np.nan,
                     "mel_mean_pct": float(cm[clean.label == 1].mean()), "pct_beyond_noise": np.nan,
                     "p_vs_clean": np.nan, "n_sheets": np.nan, "rank_biserial": np.nan, "p_holm": np.nan})
        crow.extend(tmp)
    res = pd.DataFrame(crow)
    res.to_csv(os.path.join(out, "warning_signs_conditions.csv"), index=False)

    prim = res[(res.feature == "C_colour_contrast") & (res.condition == "mineral 2")]
    if len(prim):
        r = prim.iloc[0]
        lines.append(f"**PRIMARY (pre-registered): colour contrast under mineral sunscreen 2.0 mg/cm^2 changed by "
                     f"{r.mean_pct:+.1f}% (95% CI {r.ci_lo:+.1f} to {r.ci_hi:+.1f}) vs bare, which is "
                     f"{r.extra_vs_clean:+.1f} percentage points (95% CI {r.extra_lo:+.1f} to {r.extra_hi:+.1f}) beyond "
                     f"the clear plastic alone; versus the clean plate "
                     f"p = {r.p_vs_clean:.4g} (Wilcoxon on sheet averages, {int(r.n_sheets)} sheets; {int(r.n)} spots); "
                     f"for {r.pct_beyond_noise:.0f}% of spots the sunscreen's extra change exceeded the noise floor.**")
        lines.append("")
    for f, name in FEATURES.items():
        lines += [f"## {name}", "", "| condition | n | % change vs bare [95% CI] | extra vs clear plastic [95% CI] | melanomas only (vs bare) | spots beyond noise | p vs clean (Holm, sheet level) |",
                  "|---|---|---|---|---|---|---|"]
        for _, r in res[res.feature == f].iterrows():
            ci = "" if np.isnan(r.ci_lo) else f" [{r.ci_lo:+.1f}, {r.ci_hi:+.1f}]"
            bn = "" if np.isnan(r.pct_beyond_noise) else f"{r.pct_beyond_noise:.0f}%"
            pv = "reference" if np.isnan(r.p_holm) else f"{r.p_holm:.3g}"
            xc = "reference" if np.isnan(r.extra_lo) else f"{r.extra_vs_clean:+.1f} [{r.extra_lo:+.1f}, {r.extra_hi:+.1f}]"
            lines.append(f"| {r.condition} | {int(r.n)} | {r.mean_pct:+.1f}{ci} | {xc} | {r.mel_mean_pct:+.1f} | {bn} | {pv} |")
        lines.append("")
    with open(os.path.join(out, "warning_signs_summary.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))

    # figure: one panel per warning sign, bars = mean % change with 95% CI, grey band = noise floor
    order = ["clean 0"] + sorted({c for c in res.condition if c != "clean 0"},
                                 key=lambda c: (["vehicle", "chemical", "mineral", "tinted"].index(c.split()[0])
                                                if c.split()[0] in ["vehicle", "chemical", "mineral", "tinted"] else 9, c))
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), sharey=False)
    for ax, (f, name) in zip(axes, FEATURES.items()):
        r = res[res.feature == f].set_index("condition").reindex(order)
        y = r.mean_pct.values
        err = np.vstack([y - r.ci_lo.values, r.ci_hi.values - y])
        colours = ["#8a9499" if c.startswith(("clean", "vehicle")) else "#d9621b" if c.startswith(("mineral", "tinted"))
                   else "#0b5d63" for c in order]
        ax.bar(range(len(order)), y, color=colours, yerr=np.nan_to_num(err), capsize=3)
        if f in noise:
            ax.axhspan(-noise[f], noise[f], color="0.85", zorder=0, label="noise floor")
        ax.axhline(0, color="0.3", lw=0.8)
        ax.set_xticks(range(len(order)), [c.replace(" ", "\n") for c in order], fontsize=8)
        ax.set_title(name)
        ax.set_ylabel("% change vs bare")
    axes[0].legend(loc="lower left", fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "fig_warning_signs.png"), dpi=200)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
