"""Make everything that gets printed, plus the capture plan and blank logs.

Prints (US Letter, 600 dpi, print at 100% / "actual size", matte paper):
  phantoms.pdf     120 lesion tiles, 12 per page, labelled only T000..T119 (diagnosis is NOT printed:
                   the person holding the camera stays blind to melanoma vs nevus)
  calibration.pdf  calibration targets (ids 240-249) for measuring each plate's optics
  frames.pdf       in-vivo ArUco frame stickers (cut out the 20 mm window, place around a mole)
  cards.pdf        one ArUco "plate card" per plate per capture day; lay it beside the tile in
                   every photo so each image records its own condition automatically

Then measure one printed 30 mm square with a ruler: if it is not 30.0 +- 0.3 mm, the printer
scaled the page; fix the print setting and reprint.
"""
from __future__ import annotations

import argparse
import itertools
import os
import sys

import cv2
import numpy as np
import pandas as pd
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sunshift import ensure_dir, load_config  # noqa: E402
from sunshift.markers import calibration_target, mm2px, render_card, render_tile  # noqa: E402

CARD_ID0 = 480   # ArUco ids 480..799 are reserved for plate cards (tiles 0..119 use 0..479)


def square_crop(img):
    s = min(img.shape[:2])
    y, x = (img.shape[0] - s) // 2, (img.shape[1] - s) // 2
    return img[y:y + s, x:x + s]


def paginate(tiles: list[np.ndarray], g: dict, title: str) -> list[Image.Image]:
    dpi = g["dpi"]
    W, H = mm2px(g["page_mm"][0], dpi), mm2px(g["page_mm"][1], dpi)
    cols, rows = g["grid"]
    tp = mm2px(g["tile_pitch_mm"], dpi)
    x0, y0 = (W - cols * tp) // 2, (H - rows * tp) // 2
    pages = []
    for start in range(0, len(tiles), cols * rows):
        page = np.full((H, W, 3), 255, np.uint8)
        for j, t in enumerate(tiles[start:start + cols * rows]):
            r, c = divmod(j, cols)
            page[y0 + r * tp:y0 + (r + 1) * tp, x0 + c * tp:x0 + (c + 1) * tp] = t
        cv2.putText(page, f"{title}  page {start // (cols * rows) + 1}  print at 100% (actual size)",
                    (x0, y0 - 40), cv2.FONT_HERSHEY_SIMPLEX, 1.3, (90, 90, 90), 3, cv2.LINE_AA)
        pages.append(Image.fromarray(page))
    return pages


