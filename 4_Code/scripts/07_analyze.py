"""Pre-registered analysis. Every number on the poster comes out of this script.

Outcome: dlogit = logit(capture) - mean logit(bare captures of the same lesion), per model.
  Noise floor   : repeatability of bare rep1 vs rep2 (sw, RC, ICC) -> what "no change" looks like
  Primary test  : |dlogit| under mineral @2.0 mg/cm2 vs under the clean plate, paired Wilcoxon (alpha .05)
  Secondary     : every film condition vs clean (Holm), signed shift in melanomas (false reassurance),
                  melanoma flags lost (exact McNemar), AUROC vs bare (paired bootstrap), calibration (ECE),
                  embedding drift, equivalence of vehicle vs clean (TOST, bound = RC), mixed model with
                  crossed lesion and plate effects, skin-tone (ITA) association, robust vs baseline model.
Writes CSV tables, 300-dpi figures and results_summary.md into results_dir.
"""
from __future__ import annotations

import argparse
import os
import sys
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats as st  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sunshift import ensure_dir, load_config  # noqa: E402
from sunshift import stats as S  # noqa: E402

warnings.filterwarnings("ignore", category=RuntimeWarning)
COLORS = {"clean": "#8a8f98", "vehicle": "#4c78a8", "chemical": "#f58518", "mineral": "#2a9d8f", "tinted": "#b5651d"}


def cond_name(prod, dose):
    return prod if prod in ("bare", "clean", "digital") else f"{prod} {dose:g}"


