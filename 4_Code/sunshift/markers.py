"""Printed tile layout with ArUco fiducials, calibration target, and capture rectification.

Tile k carries four ArUco markers with ids 4k (top-left), 4k+1 (top-right), 4k+2 (bottom-right),
4k+3 (bottom-left). Any photo containing >= 2 of them can be warped back to a canonical,
metrically exact square of the 30 mm lesion print, so every capture of lesion k lines up
pixel-for-pixel regardless of how the phone was held. The tile id also identifies the lesion
automatically, which catches logging mistakes.
"""
from __future__ import annotations

import cv2
import numpy as np

CORNER_SIGNS = [(-1, -1), (1, -1), (1, 1), (-1, 1)]  # TL, TR, BR, BL in (x, y), y down


def aruco_dict(name: str = "DICT_5X5_1000"):
    return cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, name))


def mm2px(mm: float, dpi: int) -> int:
    return int(round(mm / 25.4 * dpi))


def marker_corners_mm(g: dict) -> dict[int, np.ndarray]:
    """Corner coordinates (mm, tile-centred, y down) of the four markers, keyed by position 0..3."""
    c, s = g["marker_center_mm"], g["marker_mm"] / 2
    out = {}
    for pos, (sx, sy) in enumerate(CORNER_SIGNS):
        cx, cy = sx * c, sy * c
        # ArUco corner order: TL, TR, BR, BL of the marker itself
        out[pos] = np.array([[cx - s, cy - s], [cx + s, cy - s], [cx + s, cy + s], [cx - s, cy + s]], np.float32)
    return out


