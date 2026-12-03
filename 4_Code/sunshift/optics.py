"""Physics-informed forward model of a thin topical film (sunscreen or lotion) seen by a camera.

All arithmetic happens in linear RGB in [0, 1]. For an input image I and film parameters theta:

    J      = G_sigma * I                                  (forward scatter -> blur, sigma in mm)
    h(x)   = clip(1 + a * n_ell(x), 0.2, 3.0)             (relative film thickness map)
    T_c(x) = T_c ** h(x)                                  (Beer-Lambert: transmission falls with thickness)
    V_c(x) = V_c * h(x)                                   (back-scattered veil grows with thickness)
    O      = T(x) * J + V(x)

T (3 values) is the per-channel transmission at nominal thickness, V (3 values) is the per-channel
additive veil (the visible "white cast" for zinc oxide / titanium dioxide, a warm cast for iron-oxide
tints), sigma is forward-scatter blur, and (a, ell) describe uneven spreading.

The same model is used three ways:
  1. fit_film_params()  -> measure each physical plate from a printed calibration target
  2. apply_film()       -> render a film onto any image (simulation, augmentation)
  3. FilmAugment        -> torchvision-style transform for robustness training
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field

import cv2
import numpy as np
from scipy.optimize import nnls


# --------------------------------------------------------------------------- colour helpers
def srgb_to_linear(x: np.ndarray) -> np.ndarray:
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(x: np.ndarray) -> np.ndarray:
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def to_float(img: np.ndarray) -> np.ndarray:
    return img.astype(np.float32) / 255.0 if img.dtype == np.uint8 else img.astype(np.float32)


def to_uint8(img: np.ndarray) -> np.ndarray:
    return np.clip(np.round(img * 255.0), 0, 255).astype(np.uint8)


# --------------------------------------------------------------------------- parameters
@dataclass
class FilmParams:
    name: str = "film"
    T: list = field(default_factory=lambda: [1.0, 1.0, 1.0])
    V: list = field(default_factory=lambda: [0.0, 0.0, 0.0])
    sigma_mm: float = 0.0
    a: float = 0.0           # relative thickness non-uniformity (SD of h)
    ell_mm: float = 2.0      # correlation length of thickness variation
    meta: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(d: dict) -> "FilmParams":
        return FilmParams(**{k: d[k] for k in FilmParams.__dataclass_fields__ if k in d})


def save_params(params: list[FilmParams], path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump([p.to_dict() for p in params], f, indent=2)


def load_params(path: str) -> list[FilmParams]:
    with open(path, encoding="utf-8") as f:
        return [FilmParams.from_dict(d) for d in json.load(f)]


# Pre-registered prior ranges, used for augmentation ONLY until pilot plates are measured.
# They are deliberately wide and must be replaced by measured values (05_fit_optics.py) before
# the main experiment. They are not results.
PRIOR_RANGES = {
    "T": (0.55, 1.0),
    "V": (0.0, 0.22),
    "tint_rgb": ((1.0, 1.0, 1.0), (1.0, 0.85, 0.70)),  # white cast .. warm iron-oxide cast
    "sigma_mm": (0.0, 0.12),
    "a": (0.0, 0.35),
    "ell_mm": (0.5, 4.0),
}


def sample_prior(rng: np.random.Generator) -> FilmParams:
    r = PRIOR_RANGES
    t = rng.uniform(*r["T"])
    tint_mix = rng.uniform()
    tint = (1 - tint_mix) * np.array(r["tint_rgb"][0]) + tint_mix * np.array(r["tint_rgb"][1])
    v = rng.uniform(*r["V"]) * tint
    T = np.clip(t * (1 - 0.15 * (tint - tint.mean())), 0.2, 1.0)
    return FilmParams("prior", T.tolist(), v.tolist(), float(rng.uniform(*r["sigma_mm"])),
                      float(rng.uniform(*r["a"])), float(rng.uniform(*r["ell_mm"])))


# --------------------------------------------------------------------------- forward model
def smooth_noise(shape: tuple[int, int], ell_px: float, rng: np.random.Generator) -> np.ndarray:
    """Zero-mean, unit-SD Gaussian random field with correlation length ~ell_px."""
    h, w = shape
    n = rng.standard_normal((h, w)).astype(np.float32)
    s = max(ell_px, 0.5)
    n = cv2.GaussianBlur(n, (0, 0), sigmaX=s, sigmaY=s, borderType=cv2.BORDER_REFLECT)
    sd = n.std()
    return n / sd if sd > 1e-8 else n * 0


def blur(img: np.ndarray, sigma_px: float) -> np.ndarray:
    if sigma_px < 0.05:
        return img
    return cv2.GaussianBlur(img, (0, 0), sigmaX=sigma_px, sigmaY=sigma_px, borderType=cv2.BORDER_REFLECT)


def apply_film(img: np.ndarray, p: FilmParams, px_per_mm: float,
               rng: np.random.Generator | None = None, mask: np.ndarray | None = None) -> np.ndarray:
    """Render film p over an sRGB image (uint8 or float in [0,1]). Returns float sRGB in [0,1].

    mask (H,W) in [0,1] limits the film to part of the frame (e.g. the plate footprint)."""
    rng = rng or np.random.default_rng()
    lin = srgb_to_linear(to_float(img))
    J = blur(lin, p.sigma_mm * px_per_mm)
    if p.a > 0:
        h = np.clip(1.0 + p.a * smooth_noise(lin.shape[:2], p.ell_mm * px_per_mm, rng), 0.2, 3.0)[..., None]
    else:
        h = np.ones(lin.shape[:2] + (1,), np.float32)
    T = np.asarray(p.T, np.float32)[None, None, :]
    V = np.asarray(p.V, np.float32)[None, None, :]
    out = np.power(T, h) * J + V * h
    if mask is not None:
        m = mask.astype(np.float32)[..., None]
        out = m * out + (1 - m) * lin
    return linear_to_srgb(out)


# --------------------------------------------------------------------------- fitting
def fit_affine_color(bare_lin: np.ndarray, film_lin: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Per-channel non-negative least squares film = T * bare + V from N patch means (N x 3 each).

    Returns T, V and R^2 per channel."""
    T, V, r2 = np.zeros(3), np.zeros(3), np.zeros(3)
    for c in range(3):
        A = np.stack([bare_lin[:, c], np.ones(len(bare_lin))], axis=1)
        coef, _ = nnls(A, film_lin[:, c])
        T[c], V[c] = coef
        pred = A @ coef
        ss_res = np.sum((film_lin[:, c] - pred) ** 2)
        ss_tot = np.sum((film_lin[:, c] - film_lin[:, c].mean()) ** 2) + 1e-12
        r2[c] = 1 - ss_res / ss_tot
    return T, V, r2


