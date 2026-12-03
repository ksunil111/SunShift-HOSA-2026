# SunShift protocol (version 1.0, freeze on Day 6 after the pilot)

Does sunscreen hide the visual warning signs of melanoma (colour, border, pattern) in close-up skin photos?

This file is the bench protocol. The research plan, rationale and references are in `docs/index.html`. Every change after the freeze goes in the workbook `Deviation_Log`, with date, who, what and why. Never overwrite a logged value.

---

## 1. Pre-registration (complete before the first main-experiment photo)

Copy this block into an email to the advisor (dated) or an OSF registration.

- **Primary outcome:** % change in **colour contrast** (CIE76 ΔE between the spot and the surrounding skin), relative to the mean of the same spot's bare photos (`07b_warning_signs.py`).
- **Primary test:** colour-contrast change under mineral 2.0 mg/cm² compared with the clean plate. Wilcoxon signed-rank test on **sheet averages** of the within-lesion difference (film − clean), two-sided, α = 0.05. Each sheet of 12 spots has its own clean plate and one plate per film condition, so the sheet (n = 10) is the independent unit. A lesion-level test would ignore shared plates and inflate false positives.
- **Secondary (Holm-corrected within each measure):**
  - colour contrast, border sharpness and pattern detail for every film condition against the clean plate
  - dose 1.0 against 2.0, by product
  - TOST equivalence of vehicle against clean, with bound ±RC
  - melanoma-only changes
  - the melanoma-detection model's score change and lost melanoma flags (`06_infer.py`, `07_analyze.py`)
- **Exploratory:** skin tone (ITA) and plate optics (transmission, white veil, blur).
- **Exclusions:** a photo is excluded only if it fails automatic QC:
  - card missing or ambiguous
  - fewer than 2 tile markers
  - reprojection > 3 px
  - ring sharpness < 0.5 × that day's median
  - more than 2% of lesion-window pixels clipped
  - a logged handling error, such as the film touched, the wrong plate or a dropped plate

  Re-shoot excluded photos the same day if possible. Lesion-window blur is never an exclusion reason, because it is partly the effect being measured.
- **Sample size:** 120 lesions (60 melanoma, 60 nevus). Do not add lesions after looking at results.

## 2. Equipment set-up (Day 3; re-check at the start of every session)

1. Put the copy stand on a stable table away from windows. Black cloth on the table. Room lights off, blinds closed.
2. Mount the phone lens-down, about 12 cm above the table. Use a bubble level so the phone is parallel to the table.
3. Mount the ring light with its diffuser at a fixed power. Record the setting. Tape marks for the light position.
4. In the manual camera app, set:
   - ISO 100
   - shutter fixed (about 1/60 to 1/125 s, so the gray card reads about 45-55% grey)
   - white balance fixed (e.g. 5000 K)
   - focus locked on a printed tile
   - HDR, scene optimiser, beauty and AI-enhance off
   - JPEG at maximum quality, plus RAW (DNG) if available

   Photograph the screen of settings once a day.
5. Tape an L-shaped guide for the tile and a box for the plate card next to it. The card must be fully in frame.
6. Each session starts with: the gray card, then the calibration target bare ×2, then through the clean plate ×2, then through each film plate ×1.

## 3. Phantom check (Day 3)

- Print `phantoms.pdf`, `calibration.pdf`, `cards.pdf` and `frames.pdf` at 100% (actual size), on matte paper, at the best print quality.
- Measure the printed 30 mm lesion square on three tiles. Accept 30.0 ± 0.3 mm. Otherwise fix the printer scaling and reprint.
- Cut the tiles at the outer edge, keeping all four markers. Store them flat in a folder, away from light.
- Use one print batch for the whole experiment. If you must reprint, log it and re-shoot the bare passes for those tiles.

## 4. Plate preparation (each capture day)

Wear nitrile gloves. Handle plates by the edges only.

1. Label the plate's edge with its plate ID from `plate_log.csv`, for example `D2-mineral-2-r3`.
2. Wipe the plate with a lint-free cloth. Let any isopropyl alcohol evaporate fully.
3. Put the plate on the scale and tare it. Write `plate_tare_mg`.
4. Shake or stir the product. Put 25 small dots in a 5 × 5 grid with a needle-free syringe or finger cot, totalling the target mass:
   - 14.5 mg for 1.0 mg/cm²
   - 29.0 mg for 2.0 mg/cm²

   Accept ±10%. Remove or add product with a clean toothpick.
