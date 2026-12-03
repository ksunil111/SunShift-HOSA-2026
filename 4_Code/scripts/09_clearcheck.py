"""AIM 2 - ClearCheck: can machine learning tell, from ONE skin-spot photo, that sunscreen is hiding
melanoma warning signs, so the photo can be flagged "clean the skin and retake"?

Trained and tested only on the team's own photos. Ground truth comes from Aim 1 (07b_warning_signs.py):
  task "hidden"  = the spot's colour contrast fell, BEYOND the clear plastic alone, by more than the
                   bare-photo noise floor (RC)                                                     <- primary
  task "film"    = any product layer present (vehicle/chemical/mineral/tinted) vs clean plate
Only photos taken THROUGH PLASTIC (clean plate + films) are used, so the plastic is in every photo and
cannot be the clue: the model must learn the sunscreen itself. It never sees a reference photo; it
judges each photo on its own, like a real check.

Features (single photo, no outline needed):
  image-quality features  brightness/contrast percentiles, colourfulness, white-cast index, sharpness,
                          fine-detail energy, edge density (16 numbers, interpretable)
  --cnn                   + ImageNet-pretrained EfficientNet-B0 embeddings (PCA to 32), transfer learning
Models: logistic regression and random forest, leave-one-SHEET-out cross-validation. All 12 spots on a sheet
are photographed through the same plates, so grouping by spot would let a plate's texture leak from training
into testing; grouping by sheet keeps every plate on one side. Baseline: logistic regression on the single
pre-specified white-cast index, so the models must beat a one-number rule. Reports AUROC with lesion-bootstrap 95% CI, sensitivity/specificity at the
threshold chosen inside training folds, and the features the model relies on most.
"""
from __future__ import annotations

import argparse
import os
import sys

import cv2
import matplotlib
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sunshift import device as pick_device, ensure_dir, load_config  # noqa: E402
from sunshift.stats import repeatability  # noqa: E402

FILMS = {"vehicle", "chemical", "mineral", "tinted", "foundation"}
FEATURE_NAMES = ["L_p05", "L_p50", "L_p95", "L_range", "L_std", "a_mean", "b_mean", "chroma_mean", "chroma_std",
                 "white_cast", "log_sharpness", "fine_detail", "edge_density", "dark_frac", "bright_frac", "sat_p95"]


def quality_features(path: str, ppm: float) -> list[float]:
    bgr = cv2.imread(path)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    chroma = np.hypot(a, b)
    p05, p50, p95 = np.percentile(L, [5, 50, 95])
    lap = cv2.Laplacian(L, cv2.CV_32F)
    fine = L - cv2.GaussianBlur(L, (0, 0), 0.5 * ppm)
    gx, gy = cv2.Sobel(L, cv2.CV_32F, 1, 0), cv2.Sobel(L, cv2.CV_32F, 0, 1)
    grad = np.hypot(gx, gy) / 8
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    return [p05, p50, p95, p95 - p05, float(L.std()), float(a.mean()), float(b.mean()), float(chroma.mean()),
            float(chroma.std()), float(p05 / max(p95, 1e-3)),          # white cast lifts the darkest tones
            float(np.log1p(lap.var())), float(fine.std()), float((grad > 2.0).mean()),
            float((L < 30).mean()), float((L > 85).mean()), float(np.percentile(hsv[..., 1], 95))]


def cnn_features(paths: list[str], size: int = 256) -> np.ndarray:
    import timm
    import torch
    dev = pick_device()
    m = timm.create_model("efficientnet_b0", pretrained=True, num_classes=0).eval().to(dev)
    mean = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
    std = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)
    out = []
    with torch.no_grad():
        for i in range(0, len(paths), 32):
            ims = [cv2.resize(cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2RGB), (size, size)) for p in paths[i:i + 32]]
            x = (torch.tensor(np.stack(ims)).permute(0, 3, 1, 2).float() / 255 - mean) / std
            out.append(m(x.to(dev)).cpu().numpy())
    return np.concatenate(out)


