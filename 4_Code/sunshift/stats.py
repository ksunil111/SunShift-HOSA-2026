"""Statistics for paired, repeated-measures image experiments.

Design facts the methods respect:
  * Every lesion is imaged under every condition -> paired / within-lesion contrasts.
  * Plates are reused across many lesions -> plate is a crossed random effect.
  * Outcomes (logit shifts) are often heavy-tailed -> rank tests and bootstrap CIs are primary;
    the mixed model is used for effect estimation and its residuals are checked, not assumed.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats as st


# --------------------------------------------------------------------------- repeatability
def repeatability(rep1: np.ndarray, rep2: np.ndarray) -> dict:
    """Bland-Altman style test-retest summary for two repeated measures per item.

    sw  = within-item SD = sqrt(mean(d^2)/2)
    RC  = repeatability coefficient = 1.96 * sqrt(2) * sw (95% of repeat differences fall inside)
    ICC = ICC(3,1) consistency, two-way mixed, single measure."""
    a, b = np.asarray(rep1, float), np.asarray(rep2, float)
    d = a - b
    sw = float(np.sqrt(np.mean(d ** 2) / 2))
    X = np.stack([a, b], 1)
    n, k = X.shape
    gm = X.mean()
    ms_r = k * np.sum((X.mean(1) - gm) ** 2) / (n - 1)
    ss_e = np.sum((X - X.mean(1, keepdims=True) - X.mean(0, keepdims=True) + gm) ** 2)
    ms_e = ss_e / ((n - 1) * (k - 1))
    icc = float((ms_r - ms_e) / (ms_r + (k - 1) * ms_e)) if ms_r + ms_e > 0 else float("nan")
    return {"n": int(n), "mean_diff": float(d.mean()), "sw": sw, "RC": float(1.96 * np.sqrt(2) * sw), "ICC31": icc}


# --------------------------------------------------------------------------- bootstrap
def cluster_bootstrap_ci(values: np.ndarray, clusters: np.ndarray, fn=np.mean, n_boot: int = 4000,
                         alpha: float = 0.05, seed: int = 0) -> tuple[float, float, float]:
    """Percentile CI of fn(values), resampling whole clusters (lesions) with replacement."""
    rng = np.random.default_rng(seed)
    values, clusters = np.asarray(values, float), np.asarray(clusters)
    uniq = np.unique(clusters)
    idx = {c: np.flatnonzero(clusters == c) for c in uniq}
    est = float(fn(values))
    boots = np.empty(n_boot)
    for i in range(n_boot):
        pick = rng.choice(uniq, len(uniq), replace=True)
        boots[i] = fn(values[np.concatenate([idx[c] for c in pick])])
    lo, hi = np.quantile(boots, [alpha / 2, 1 - alpha / 2])
    return est, float(lo), float(hi)


def paired_auc_diff(y: np.ndarray, s_ref: np.ndarray, s_new: np.ndarray, n_boot: int = 4000,
                    seed: int = 0) -> dict:
    """AUROC of two score sets on the same items, with bootstrap CI and p-value of the difference."""
    from sklearn.metrics import roc_auc_score
    rng = np.random.default_rng(seed)
    y, a, b = map(np.asarray, (y, s_ref, s_new))
    base = roc_auc_score(y, a), roc_auc_score(y, b)
    diffs = []
    n = len(y)
    while len(diffs) < n_boot:
        i = rng.integers(0, n, n)
        if y[i].min() == y[i].max():
            continue
        diffs.append(roc_auc_score(y[i], b[i]) - roc_auc_score(y[i], a[i]))
    diffs = np.array(diffs)
    p = 2 * min((diffs <= 0).mean(), (diffs >= 0).mean())
    return {"auc_ref": float(base[0]), "auc_new": float(base[1]), "diff": float(base[1] - base[0]),
            "ci_lo": float(np.quantile(diffs, 0.025)), "ci_hi": float(np.quantile(diffs, 0.975)),
            "p_boot": float(min(1.0, p))}


# --------------------------------------------------------------------------- tests
def wilcoxon_paired(x: np.ndarray, y: np.ndarray) -> dict:
    """Two-sided Wilcoxon signed-rank on paired samples + rank-biserial effect size."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    d = x - y
    d = d[d != 0]
    if len(d) < 6:
        return {"n": len(d), "W": np.nan, "p": np.nan, "rank_biserial": np.nan, "median_diff": np.nan}
    res = st.wilcoxon(d)
    r = st.rankdata(np.abs(d))
    rb = (r[d > 0].sum() - r[d < 0].sum()) / r.sum()
    return {"n": int(len(d)), "W": float(res.statistic), "p": float(res.pvalue),
            "rank_biserial": float(rb), "median_diff": float(np.median(x - y))}