5. Spread with a finger cot pre-saturated with the same product:
   - 30 s of small circles
   - then 15 s of light strokes left-right
   - then 15 s up-down

   Use the same person for every plate where possible.
6. Re-weigh. Record `plate_plus_film_mg` and `applied_mg`, and compute `actual_mg_cm2` = applied / 14.52.
7. Put the plate film-side up under a clean box lid for at least 15 minutes. Write `spread_start_hhmm`.
8. Clean plate: same handling, no product. Frosted plate (pilot only): tape one layer of tracing paper to a clean plate.
9. Make three replicate plates per product and dose (24 plates), plus one clean plate per sheet, each day. Discard all plates at the end of the day.

## 5. Capture passes (follow `capture_plan.csv` exactly)

For each row (one pass = one plate over the 12 tiles of one sheet):

1. Put the plate card in its box.
2. Bare pass: no plate. Otherwise lower the plate film-side up onto the tile, centred inside the corner ticks. Never touch or slide the film surface. Lift and place the plate by its edges.
3. Take one photo per tile: tap the shutter with the remote or a 2 s timer, so there is no shake. Move to the next tile.
4. Initial the `done_initials` cell in the printed plan.
5. If a photo is blurred, the film was touched, or the wrong card is visible: re-shoot it immediately and write it in the Deviation_Log. The script keeps both and the QC flags the bad one.

The order of passes is randomised by the plan. Do not reorder.

Every hour, write room temperature and relative humidity in `Environment_Log`.

## 6. No human skin is photographed

This version tests printed images only. A real-skin study is listed as future work, to be done with a dermatologist.

## 7. Data handling

- Copy phone photos to `data/captures/raw/` at the end of each session. Do not rename them: shooting order is preserved by filename.
- Back up the raw folder to two places on the same day.
- Run `04_rectify.py` after each session. Check `qc.csv` for `card_count_*` or `no_tile` rows and fix them by re-shooting.
- Do not open `predictions.csv` and analysis outputs until capture is complete (Day 16), except for the pilot.

## 8. Ethics and safety summary

- Phantoms are public, de-identified archive images (ISIC, CC BY-NC 4.0). Attribute the archive.
- The survey is anonymous, for adults 18+, voluntary, and collects no names, contacts or medical history.
- No one receives a diagnosis. Nothing in this study is medical advice.
- Sunscreen products are used only on plastic squares, with gloves. Keep them away from eyes.

---

## Appendix A: Anonymous community survey (adults 18+; about 2 minutes)

**Opening statement.** "We are high-school HOSA students studying sunscreen and skin photos. This survey is voluntary and anonymous: no names or contact information. You must be 18 or older. Completing it means you agree to take part. You may skip any question."

1. On a typical summer week, on how many days do you put sunscreen on your face or arms? (0 / 1-2 / 3-4 / 5-6 / 7)
2. What kind do you usually use? (chemical / regular SPF lotion / mineral (zinc or titanium) / tinted mineral / SPF makeup or tinted moisturiser / I don't know / none)
3. Do you use a tinted sunscreen or makeup with SPF? (yes / no / not sure)
4. Have you ever photographed a spot on your skin to show a doctor, use in telehealth, or check with an app? (yes, doctor or telehealth / yes, app / yes, both / no)
5. If yes: did you remove sunscreen or makeup before taking the photo? (yes / no / don't remember / wasn't wearing any)
6. Would you trust an app's result about a mole? (not at all / a little / somewhat / a lot)
7. Optional: the first three digits of your ZIP code ___

Tally the answers in the workbook `Survey_Tally` sheet. Report each proportion with n and a Wilson 95% CI. Do not report subgroups smaller than 10.

## Appendix B: Shelf audit form

Record store type (pharmacy, supermarket, discount, other) and the first three ZIP digits. Do not record the store name on the poster.

For each sunscreen or SPF-makeup product facing:

- filter class: chemical, mineral, tinted mineral or hybrid, from the active-ingredient panel
- SPF
- size in oz
- price
- whether it is tinted

Count facings once per product per store.