def edge_spread(crop_lin: np.ndarray, dist_px: np.ndarray, half_width_px: float, osf: int = 4):
    """Slanted-edge method: bin every pixel of the crop by its signed distance to the edge line.

    Thousands of pixels average into each bin, so the edge-spread function (ESF) is almost noise
    free and sampled at 1/osf px. Returns (bin centres in px, ESF of shape (n_bins, 3))."""
    edges = np.arange(-half_width_px, half_width_px + 1e-9, 1.0 / osf)
    idx = np.digitize(dist_px.ravel(), edges) - 1
    keep = (idx >= 0) & (idx < len(edges) - 1)
    vals = crop_lin.reshape(-1, 3)[keep]
    idx = idx[keep]
    cnt = np.bincount(idx, minlength=len(edges) - 1).astype(float)
    esf = np.stack([np.bincount(idx, vals[:, c], minlength=len(edges) - 1) for c in range(3)], 1)
    centres = (edges[:-1] + edges[1:]) / 2
    ok = cnt > 0
    esf = np.stack([np.interp(centres, centres[ok], esf[ok, c] / cnt[ok]) for c in range(3)], 1)
    return centres, esf


def fit_blur_sigma(bare_edge_lin: np.ndarray, film_edge_lin: np.ndarray, dist_px: np.ndarray, px_per_mm: float,
                   max_mm: float = 0.6, osf: int = 4) -> tuple[float, float]:
    """Forward-scatter blur sigma (mm) from a slanted edge seen bare and through the film.

    The film ESF is modelled as gain * (bare ESF convolved with a 1-D Gaussian, shifted) + offset,
    gain/offset solved per channel by least squares for every candidate sigma and sub-pixel shift.
    A Gaussian's projection onto the edge normal is a 1-D Gaussian of the same sigma, and the camera's
    own blur is already in the bare ESF, so sigma isolates the film. Gain/offset absorb transmission,
    veil and local thickness, so they cannot leak into sigma. (An earlier whole-image RMSE fit was
    biased upward by sensor noise: smoothing a noisy reference lowers RMSE even with no real blur;
    the synthetic self-test exposed this.) Returns (sigma_mm, residual RMS of the ESF fit)."""
    from scipy.ndimage import gaussian_filter1d
    hw = 3 * max_mm * px_per_mm + 14
    x, e_ref = edge_spread(bare_edge_lin, dist_px, hw, osf)
    _, e_film = edge_spread(film_edge_lin, dist_px, hw, osf)
    core = np.abs(x) <= hw - 3 * max_mm * px_per_mm - 5   # ignore bins touched by padding or shift
    best = (0.0, np.inf)
    for s_mm in np.linspace(0, max_mm, 61):
        s_bins = s_mm * px_per_mm * osf
        base = gaussian_filter1d(e_ref, s_bins, axis=0, mode="nearest") if s_bins > 0.05 else e_ref
        for shift in np.arange(-4.0, 4.0001, 0.125):   # +-4 px: residual registration error
            sse = 0.0
            for c in range(3):
                b = np.interp(x[core] - shift, x, base[:, c])
                A = np.stack([b, np.ones_like(b)], 1)
                coef, *_ = np.linalg.lstsq(A, e_film[core, c], rcond=None)
                sse += float(np.sum((A @ coef - e_film[core, c]) ** 2))
            rms = float(np.sqrt(sse / (3 * core.sum())))
            if rms < best[1]:
                best = (float(s_mm), rms)
    return best