def per_model(dm: pd.DataFrame, emb: np.ndarray | None, cfg: dict, out: str, name: str) -> dict:
    A = cfg["analysis"]
    d = dm[dm.kind == "phantom"].copy()
    d["cond"] = [cond_name(p, x) for p, x in zip(d["product"], d.dose_mg_cm2)]
    bare = d[d["product"] == "bare"]
    ref = bare.groupby("lesion_id").logit.mean().rename("bare_ref")
    thr = float(dm.threshold.iloc[0])
    ref_flag = (ref >= thr).rename("bare_flag")   # bare call = mean bare logit vs the validation threshold
    d = d.join(ref, on="lesion_id").join(ref_flag, on="lesion_id")
    d["dlogit"] = d.logit - d.bare_ref
    d["adelta"] = d.dlogit.abs()
    res = {"model": name}

    # ---- noise floor
    b2 = bare.pivot_table(index="lesion_id", columns="pass_rep", values="logit")
    if {1, 2} <= set(b2.columns):
        b2 = b2.dropna(subset=[1, 2])
        res["noise"] = S.repeatability(b2[1], b2[2])
    else:
        res["noise"] = {"RC": np.nan, "sw": np.nan, "ICC31": np.nan, "n": 0, "mean_diff": np.nan}
    RC = res["noise"]["RC"]
    c2 = d[d["product"] == "clean"].pivot_table(index="lesion_id", columns="pass_rep", values="logit")
    res["noise_clean"] = S.repeatability(c2[1], c2[2]) if {1, 2} <= set(c2.columns) else {}

    # ---- per-lesion condition table (clean averaged over its reps)
    lc = d[~d["product"].isin(["bare"])].groupby(["lesion_id", "cond", "product", "dose_mg_cm2"], as_index=False).agg(
        dlogit=("dlogit", "mean"), adelta=("adelta", "mean"), logit=("logit", "mean"), flag=("flag", "mean"),
        label=("label", "first"), bare_flag=("bare_flag", "first"), plate_id=("plate_id", "first"))
    lc["flag"] = lc.flag >= 0.5
    lc["bare_flag"] = lc.bare_flag.astype(bool)
    clean =lc[lc.cond == "clean"].set_index("lesion_id")
    y_all = d.groupby("lesion_id").label.first()
    bare_logit = ref.reindex(y_all.index)
    rows = []
    for cond, g in lc.groupby("cond"):
        g = g.set_index("lesion_id")
        m, lo, hi = S.cluster_bootstrap_ci(g.dlogit.values, g.index.values, n_boot=A["n_boot"])
        am, alo, ahi = S.cluster_bootstrap_ci(g.adelta.values, g.index.values, n_boot=A["n_boot"])
        mel = g[g.label == 1]
        lost = int((mel.bare_flag & ~mel.flag).sum())
        sens = S.wilson(int(mel.flag.sum()), len(mel))
        spec = S.wilson(int((~g[g.label == 0].flag).sum()), int((g.label == 0).sum()))
        common = g.index.intersection(bare_logit.index)
        auc = S.paired_auc_diff(y_all[common].values, bare_logit[common].values, g.logit[common].values,
                                n_boot=min(A["n_boot"], 2000)) if y_all[common].nunique() == 2 else {}
        cc = g.index.intersection(clean.index)
        per_page = cfg["geometry"]["grid"][0] * cfg["geometry"]["grid"][1]
        sheets = np.array([int(str(i)[1:]) // per_page for i in cc])
        vs_clean = S.sheet_level_wilcoxon(g.adelta[cc].values - clean.adelta[cc].values, sheets)             if cond != "clean" else {}
        vs_clean_lesion = S.wilcoxon_paired(g.adelta[cc].values, clean.adelta[cc].values) if cond != "clean" else {}
        mel_shift = S.wilcoxon_paired(mel.dlogit.values, np.zeros(len(mel))) if len(mel) else {}
        mc = S.mcnemar_exact(mel.bare_flag.values, mel.flag.values) if len(mel) else {}
        rows.append({"cond": cond, "product": g["product"].iloc[0], "dose": g.dose_mg_cm2.iloc[0], "n_lesions": len(g),
                     "mean_dlogit": m, "ci_lo": lo, "ci_hi": hi, "mean_abs": am, "abs_lo": alo, "abs_hi": ahi,
                     "frac_beyond_RC": float((g.adelta > RC).mean()) if RC == RC else np.nan,
                     "p_abs_vs_clean": vs_clean.get("p", np.nan), "n_sheets": vs_clean.get("n_sheets", np.nan),
                     "rb_vs_clean": vs_clean_lesion.get("rank_biserial", np.nan),
                     "mel_mean_dlogit": float(mel.dlogit.mean()) if len(mel) else np.nan,
                     "p_mel_shift": mel_shift.get("p", np.nan), "mel_flags_lost": lost, "mel_flags_gained": mc.get("gained", 0),
                     "p_mcnemar": mc.get("p", np.nan), "sensitivity": sens[0], "sens_lo": sens[1], "sens_hi": sens[2],
                     "specificity": spec[0], "auc": auc.get("auc_new", np.nan), "auc_bare": auc.get("auc_ref", np.nan),
                     "auc_diff": auc.get("diff", np.nan), "auc_diff_lo": auc.get("ci_lo", np.nan),
                     "auc_diff_hi": auc.get("ci_hi", np.nan),
                     "ece": S.ece(g.label.values, 1 / (1 + np.exp(-g.logit.values)))})
    tab = pd.DataFrame(rows)
    film = tab["product"].isin(cfg["design"]["products"])
    tab.loc[film, "p_abs_vs_clean_holm"] = S.holm(tab.loc[film, "p_abs_vs_clean"].fillna(1).tolist())
    tab.loc[film, "p_mel_shift_holm"] = S.holm(tab.loc[film, "p_mel_shift"].fillna(1).tolist())
    tab = tab.sort_values(["product", "dose"])
    tab.to_csv(os.path.join(out, f"conditions_{name}.csv"), index=False)
    res["table"] = tab

    # ---- primary
    pp, pdose = cfg["design"]["primary_contrast"]
    prim = tab[tab.cond == cond_name(pp, pdose)]
    res["primary"] = prim.iloc[0].to_dict() if len(prim) else {}

    # ---- equivalence of vehicle vs clean
    eq = []
    for cond in [c for c in tab.cond if c.startswith("vehicle")]:
        v = lc[lc.cond == cond].set_index("lesion_id").dlogit
        common = v.index.intersection(clean.index)
        if len(common) > 5 and RC == RC:
            eq.append({"cond": cond, **S.tost_paired(v[common].values - clean.dlogit[common].values, RC)})
    res["equivalence"] = eq

    # ---- digital vs bare-print gap
    dig = dm[dm.kind == "digital"].set_index("lesion_id")
    common = dig.index.intersection(bare_logit.index)
    if len(common) > 5 and dig.label[common].nunique() == 2:
        res["recapture"] = S.paired_auc_diff(dig.label[common].values, dig.logit[common].values,
                                             bare_logit[common].values, n_boot=2000)
        res["recapture"]["spearman_rho"] = float(st.spearmanr(dig.logit[common], bare_logit[common])[0])

    # ---- mixed model (film + clean rows)
    mm = d[~d["product"].isin(["bare"])].copy()
    mm["cond_f"] = mm.cond.str.replace(" ", "_").str.replace(".", "p", regex=False)
    try:
        fit = S.mixed_model(mm, "dlogit ~ C(cond_f, Treatment('clean')) * label")
        with open(os.path.join(out, f"mixedmodel_{name}.txt"), "w") as f:
            f.write(str(fit.summary()))
        res["mixed_ok"] = True
    except Exception as e:  # noqa: BLE001
        res["mixed_ok"] = f"failed: {e}"

    # ---- embedding drift
    if emb is not None:
        E = emb / np.linalg.norm(emb, axis=1, keepdims=True)
        dd = d.copy()
        bare_c = {lid: E[g.img_idx.values].mean(0) for lid, g in dd[dd["product"] == "bare"].groupby("lesion_id")}
        dd["emb_drift"] = [1 - float(E[i] @ (bare_c[l] / np.linalg.norm(bare_c[l]))) if l in bare_c else np.nan
                           for i, l in zip(dd.img_idx, dd.lesion_id)]
        res["drift"] = dd[dd["product"] != "bare"].groupby("cond").emb_drift.mean().to_dict()

    # ---- skin tone
    if "ita" in d:
        g = lc[lc.cond == cond_name(pp, pdose)].join(d.groupby("lesion_id").ita.first(), on="lesion_id")
        if g.ita.notna().sum() > 8:
            rho, p = st.spearmanr(g.ita, g.adelta, nan_policy="omit")
            res["ita"] = {"rho": float(rho), "p": float(p), "n": int(g.ita.notna().sum())}
            res["ita_df"] = g
    res["lc"] = lc
    return res


def fig_shift(res, cfg, path):
    lc, RC = res["lc"], res["noise"]["RC"]
    order = ["clean"] + [f"{p} {x:g}" for p in cfg["design"]["products"] for x in cfg["design"]["doses_mg_cm2"]]
    order = [o for o in order if o in set(lc.cond)]
    fig, ax = plt.subplots(figsize=(11, 5.5))
    rng = np.random.default_rng(0)
    if RC == RC:
        ax.axhspan(-RC, RC, color="#e9ecef", zorder=0, label=f"capture noise (±RC = {RC:.2f})")
    for i, c in enumerate(order):
        g = lc[lc.cond == c]
        col = COLORS.get(c.split()[0], "#555")
        for lab, mk in ((0, "o"), (1, "^")):
            v = g[g.label == lab].dlogit.values
            ax.scatter(i + rng.uniform(-0.18, 0.18, len(v)), v, s=14, alpha=0.45, color=col, marker=mk, lw=0)
        t = res["table"].set_index("cond").loc[c]
        ax.errorbar(i, t.mean_dlogit, yerr=[[t.mean_dlogit - t.ci_lo], [t.ci_hi - t.mean_dlogit]], fmt="s",
                    color="black", ms=6, capsize=4, zorder=5)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(range(len(order)), [o.replace(" ", "\n") + ("\nmg/cm²" if o != "clean" else "") for o in order], fontsize=10)
    ax.set_ylabel("Shift in melanoma logit vs bare skin")
    ax.set_title(f"Film-induced prediction shift ({res['model']}); ▲ melanoma ● nevus; ■ mean ± 95% CI", fontsize=11)
    ax.legend(loc="upper left", frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=300)
    plt.close(fig)


def fig_flips(res, path):
    t = res["table"][res["table"]["product"] != "clean"]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    x = np.arange(len(t))
    ax.bar(x, t.sensitivity * 100, color=[COLORS.get(p, "#555") for p in t["product"]])
    ax.errorbar(x, t.sensitivity * 100, yerr=[(t.sensitivity - t.sens_lo) * 100, (t.sens_hi - t.sensitivity) * 100],
                fmt="none", color="black", capsize=3)
    cl = res["table"][res["table"].cond == "clean"]
    if len(cl):
        ax.axhline(cl.sensitivity.iloc[0] * 100, color="#555", ls="--", lw=1, label="clean plate")
    ax.set_xticks(x, t.cond.str.replace(" ", "\n"), fontsize=9)
    ax.set_ylabel("Melanomas flagged (%)")
    ax.set_ylim(0, 105)
    ax.legend(frameon=False)
    ax.set_title("Sensitivity at the pre-set triage threshold (Wilson 95% CI)", fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=300)
    plt.close(fig)


def fig_robust(base, robust, path):
    a = base["lc"].set_index(["lesion_id", "cond"]).adelta
    b = robust["lc"].set_index(["lesion_id", "cond"]).adelta
    j = pd.concat([a.rename("baseline"), b.rename("robust")], axis=1).dropna().reset_index()
    j = j[j.cond != "clean"]
    s = j.groupby("cond")[["baseline", "robust"]].mean()
    fig, ax = plt.subplots(figsize=(9, 4.5))
    x = np.arange(len(s))
    ax.bar(x - 0.2, s.baseline, 0.4, label="baseline model", color="#adb5bd")
    ax.bar(x + 0.2, s.robust, 0.4, label="film-augmented model", color="#2a9d8f")
    ax.set_xticks(x, s.index.str.replace(" ", "\n"), fontsize=9)
    ax.set_ylabel("Mean |logit shift|")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=300)
    plt.close(fig)
    out = []
    for c, g in j.groupby("cond"):
        out.append({"cond": c, **S.wilcoxon_paired(g.robust.values, g.baseline.values)})
    return pd.DataFrame(out)


def write_summary(results, robust_tab, cfg, path):
    L = ["# SunShift results summary (auto-generated: do not edit numbers by hand)", ""]
    for r in results:
        n = r["noise"]
        L += [f"## Model: {r['model']}", "",
              f"- Capture noise floor (bare rep1 vs rep2, n={n['n']}): within-lesion SD {n['sw']:.3f} logit, "
              f"RC {n['RC']:.3f}, ICC(3,1) {n['ICC31']:.3f}"]
        if "recapture" in r:
            rc = r["recapture"]
            L.append(f"- Print-recapture check: AUROC digital {rc['auc_ref']:.3f} vs bare print {rc['auc_new']:.3f} "
                     f"(diff {rc['diff']:+.3f}, 95% CI {rc['ci_lo']:+.3f} to {rc['ci_hi']:+.3f}); Spearman rho {rc['spearman_rho']:.3f}")
        p = r.get("primary", {})
        if p:
            L.append(f"- Main model-score contrast ({p['cond']} vs clean plate): mean |shift| {p['mean_abs']:.3f} "
                     f"(95% CI {p['abs_lo']:.3f}-{p['abs_hi']:.3f}); sheet-level Wilcoxon p = {p['p_abs_vs_clean']:.4g} "
                     f"(n = {p['n_sheets']:.0f} sheets), "
                     f"rank-biserial {p['rb_vs_clean']:+.2f}; {100 * p['frac_beyond_RC']:.0f}% of lesions shifted beyond RC")
        for e in r.get("equivalence", []):
            L.append(f"- Equivalence {e['cond']} vs clean (bound ±{e['bound']:.3f}): p_TOST {e['p_tost']:.4g} -> "
                     f"{'equivalent' if e['equivalent'] else 'not shown equivalent'}")
        if "ita" in r:
            L.append(f"- Skin tone (ITA) vs |shift| under primary condition: Spearman rho {r['ita']['rho']:+.2f}, "
                     f"p {r['ita']['p']:.3g}, n {r['ita']['n']}")
        L += ["", "| condition | n | mean shift [95% CI] | mean abs shift | p vs clean (Holm) | melanoma shift p (Holm) "
              "| MEL flags lost | sensitivity | AUROC (bare) | ECE |", "|---|---|---|---|---|---|---|---|---|---|"]
        for _, t in r["table"].iterrows():
            L.append(f"| {t.cond} | {t.n_lesions} | {t.mean_dlogit:+.3f} [{t.ci_lo:+.3f}, {t.ci_hi:+.3f}] | {t.mean_abs:.3f} | "
                     f"{t.get('p_abs_vs_clean_holm', np.nan):.3g} | {t.get('p_mel_shift_holm', np.nan):.3g} | "
                     f"{t.mel_flags_lost} | {100 * t.sensitivity:.0f}% | {t.auc:.3f} ({t.auc_bare:.3f}) | {t.ece:.3f} |")
        L.append("")
    if robust_tab is not None and len(robust_tab):
        L += ["## Film-augmented vs baseline (paired Wilcoxon on |shift|; negative median = robust model shifts less)", "",
              "```", robust_tab.round(4).to_string(index=False), "```", ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    args = ap.parse_args()
    cfg = load_config(args.config)
    P = cfg["paths"]
    out = ensure_dir(P["results_dir"])
    pred = pd.read_csv(P["predictions_csv"])
    ph = pd.read_csv(P["phantoms_csv"])
    pred["ita"] = pred.lesion_id.map({f"T{int(t):03d}": v for t, v in zip(ph.tile, ph.ita)})
    results = {}
    for name, dm in pred.groupby("model"):
        f = os.path.join(out, f"embeddings_{name}.npz")
        emb = None
        if os.path.exists(f):
            z = np.load(f)
            emb = np.zeros((int(z["idx"].max()) + 1, z["emb"].shape[1]), np.float32)
            emb[z["idx"]] = z["emb"]
        r = per_model(dm, emb, cfg, out, name)
        results[name] = r
        fig_shift(r, cfg, os.path.join(out, f"fig_shift_{name}.png"))
        fig_flips(r, os.path.join(out, f"fig_sensitivity_{name}.png"))
    robust_tab = None
    for name in results:
        if name.endswith("_none"):
            arch = name[: -len("_none")]
            for alt in (f"{arch}_pool", f"{arch}_priors"):
                if alt in results:
                    robust_tab = fig_robust(results[name], results[alt], os.path.join(out, f"fig_robust_{arch}.png"))
                    robust_tab.insert(0, "comparison", f"{alt} vs {name}")
                    robust_tab.to_csv(os.path.join(out, f"robust_vs_baseline_{arch}.csv"), index=False)
                    break
    write_summary(list(results.values()), robust_tab, cfg, os.path.join(out, "results_summary.md"))
    print(open(os.path.join(out, "results_summary.md"), encoding="utf-8").read())


if __name__ == "__main__":
    main()