def sheet_level_wilcoxon(diff: np.ndarray, sheets: np.ndarray) -> dict:
    """Primary-test helper: Wilcoxon signed-rank on SHEET means of paired differences.

    All lesions on one printed sheet are photographed through the same film plate (and the same clean
    plate), so they share that plate's random quirks and are not independent. Averaging within each
    sheet first makes each sheet one independent unit. A lesion-level test would count one plate's quirk
    many times; the self-test showed that inflates false positives (7-13% instead of 5%)."""
    m = pd.Series(np.asarray(diff, float)).groupby(np.asarray(sheets)).mean().dropna()
    d = m.values[m.values != 0]
    out = {"n_sheets": int(len(m)), "sheet_mean": float(m.mean()) if len(m) else np.nan, "p": np.nan}
    if len(d) >= 5:
        out["p"] = float(st.wilcoxon(d).pvalue)
    return out


def holm(pvals: list[float]) -> list[float]:
    p = np.asarray(pvals, float)
    order = np.argsort(p)
    adj = np.empty_like(p)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (len(p) - rank) * p[i])
        adj[i] = min(1.0, running)
    return adj.tolist()


def tost_paired(d: np.ndarray, bound: float) -> dict:
    """Two one-sided t-tests: is the mean paired difference inside (-bound, +bound)?"""
    d = np.asarray(d, float)
    n, m, se = len(d), d.mean(), d.std(ddof=1) / np.sqrt(len(d))
    p_lo = 1 - st.t.cdf((m + bound) / se, n - 1)
    p_hi = st.t.cdf((m - bound) / se, n - 1)
    return {"mean": float(m), "bound": float(bound), "p_tost": float(max(p_lo, p_hi)),
            "equivalent": bool(max(p_lo, p_hi) < 0.05)}


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float, float]:
    if n == 0:
        return float("nan"), float("nan"), float("nan")
    p = k / n
    den = 1 + z ** 2 / n
    c = (p + z ** 2 / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / den
    return p, c - h, c + h


def mcnemar_exact(ref_pos: np.ndarray, new_pos: np.ndarray) -> dict:
    """Exact McNemar on paired binary calls (e.g. melanoma flagged bare vs under film)."""
    a, b = np.asarray(ref_pos, bool), np.asarray(new_pos, bool)
    lost, gained = int((a & ~b).sum()), int((~a & b).sum())
    n = lost + gained
    p = float(st.binomtest(min(lost, gained), n, 0.5).pvalue) if n else 1.0
    return {"lost": lost, "gained": gained, "p": p}


# --------------------------------------------------------------------------- calibration
def ece(y: np.ndarray, p: np.ndarray, n_bins: int = 10) -> float:
    y, p = np.asarray(y, float), np.asarray(p, float)
    bins = np.linspace(0, 1, n_bins + 1)
    e = 0.0
    for lo, hi in zip(bins[:-1], bins[1:]):
        m = (p >= lo) & (p < hi) if hi < 1 else (p >= lo) & (p <= hi)
        if m.any():
            e += m.mean() * abs(y[m].mean() - p[m].mean())
    return float(e)


# --------------------------------------------------------------------------- mixed model
def mixed_model(df: pd.DataFrame, formula: str, lesion_col: str = "lesion_id", plate_col: str = "plate_id"):
    """Linear mixed model with crossed random intercepts for lesion and plate.

    statsmodels fits crossed effects by putting all rows in one group and declaring each factor
    as a variance component. Returns the fitted result (use .summary(), .fe_params, .bse)."""
    import statsmodels.formula.api as smf
    d = df.copy()
    d["_g"] = 1
    vc = {"lesion": f"0 + C({lesion_col})"}
    if plate_col in d and d[plate_col].nunique() > 1:
        vc["plate"] = f"0 + C({plate_col})"
    model = smf.mixedlm(formula, d, groups=d["_g"], vc_formula=vc, re_formula="0")
    return model.fit(reml=True, method=["lbfgs", "powell"])