def fit_nonuniformity(film_flat_lin: np.ndarray, bare_level_lin: np.ndarray, T, V,
                      px_per_mm: float) -> tuple[float, float]:
    """Estimate (a, ell_mm) from a crop of a uniform printed patch seen through the film.

    Linearises O(h) around h=1: dO/dh = T ln(T) I + V. Low-pass first so sensor noise is not
    mistaken for film thickness variation."""
    T = np.asarray(T)
    V = np.asarray(V)
    lp = cv2.GaussianBlur(film_flat_lin, (0, 0), sigmaX=0.25 * px_per_mm)
    slope = T * np.log(np.clip(T, 1e-6, 1)) * np.asarray(bare_level_lin) + V
    ok = np.abs(slope) > 1e-3
    if not ok.any():
        return 0.0, 2.0
    dev = (lp - lp.reshape(-1, 3).mean(0)) / np.where(ok, slope, 1.0)
    hmap = dev[..., ok].mean(-1)
    a = float(hmap.std())
    # correlation length: radius where the normalised autocorrelation falls below 1/e
    f = np.fft.fft2(hmap - hmap.mean())
    ac = np.fft.fftshift(np.real(np.fft.ifft2(f * np.conj(f))))
    ac /= ac.max() + 1e-12
    cy, cx = np.array(ac.shape) // 2
    row = ac[cy, cx:]
    idx = np.argmax(row < np.exp(-1)) if (row < np.exp(-1)).any() else len(row) - 1
    return a, float(max(idx, 1) / px_per_mm)


# --------------------------------------------------------------------------- augmentation
class FilmAugment:
    """torchvision-compatible transform (PIL in, PIL out) that overlays a random physical film.

    pool: list of measured FilmParams (preferred). If empty, samples PRIOR_RANGES.
    field_mm: physical width the training image is assumed to span (dermoscopy ~ 20-30 mm)."""

    def __init__(self, pool: list[FilmParams] | None = None, p: float = 0.5, field_mm: float = 30.0,
                 jitter: float = 0.15, seed: int | None = None):
        self.pool, self.p, self.field_mm, self.jitter = pool or [], p, field_mm, jitter
        self.rng = np.random.default_rng(seed)

    def _draw(self) -> FilmParams:
        if not self.pool:
            return sample_prior(self.rng)
        b = self.pool[self.rng.integers(len(self.pool))]
        j = lambda v: float(v) * float(self.rng.uniform(1 - self.jitter, 1 + self.jitter))
        T = np.clip([j(t) for t in b.T], 0.05, 1.0)
        return FilmParams(b.name, T.tolist(), [max(0.0, j(v)) for v in b.V], j(b.sigma_mm),
                          max(0.0, j(b.a)), max(0.2, j(b.ell_mm)))

    def __call__(self, pil_img):
        from PIL import Image
        if self.rng.uniform() >= self.p:
            return pil_img
        arr = np.asarray(pil_img.convert("RGB"))
        out = apply_film(arr, self._draw(), arr.shape[1] / self.field_mm, self.rng)
        return Image.fromarray(to_uint8(out))