def save_pdf(pages: list[Image.Image], path: str, dpi: int) -> None:
    pages[0].save(path, save_all=True, append_images=pages[1:], resolution=dpi)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--sheets-per-day", type=int, default=3)
    ap.add_argument("--n-frames", type=int, default=12)
    args = ap.parse_args()
    cfg = load_config(args.config)
    P, g, Dz = cfg["paths"], cfg["geometry"], cfg["design"]
    out = ensure_dir(P["print_dir"])
    ph = pd.read_csv(P["phantoms_csv"])
    per_page = g["grid"][0] * g["grid"][1]

    # ---- phantom tiles
    tiles = []
    for _, r in ph.sort_values("tile").iterrows():
        img = square_crop(cv2.cvtColor(cv2.imread(r.path), cv2.COLOR_BGR2RGB))
        tiles.append(render_tile(img, int(r.tile), g, label=f"T{int(r.tile):03d}"))
    save_pdf(paginate(tiles, g, "SunShift phantoms"), os.path.join(out, "phantoms.pdf"), g["dpi"])

    # ---- calibration targets
    tgt = calibration_target(1024)
    ctiles = [render_tile(tgt, k, g, label=f"CAL{k}") for k in g["calib_tile_ids"]]
    save_pdf(paginate(ctiles, g, "SunShift calibration"), os.path.join(out, "calibration.pdf"), g["dpi"])
    cv2.imwrite(os.path.join(out, "calibration_target_digital.png"), cv2.cvtColor(tgt, cv2.COLOR_RGB2BGR))

    # ---- in-vivo frames
    ftiles = [render_tile(None, g["frame_tile_ids_start"] + i, g, label=f"F{i:02d} cut window", window_only=True)
              for i in range(args.n_frames)]
    save_pdf(paginate(ftiles, g, "SunShift in-vivo frames"), os.path.join(out, "frames.pdf"), g["dpi"])

    # ---- capture plan (balanced replicate-plate assignment, randomised condition order per sheet)
    n_sheets = int(np.ceil(len(ph) / per_page))
    conds = list(itertools.product(Dz["products"], Dz["doses_mg_cm2"]))
    R = Dz["replicate_plates"]
    rng = np.random.default_rng(cfg["dataset"]["seed"])
    plan, plates = [], {}

    def plate_id(day, product, dose, rep):
        pid = f"D{day}-{product}-{dose:g}-r{rep}" if product not in ("bare",) else f"D{day}-bare"
        if pid not in plates:
            plates[pid] = {"plate_id": pid, "day": day, "product": product, "dose_mg_cm2": dose,
                           "rep": rep, "card_id": CARD_ID0 + len(plates)}
        return pid

    for s in range(n_sheets):
        day = s // args.sheets_per_day + 1
        order = [conds[i] for i in rng.permutation(len(conds))]
        cr = s % args.sheets_per_day + 1   # every sheet gets its OWN clean plate: sheets are independent units
        passes = [("bare", 0.0, 1)] + [("clean", 0.0, cr)] + [(x, 0.0, 1) for x in Dz.get("extra_passes", [])]
        passes += [(p, d, (s + j) % R + 1) for j, (p, d) in enumerate(order)]
        passes += [("clean", 0.0, cr), ("bare", 0.0, 1)]
        for pi, (prod, dose, rep) in enumerate(passes):
            pid = plate_id(day, prod, dose, rep)
            plan.append({"day": day, "sheet": s + 1, "pass": pi + 1, "product": prod, "dose_mg_cm2": dose,
                         "plate_id": pid, "card_id": plates[pid]["card_id"],
                         "tiles": f"T{s * per_page:03d}-T{min(len(ph), (s + 1) * per_page) - 1:03d}",
                         "n_photos": min(per_page, len(ph) - s * per_page), "done_initials": ""})
    pd.DataFrame(plan).to_csv(P["capture_plan_csv"], index=False)

    # ---- plate cards
    cards = [render_card(meta["card_id"], pid, g) for pid, meta in plates.items()]
    save_pdf(paginate(cards, g, "SunShift plate cards"), os.path.join(out, "cards.pdf"), g["dpi"])

    # ---- blank plate log (filled by hand / in the spreadsheet during plate preparation)
    area_cm2 = (g["plate_mm"] / 10) ** 2
    pl = pd.DataFrame(plates.values())
    pl["target_mg"] = (pl.dose_mg_cm2 * area_cm2).round(1)
    for col in ["product_name_lot", "plate_tare_mg", "plate_plus_film_mg", "applied_mg", "actual_mg_cm2",
                "spread_start_hhmm", "first_photo_hhmm", "operator", "room_temp_c", "room_rh_pct", "notes"]:
        pl[col] = ""
    ensure_dir(os.path.dirname(P["plate_log_csv"]))
    pl.to_csv(P["plate_log_csv"], index=False)
    print(f"{len(ph)} phantoms on {n_sheets} pages; {len(plan)} passes; {len(plates)} plates/cards; "
          f"plate area {area_cm2:.2f} cm^2 -> 1.0 mg/cm^2 = {area_cm2:.1f} mg, 2.0 = {2 * area_cm2:.1f} mg")
    print("outputs ->", out)


if __name__ == "__main__":
    main()