def lesion_boot_auc(y, s, groups, n_boot, seed=0):
    rng = np.random.default_rng(seed)
    uniq = np.unique(groups)
    idx = {g: np.flatnonzero(groups == g) for g in uniq}
    vals = []
    for _ in range(n_boot):
        pick = np.concatenate([idx[g] for g in rng.choice(uniq, len(uniq), replace=True)])
        if len(np.unique(y[pick])) == 2:
            vals.append(roc_auc_score(y[pick], s[pick]))
    return float(np.quantile(vals, 0.025)), float(np.quantile(vals, 0.975))


def cross_validate(X, y, groups, make_model, k=5):
    """Out-of-fold scores; threshold picked inside each training fold (Youden J), never on test data."""
    oof, flag = np.full(len(y), np.nan), np.zeros(len(y), bool)
    for tr, te in GroupKFold(n_splits=min(k, len(np.unique(groups)))).split(X, y, groups):
        if len(np.unique(y[tr])) < 2:
            continue
        m = make_model().fit(X[tr], y[tr])
        s_tr = m.predict_proba(X[tr])[:, 1]
        fpr, tpr, th = roc_curve(y[tr], s_tr)
        t = th[np.argmax(tpr - fpr)]
        oof[te] = m.predict_proba(X[te])[:, 1]
        flag[te] = oof[te] >= t
    return oof, flag


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--cnn", action="store_true", help="add ImageNet-pretrained CNN embeddings (downloads weights)")
    args = ap.parse_args()
    cfg = load_config(args.config)
    P, g, A = cfg["paths"], cfg["geometry"], cfg["analysis"]
    out = ensure_dir(P["results_dir"])
    ppm = g["rectified_px"] / g["image_mm"]
    ws_path = os.path.join(out, "warning_signs.csv")
    if not os.path.exists(ws_path):
        raise SystemExit("run 07b_warning_signs.py first (it provides the ground truth)")
    ws = pd.read_csv(ws_path)
    qc = pd.read_csv(P["qc_csv"])
    q = qc[(qc.status == "ok") & (qc.kind == "phantom") & qc.qc_pass.astype(bool)]
    q = q[q.lesion_id.isin(ws.lesion_id.unique())].reset_index(drop=True)
    q = q[q["product"] != "bare"]                       # plastic in every photo
    df = q.merge(ws[["lesion_id", "plate_id", "pass_rep", "C_colour_contrast_pct"]],
                 on=["lesion_id", "plate_id", "pass_rep"], how="left")
    clean_ref = ws[ws["product"] == "clean"].groupby("lesion_id").C_colour_contrast_pct.mean()
    df["C_extra"] = df.C_colour_contrast_pct - df.lesion_id.map(clean_ref)   # beyond the plastic

    # ground truth for "hidden": colour contrast fell by more than the noise floor
    b = ws[ws["product"] == "bare"].pivot_table(index="lesion_id", columns="pass_rep", values="C_colour_contrast_pct")
    rc = repeatability(b.iloc[:, 0].values, b.iloc[:, 1].values)["RC"]
    df["y_hidden"] = (df.C_extra < -rc).astype(int)
    df["y_film"] = df["product"].isin(FILMS).astype(int)
    df = df[df.C_extra.notna()].reset_index(drop=True)

    X = np.array([quality_features(p, ppm) for p in df.rectified])
    sets = {"image-quality features": X}
    if args.cnn:
        E = cnn_features(df.rectified.tolist())
        sets["image-quality + CNN"] = np.hstack([X, E])
    per_page = g["grid"][0] * g["grid"][1]           # same sheet rule as 07b_warning_signs.py
    groups = np.array([int(str(i)[1:]) // per_page for i in df.lesion_id])
    sets = {"baseline: white-cast index only": X[:, [FEATURE_NAMES.index("white_cast")]], **sets}
    models = {
        "logistic regression": lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=1.0)),
        "random forest": lambda: RandomForestClassifier(n_estimators=400, min_samples_leaf=3, random_state=0, n_jobs=-1),
    }
    pca_models = {k: (lambda f=f: make_pipeline(StandardScaler(), PCA(n_components=48, random_state=0),
                                                LogisticRegression(max_iter=3000)))
                  for k, f in models.items() if k == "logistic regression"}

    lines = ["# ClearCheck: can ML flag photos where sunscreen hides warning signs? (auto-generated)", "",
             f"Photos: {len(df)} from {df.lesion_id.nunique()} spots on {len(np.unique(groups))} sheets. "
             f"Leave-one-sheet-out cross-validation (plates never shared between training and testing).",
             "Photos through plastic only (clean plate + sunscreen films), so plastic cannot be the clue.",
             f"'Hidden' = colour contrast down, beyond clear plastic, by more than the noise floor ({rc:.1f}%): "
             f"{int(df.y_hidden.sum())} of {len(df)} photos.", "",
             "| task | features | model | AUROC [95% CI] | sensitivity | specificity |", "|---|---|---|---|---|---|"]
    rows, roc_data = [], {}
    for task, ycol in [("hidden", "y_hidden"), ("film", "y_film")]:
        y = df[ycol].values
        if len(np.unique(y)) < 2:
            lines.append(f"| {task} | - | - | only one class present | | |")
            continue
        for fname, F in sets.items():
            ms = dict(models)
            if F.shape[1] > 100:
                ms = {"logistic regression (PCA 48)": pca_models["logistic regression"],
                      "random forest": models["random forest"]}
            for mname, mk in ms.items():
                oof, flag = cross_validate(F, y, groups, mk, k=len(np.unique(groups)))
                ok = ~np.isnan(oof)
                auc = roc_auc_score(y[ok], oof[ok])
                lo, hi = lesion_boot_auc(y[ok], oof[ok], groups[ok], min(A["n_boot"], 2000))
                sens = float(flag[ok][y[ok] == 1].mean())
                spec = float(1 - flag[ok][y[ok] == 0].mean())
                rows.append({"task": task, "features": fname, "model": mname, "auroc": auc, "ci_lo": lo, "ci_hi": hi,
                             "sensitivity": sens, "specificity": spec, "n": int(ok.sum())})
                lines.append(f"| {task} | {fname} | {mname} | {auc:.3f} [{lo:.3f}, {hi:.3f}] | {sens:.0%} | {spec:.0%} |")
                roc_data[(task, fname, mname)] = roc_curve(y[ok], oof[ok])[:2]
                if task == "hidden" and fname == "image-quality features" and mname == "random forest":
                    df["clearcheck_score"] = oof
    pd.DataFrame(rows).to_csv(os.path.join(out, "clearcheck_results.csv"), index=False)

    # what the model looks at: random-forest importances on the interpretable features, hidden task
    if df.y_hidden.nunique() == 2:
        rf = models["random forest"]().fit(X, df.y_hidden.values)
        imp = pd.Series(rf.feature_importances_, index=FEATURE_NAMES).sort_values(ascending=False)
        lines += ["", "Most-used clues (random forest, all photos): " +
                  ", ".join(f"{k} {v:.2f}" for k, v in imp.head(5).items())]
        # per-condition flag rate (how often ClearCheck would ask for a retake)
        if "clearcheck_score" in df:
            thr = 0.5
            rate = df.assign(flag=df.clearcheck_score >= thr).groupby(["product", "dose_mg_cm2"]).flag.mean()
            lines += ["", "Share of photos flagged 'clean and retake' (score >= 0.5): " +
                      "; ".join(f"{p} {d:g}: {v:.0%}" for (p, d), v in rate.items())]
    df.drop(columns=[c for c in df.columns if c.startswith("y_")] + ["rectified"], errors="ignore") \
        .to_csv(os.path.join(out, "clearcheck_oof.csv"), index=False)
    with open(os.path.join(out, "clearcheck_summary.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4))
    for ax, task in zip(axes, ["hidden", "film"]):
        for (t, fname, mname), (fpr, tpr) in roc_data.items():
            if t == task:
                ax.plot(fpr, tpr, label=f"{mname} / {fname}")
        ax.plot([0, 1], [0, 1], color="0.7", ls="--")
        ax.set_title({"hidden": "Warning signs hidden?", "film": "Sunscreen layer present?"}[task])
        ax.set_xlabel("false alarm rate")
        ax.set_ylabel("detection rate")
        ax.legend(fontsize=7, loc="lower right")
    fig.tight_layout()
    fig.savefig(os.path.join(out, "fig_clearcheck.png"), dpi=200)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
