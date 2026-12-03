"""Skin-tone estimation with the Individual Typology Angle (ITA).

ITA = arctan((L* - 50) / b*) * 180 / pi, computed on CIELAB of perilesional skin.
Categories (Chardon et al., 1991; Del Bino & Bernerd, 2013):
  > 55 very light | 41-55 light | 28-41 intermediate | 10-28 tan | -30-10 brown | < -30 dark
ITA from a dermoscopy image is an approximation (lighting, device, gel): use it as a covariate
and for stratified selection, never as a statement about a person's identity.
"""
from __future__ import annotations

import cv2
import numpy as np

ITA_BINS = [(-90, -30, "dark"), (-30, 10, "brown"), (10, 28, "tan"), (28, 41, "intermediate"),
            (41, 55, "light"), (55, 90, "very light")]


def skin_ring_mask(h: int, w: int, inner: float = 0.42, outer: float = 0.49) -> np.ndarray:
    """Annulus between inner and outer fractions of the image size: perilesional skin in a centred crop."""
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.hypot((yy - h / 2) / h, (xx - w / 2) / w)
    return (r >= inner) & (r <= outer)


def ita(img_rgb: np.ndarray, mask: np.ndarray | None = None) -> float:
    """Median ITA (degrees) over masked pixels. Excludes very dark (vignette/hair) pixels."""
    lab = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    L = lab[..., 0] * 100 / 255
    b = lab[..., 2] - 128
    m = skin_ring_mask(*img_rgb.shape[:2]) if mask is None else mask
    m = m & (L > 20)
    if m.sum() < 50:
        return float("nan")
    # standard arctan form; b* of skin is positive, clip guards against grey/blue pixels
    vals = np.degrees(np.arctan((L[m] - 50) / np.clip(b[m], 0.5, None)))
    return float(np.median(vals))


def ita_category(v: float) -> str:
    for lo, hi, name in ITA_BINS:
        if lo <= v < hi:
            return name
    return "unknown"