def render_tile(img_rgb: np.ndarray | None, k: int, g: dict, label: str = "", window_only: bool = False) -> np.ndarray:
    """Render tile k at print resolution as an RGB uint8 array (tile_pitch_mm square).

    img_rgb: square lesion image (any size) -> resized to image_mm. None leaves the window blank."""
    dpi, pitch = g["dpi"], g["tile_pitch_mm"]
    N = mm2px(pitch, dpi)
    tile = np.full((N, N, 3), 255, np.uint8)
    ctr = N / 2
    d = aruco_dict(g["aruco_dict"])
    msz = mm2px(g["marker_mm"], dpi)
    for pos, (sx, sy) in enumerate(CORNER_SIGNS):
        m = cv2.aruco.generateImageMarker(d, 4 * k + pos, msz)
        cx = int(round(ctr + sx * g["marker_center_mm"] / 25.4 * dpi))
        cy = int(round(ctr + sy * g["marker_center_mm"] / 25.4 * dpi))
        tile[cy - msz // 2: cy - msz // 2 + msz, cx - msz // 2: cx - msz // 2 + msz] = m[..., None]
    win_mm = g["frame_window_mm"] if window_only else g["image_mm"]
    isz = mm2px(win_mm, dpi)
    y0 = x0 = int(round(ctr - isz / 2))
    if img_rgb is not None:
        tile[y0:y0 + isz, x0:x0 + isz] = cv2.resize(img_rgb, (isz, isz), interpolation=cv2.INTER_AREA)
    else:
        cv2.rectangle(tile, (x0, y0), (x0 + isz, y0 + isz), (0, 0, 0), 2)
    # plate footprint guide (thin grey corner ticks) so the plate is always placed the same way
    p = mm2px(g["plate_mm"], dpi) / 2
    for sx, sy in CORNER_SIGNS:
        px, py = int(ctr + sx * p), int(ctr + sy * p)
        cv2.line(tile, (px, py), (px - sx * 25, py), (150, 150, 150), 2)
        cv2.line(tile, (px, py), (px, py - sy * 25), (150, 150, 150), 2)
    if label:
        cv2.putText(tile, label, (int(N * 0.30), N - mm2px(1.2, dpi)), cv2.FONT_HERSHEY_SIMPLEX,
                    1.6, (60, 60, 60), 3, cv2.LINE_AA)
    return tile


def render_card(card_id: int, text: str, g: dict) -> np.ndarray:
    """Plate card (tile_pitch_mm square): one 14 mm ArUco marker + plate id text."""
    dpi = g["dpi"]
    N = mm2px(g["tile_pitch_mm"], dpi)
    c = np.full((N, N, 3), 255, np.uint8)
    m = cv2.aruco.generateImageMarker(aruco_dict(g["aruco_dict"]), card_id, mm2px(14, dpi))
    o = (N - m.shape[0]) // 2
    top = max(0, o - N // 10)
    c[top:top + m.shape[0], o:o + m.shape[1]] = m[..., None]
    fs = dpi / 300
    cv2.putText(c, text, (N // 25, int(N * 0.80)), cv2.FONT_HERSHEY_SIMPLEX, 0.9 * fs, (0, 0, 0), max(1, int(2 * fs)), cv2.LINE_AA)
    cv2.putText(c, f"card {card_id}", (N // 25, int(N * 0.90)), cv2.FONT_HERSHEY_SIMPLEX, 0.7 * fs, (80, 80, 80),
                max(1, int(2 * fs)), cv2.LINE_AA)
    return c


def calibration_target(px: int = 1024, seed: int = 7) -> np.ndarray:
    """Synthetic 30 mm calibration target (RGB uint8, square).

    Left-top: slanted edge (5 deg) for blur. Left-bottom: uniform 40% grey for non-uniformity.
    Right half: 6 x 4 grid of colour patches spanning the gamut + grey ramp for T and V fitting.
    Exact patch values are returned by calibration_layout() so analysis never guesses them."""
    t = np.full((px, px, 3), 225, np.uint8)   # light-grey gutters: nothing on the target may clip
    h = px // 2
    # slanted edge
    yy, xx = np.mgrid[0:h, 0:h]
    edge = (xx - h / 2) * np.cos(np.deg2rad(5)) + (yy - h / 2) * np.sin(np.deg2rad(5)) < 0
    t[:h, :h][edge] = 20
    t[:h, :h][~edge] = 225
    t[h:, :h] = 102  # ~40% sRGB grey
    for (r0, r1, c0, c1), col in calibration_layout(px)["patches"]:
        t[r0:r1, c0:c1] = col
    return t


def calibration_layout(px: int = 1024) -> dict:
    h = px // 2
    rng = np.random.default_rng(11)
    greys = [int(v) for v in np.linspace(20, 230, 8)]
    cols = [(g, g, g) for g in greys]
    cols += [tuple(int(v) for v in rng.integers(20, 236, 3)) for _ in range(16)]
    ph, pw = px // 6, h // 4
    patches = []
    for i, col in enumerate(cols):
        r, c = divmod(i, 4)
        patches.append(((r * ph + 6, (r + 1) * ph - 6, h + c * pw + 6, h + (c + 1) * pw - 6), col))
    q = px // 16
    # slanted edge: signed distance (x - h/2) cos 5deg + (y - h/2) sin 5deg, dark side negative
    return {"patches": patches, "edge_roi": (q, h - q, q, h - q), "flat_roi": (h + q, px - q, q, h - q),
            "edge_center": (h / 2, h / 2), "edge_angle_deg": 5.0}


def detect(img_bgr: np.ndarray, dict_name: str = "DICT_5X5_1000"):
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    params = cv2.aruco.DetectorParameters()
    params.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
    det = cv2.aruco.ArucoDetector(aruco_dict(dict_name), params)
    corners, ids, _ = det.detectMarkers(gray)
    return corners, (ids.ravel().tolist() if ids is not None else [])


def rectify(img_bgr: np.ndarray, g: dict, out_px: int | None = None, window_mm: float | None = None,
            inner_mm: float | None = None) -> list[dict]:
    """Find every tile in a photo and warp its lesion window to out_px x out_px.

    Returns a list of dicts: tile k, rectified BGR image, markers used, reprojection RMSE (px) and
    ring_sharpness (focus measured outside the plate footprint, half-width inner_mm)."""
    out_px = out_px or g["rectified_px"]
    window_mm = window_mm or g["image_mm"]
    inner_mm = inner_mm or g["plate_mm"] / 2 + 1.0
    corners, ids = detect(img_bgr, g["aruco_dict"])
    ref = marker_corners_mm(g)
    by_tile: dict[int, list] = {}
    for c, i in zip(corners, ids):
        by_tile.setdefault(i // 4, []).append((i % 4, c.reshape(4, 2)))
    results = []
    scale = out_px / window_mm
    for k, found in by_tile.items():
        if len(found) < 2:
            continue
        src = np.concatenate([c for _, c in found]).astype(np.float32)
        dst = np.concatenate([(ref[pos] + window_mm / 2) * scale for pos, _ in found]).astype(np.float32)
        if len(found) >= 4:
            H, _ = cv2.findHomography(src, dst, 0)
        else:
            # 2-3 markers cluster on one side of the tile: a full perspective fit extrapolates badly
            # into the window (the self-test measured ~3 px = 0.25 mm offsets), so use an affine fit
            A, _ = cv2.estimateAffine2D(src, dst, method=cv2.LMEDS)
            H = None if A is None else np.vstack([A, [0, 0, 1]])
        if H is None:
            continue
        proj = cv2.perspectiveTransform(src[None], H)[0]
        rmse = float(np.sqrt(np.mean(np.sum((proj - dst) ** 2, axis=1))))
        warped = cv2.warpPerspective(img_bgr, H, (out_px, out_px), flags=cv2.INTER_LANCZOS4,
                                     borderMode=cv2.BORDER_REPLICATE)
        results.append({"tile": int(k), "image": warped, "n_markers": len(found), "reproj_rmse_px": rmse,
                        **_ring_stats(img_bgr, src, found, ref, g, inner_mm)})
    return results


def _ring_stats(img_bgr, src, found, ref, g, inner_mm: float, out_px: int = 464) -> dict:
    """Focus / motion check and exposure reference that a film cannot change.

    The plate (and any film on it) covers only the central +-plate_mm/2; the fiducials sit outside it.
    Sharpness is the variance of the Laplacian over the ring between inner_mm and the outer marker
    edge. Using the lesion window instead would reject exactly the blurriest film captures, i.e. drop
    data in proportion to the effect being measured (informative missingness)."""
    outer = 2 * (g["marker_center_mm"] + g["marker_mm"] / 2 + 1.0)
    sc = out_px / outer
    dst = np.concatenate([(ref[pos] + outer / 2) * sc for pos, _ in found]).astype(np.float32)
    if len(found) >= 4:
        H, _ = cv2.findHomography(src, dst, 0)
    else:
        A, _ = cv2.estimateAffine2D(src, dst, method=cv2.LMEDS)
        H = None if A is None else np.vstack([A, [0, 0, 1]])
    if H is None:
        return {"ring_sharpness": float("nan"), "ring_lin": float("nan")}
    w = cv2.cvtColor(cv2.warpPerspective(img_bgr, H, (out_px, out_px), flags=cv2.INTER_LINEAR,
                                         borderMode=cv2.BORDER_REPLICATE), cv2.COLOR_BGR2GRAY)
    lap = cv2.Laplacian(w, cv2.CV_64F)
    yy, xx = np.mgrid[0:out_px, 0:out_px]
    c = out_px / 2
    ring = np.maximum(np.abs(xx - c), np.abs(yy - c)) > inner_mm * sc
    # exposure reference: mean LINEAR brightness of the same ring (paper + markers, never under film)
    lin = ((w / 255.0 + 0.055) / 1.055) ** 2.4
    return {"ring_sharpness": float(lap[ring].var()), "ring_lin": float(lin[ring].mean())}


def quality(img_bgr: np.ndarray) -> dict:
    """Simple capture QC: sharpness (variance of Laplacian), clipping and mean brightness."""
    g = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    return {
        "sharpness": float(cv2.Laplacian(g, cv2.CV_64F).var()),
        "clip_hi_frac": float((img_bgr >= 250).any(-1).mean()),
        "clip_lo_frac": float((img_bgr <= 5).all(-1).mean()),
        "mean_lum": float(g.mean()),
    }
