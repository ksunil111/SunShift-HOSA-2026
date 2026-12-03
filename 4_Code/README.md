# SunShift

**Research question.** Do common sunscreens (chemical, mineral, tinted mineral), at a normal (1.0 mg/cm²) and a thick (2.0 mg/cm²) amount, hide the visual warning signs of melanoma (colour contrast, border sharpness, pattern detail) in close-up skin photos?

This is a team project for the HOSA Research Poster event (2026-2027, Teamwork category). The primary data are the team's own photographs of printed dermoscopic melanoma and nevus images, taken through weighed sunscreen films on acrylic plates. The main result comes from `07b_warning_signs.py`. A melanoma-detection model (`03`, `06`, `07`) is a secondary measure. No human skin is photographed, and nothing here diagnoses anyone.

## Pipeline

| Step | Script | What it does | Output |
|---|---|---|---|
| 0 | `00_download_isic.py` | ISIC 2019 (CC BY-NC 4.0): keep MEL + NV only | `data/isic2019/images` |
| 1 | `01_build_splits.py` | lesion-grouped train/val/phantom split, pHash leakage screen, skin-tone-stratified phantom choice | `splits.csv`, `phantoms.csv`, contact sheet |
| 2 | `02_make_print_sheets.py` | printable tiles with ArUco fiducials, calibration targets, in-vivo frames, plate cards, capture plan, plate log | `data/print/*.pdf`, `capture_plan.csv`, `plate_log.csv` |
| 3 | `03_train.py` | EfficientNet-B0 / ResNet-50, baseline vs physics film augmentation | `models/*.pt` |
| 4 | `04_rectify.py` | detect card + tile in every photo, warp to metric square, QC | `rectified/`, `qc.csv` |
| 5 | `05_fit_optics.py` | per-plate transmission, veil, blur, non-uniformity | `film_params.json`, `optics_summary.csv` |
| 6 | `06_infer.py` | all models (+ optional MONET concepts) on all captures and digital originals | `predictions.csv` |
| 7 | `07_analyze.py` | model-score analysis (secondary): noise floor, tests, mixed model, figures | `results/` |
| 7b | `07b_warning_signs.py` | **primary**: colour contrast, border sharpness, pattern detail vs bare | `results/warning_signs_*` |
| 8 | `08_power.py` | simulation power analysis (re-run with pilot noise) | console |
| 99 | `99_synthetic_e2e.py` | full synthetic self-test with planted effects | `selftest/` |

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python scripts/99_synthetic_e2e.py   # proves the pipeline runs end to end (about 5-15 min on CPU)
```

Training on real ISIC data: use Google Colab (free T4 GPU). Upload this folder, `pip install timm imagehash statsmodels`, then run steps 0, 1, 3.

## Order of work

1. Steps 0-2 on Day 2-3. Print `phantoms.pdf`, `calibration.pdf`, `cards.pdf` at 100% scale on matte paper; check the 30 mm square with a ruler.
2. Pilot (Days 5-6): one sheet, all passes. Run 4, 5, 7 on the pilot; re-run `08_power.py --sw <measured>`; freeze the protocol.
3. Train models (step 3) while capturing (Days 8-16). After the pilot, copy `data/film_params.json` to `data/film_params_pilot.json`. The film-augmented model samples pilot plates only (`--film-aug pool --pool-json data/film_params_pilot.json`), never the main-experiment plates, so robustness is tested on films it has never seen.
4. Steps 4, 6, 7 after capture. Every poster number comes from `results/results_summary.md`.

## Design decisions the self-test forced

The synthetic self-test (`99`) caught two real problems, and both are fixed.

- **QC must not depend on the lesion window.** A Laplacian-sharpness rule on the lesion rejected 6 of 12 mineral 2.0 mg/cm² photos. That discards data in proportion to the effect being measured, which biases the result toward "no effect". Focus is now judged on the fiducial ring outside the plate footprint, relative to that day's median. Lesion sharpness is reported but never used to exclude a photo.
- **Blur must be fitted on a binned edge-spread function, not on whole-image RMSE.** Smoothing a noisy reference lowers RMSE even when there is no real blur, so near-zero-blur films read as about 0.3 mm. `fit_blur_sigma` now uses the slanted-edge ESF with free gain, offset and sub-pixel shift per channel. It recovers σ = 0.05-0.40 mm exactly on synthetic edges. The resolution limit is about one rectified pixel: 0.04 mm at 768 px.

## Data and licences

ISIC 2019 images: CC BY-NC 4.0 (non-commercial, attribute Tschandl 2018, Codella 2018, Combalia 2019). MONET weights: CC BY-NC-SA 4.0. Captured phantom photos are derivatives of CC BY-NC images and may be shared under the same terms. In-vivo photos of team members are never published.
