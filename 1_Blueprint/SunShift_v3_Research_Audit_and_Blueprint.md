# SunShift v3: Research Audit and Blueprint

Dec 3, 2026 · SunShift team (HOSA Research Poster 2026-27)

**Verdict: keep SunShift, narrow it, and finish it by Jan 3.** The core bench experiment (printed dermoscopic lesions photographed through weighed product films) is sound and already engineered. Three parts of the recent rewrite fail verification and should go. The one real gap in clinical guidance is sunscreen, not makeup, so sunscreen becomes the centre of the story.

**Community research is a full part of v3.** An anonymous survey of Tampa Bay residents aged 13 and older asks what people wear on their skin and what they plan to do before a skin check. It sits beside an audit of what local practices tell patients, so the lab result can be read against real local habits.

**What checking the primary sources changed (Dec 3, 2026):**

1. **There is no documented doctor disagreement.** All 6 prep pages opened (Henry Ford, MD Anderson, Cleveland Clinic, Skin Cancer Foundation, MedlinePlus, American Cancer Society) say to remove makeup and nail polish. Only Henry Ford mentions sunscreen, and it *allows* it ("nothing on your face but sunscreen"). It also allows self-tanner ("That's fine"). The defensible gap: guidance is silent or permissive on sunscreen.
2. **Gyllencreutz 2013 found the opposite of "hiding".** In 7 patients, self-tanner made *facial* lesions look *more* suspicious (equivocal 42% vs 12% and 69% vs 19%, 2 raters). Body naevi showed no significant change. A 2026 systematic review (Laferté) calls the dermoscopy effect "minor". Self-tanner leaves the experiment.
3. **The search-summary claim that MD Anderson says "skip lotions" is false.** The page says makeup and nail polish. Every fact on the poster must come from an opened page.
4. **Hillsborough melanoma incidence is verified and rising:** 26.7 per 100,000 (95% CI 25.6-27.9), 2019-2023, +2.1% per year. US: 23.8.
5. **HOSA scores 0 for Images if the poster has more than 5 images, and logos and tables count as images.** This is the single biggest rubric trap.

**The team votes on these by Dec 5:**

- [ ] Adopt v3 (sunscreen-centred bench study + Tampa community survey + guidance audit + AI reader)
- [ ] Replace the photo-rating survey with a community survey for ages 13+ (habits and plans, no lesion images; parent permission for under-18s; sections D-G and the appendix)
- [ ] Drop the self-tanner day count and the wipe test on skin (no human-skin photos at all)
- [ ] ClearCheck becomes exploratory: poster space only if it beats the one-number baseline
- [ ] Polarized lighting stays in only if the Dec 12 pilot passes

AI-assisted: Claude drafted this audit. HOSA expects the research question and the poster wording in the team's own words. Check the AI-use rule in the HOSA General Rules and Regulations: it is not in the event guidelines PDF.

## A. Executive research assessment

The strongest version of SunShift is a controlled optical study. It asks whether the sunscreen patients are allowed to wear to a skin check changes the features dermatologists use to judge a spot. It also asks whether the change is visible enough for a clinician to notice and wipe off.

**Original identity (kept):** products on the skin (sunscreen, makeup; self-tanner considered) may change how a pigmented lesion looks in close-up or dermoscopic images. This matters for preparing for skin exams.

**What is already strong:**

- A working, self-tested pipeline (`SunShift code folder`): ArUco-aligned tiles, rectification, automatic QC, warning-sign metrics, sheet-level statistics, a synthetic end-to-end test.
- The bench study, audit and AI reader involve no human subjects. The one human-subjects part is the anonymous community survey (F), with consent and parent permission for under-18s. Every number is the team's own data.
- The previous self-test already caught pseudo-replication (a lesion-level test gave about 48% false positives) and moved the test unit to the sheet.

**What was weak:**

- The problem framing ("doctors disagree") is not supported by any source opened.
- Self-tanner cannot be modelled on plastic, and the in-vivo evidence points the other way.
- The old photo-rating survey measured lay perception of dermoscopy images, not the research question; v3 replaces it with a habits-and-plans survey.
- Seven components in five weeks over winter break, with an 80-150 response survey.
- ML was justified as novelty, not as a measurement. ClearCheck's cross-validation leaked plate identity (fixed Dec 3, see H).

**The opportunity:** clinical guidance tells patients to remove makeup but is silent on, or permits, sunscreen. Nobody has measured whether common sunscreens are optically neutral for dermoscopic features. The best available Tampa hook is real: Hillsborough incidence is rising +2.1% per year.

**Level of evidence this project can reach:** Level B, plus an automated proxy for Level C.

| Level | Claim | Reachable by Jan 3? |
| --- | --- | --- |
| A | The product changes the image | Yes |
| B | The change alters measured lesion features (colour contrast, border, structure) beyond photo-to-photo noise | Yes, **primary** |
| C | The change alters interpretation | Partly: an AI reader's melanoma score, not humans |
| D | The change causes clinical harm (missed or delayed diagnosis) | No. Never claim it |

## B. Eight-issue correction matrix

Each of the eight weaknesses has a concrete fix. None of the fixes needs human skin photos.

| # | Weakness | Why it matters | Correction |
| --- | --- | --- | --- |
| 1 | "Tampa Bay doctors disagree" premise | Unverified. Henry Ford, MD Anderson and Cleveland Clinic are not in Tampa, and all agree on makeup. A judge who checks would see a manufactured controversy. | **Delete it.** New premise, verified on the 6 opened pages: guidance agrees on removing makeup and nail polish, but is **silent or permissive on sunscreen** (Henry Ford allows it). Measure what local practices actually publish (Issue 6). The question stays interesting even if every office says the same thing. |
| 2 | "Wouldn't the doctor just see it and wipe it off?" | The strongest judge objection. Without an answer, the result looks clinically empty. | **Measure noticeability as a second outcome.** For every film, compute *conspicuity*: the colour shift of the plain skin around the spot (ΔE00). Plot conspicuity against contrast loss. A product that changes lesion features but is hard to see is the case that matters; a product that is obvious will be removed. Claim Level B only (table in A). |
| 3 | Self-tanner and Gyllencreutz 2013 | Self-tanner (DHA) colours skin by reacting with proteins in the skin's outer layer, which paper and plastic lack. Gyllencreutz found that self-tanner made facial lesions look **more** suspicious; body naevi showed no significant change. A 2026 systematic review calls the dermoscopy effect minor. | **Remove it from the experiment**; keep it in background, limitations and future work. Testing it validly needs real skin, approvals for minors, and weeks of daily photos. Poster line: "Self-tanner is a separate, already-studied question (false alarms, not hiding)." |
| 4 | Plastic plates over prints are not skin | Absorption, drying, texture, gloss and spread differ on skin. The plate also lifts the film off the print. | Keep the phantom; this is a measurement model, not a skin model. Add: a **plain-lotion film control** (separates any film from filters and pigment), **thin cast acrylic (1.5 mm or less, thickness recorded)**, fixed 15-minute drying with time-since-spread logged, cross-polarized capture (dermatoscope-like, gated by the pilot), CIEDE2000 colour difference, and a gray-card plus calibration-target check every session. Never claim skin results. |
| 5 | Public "would you get this checked?" survey | Lay people cannot read dermoscopy images. It measures perception, not exam conditions. It shows melanoma images to strangers, needs consent and review, and 80-150 holiday responses is unrealistic. | **Replace it.** Use a 13-question community survey of habits and plans, with no lesion images, for Tampa Bay residents aged 13+: anonymous, a consent page, parent permission for 13-17, target n = 150, reported as a convenience sample (F, G, appendix). The AI reader (H) stays the blinded interpretation proxy. |
| 6 | Dermatology office inquiry | Without rules it can produce fabricated or cherry-picked "findings". A handful of offices is not representative. | **Keep it as a structured audit of published prep instructions.** Defined search frame (Hillsborough, Pinellas, Pasco), fixed coding sheet, 2 independent coders, Cohen's κ, date-stamped saved copies. Report totals only, never office names. Phone calls are optional, use one scripted question, and ask nothing about patients. Share results as student findings, never as instructions. |
| 7 | Scope and timeline (7 parts, 5 weeks, winter break) | Risk of an unfinished poster. | **4 components:** (1) bench study, primary; (2) community survey, ages 13+; (3) guidance audit, context; (4) AI reader, secondary. The ClearCheck model is exploratory. One dose (1.0 mg/cm²). Bench capture ends Dec 21 and its analysis is frozen Dec 23; the survey closes Dec 27; the PDF is uploaded Jan 8. |
| 8 | Unverified numbers and the "148-156 of 165" estimate | An unsupported number on a poster costs credibility. The estimate is not a forecast. | Every number traces to a row in the literature register (I) or to `results/`. The estimate is withdrawn; section L gives a criterion-by-criterion audit instead. Unverified so far: the "11.4% of women" sunless-tanning figure (not in the Dodds 2018 abstract), the StatPearls wording, and "Young 2021 6.5-22%". Drop them unless the full text is opened. |

## C. Additional issues discovered

The audit found 24 more problems; 2 code problems are already fixed. Severity: **H** = could invalidate a result or cost major points; **M** = weakens it; **L** = polish.

| # | Sev | Issue | Fix |
| --- | --- | --- | --- |
| C1 | H | HOSA Images: more than 5 images scores 0. Logos and tables count. | Exactly 5 images, no decorative logos (M). |
| C2 | H | `09_clearcheck.py` grouped cross-validation by lesion. All 12 lesions on a sheet share the same plates, so plate texture leaked into the test folds. | **Fixed Dec 3:** leave-one-sheet-out, plus a one-feature baseline. Self-test reran. |
| C3 | H | The film sits on top of the plate, so the plate's thickness separates the film from the print. A scattering layer blurs more the farther it is from the object, so the setup **overstates blur**. | Use cast acrylic, 1.5 mm or less; measure it with calipers and report it. State the bias direction on the poster. |
| C4 | H | PROTOCOL step 4.2 wipes plates with isopropyl alcohol, which can craze acrylic. | Use new plates each day. Clean only with mild soap and water, rinse, air-dry. |
| C5 | H | Phone processing (local tone mapping, sharpening, "scene optimiser") can change differently with each image's content, even with settings locked. | Shoot RAW (DNG) if the phone supports it. Otherwise the bare-repeat noise floor and clean-plate control absorb it; check calibration-target drift every session. |
| C6 | M | The colour metric was CIE76, which is not perceptually uniform. | **Added Dec 3:** `sunshift/color.py` CIEDE2000, matching all 4 published test pairs (Sharma 2005). Switch the primary metric to ΔE00. |
| C7 | M | % change is unstable for low-contrast naevi (small denominators). | Primary metric in absolute ΔE00 units; % retention is secondary. |
| C8 | M | One product per category means results are product-specific, not category-wide. | Title and conclusions say "the tested products". |
| C9 | M | Foundation and tinted-sunscreen shade versus the printed skin tone is a confound. | Record shade names and per-lesion skin tone (ITA); exploratory ITA analysis. |
| C10 | M | Films keep drying, which causes drift. | Randomized pass order (already in the plan); log time since spread for every pass. |
| C11 | M | Under crossed polarizers, stress in acrylic shows coloured fringes. | Pilot gate: a clean plate under cross-polarization must stay within the noise floor, else drop polarization. |
| C12 | M | Scale mismatch: lesion prints are about 1.2-1.5× life size (if a dermoscope field is about 20-25 mm, an assumption), but the film is not magnified. | Limitation: film texture is under-magnified relative to lesion features. |
| C13 | M | Prints cannot reproduce every dermoscopic colour (blue-white veil may be out of printer gamut). | Limitation; report the bare-print vs digital-original shift (already in `06`). |
| C14 | M | The AI reader was trained on the same archive and reads re-photographed prints, which is domain shift. | Report bare-print vs digital score shift as the baseline; compare film effects to bare prints, never to digital originals. |
| C15 | M | Asymmetry (the A of ABCD) cannot change by design: the outline is fixed from the bare photo. | Say so: C, B and D are measured; A is not. |
| C16 | M | HOSA Methods requires "how data was shared". Teams often forget it. | Sharing plan in F and M. |
| C17 | M | References are about 100 words (suggested). The old plan had 18 or more sources. | 5-6 references on the poster; the full register stays in the handout. |
| C18 | M | Rules cited in the rewrite ("rule 21, 23, 30, 33") are not in the event guidelines PDF. | Advisor confirms them in the HOSA General Rules and Regulations (GRRs). |
| C19 | M | The regional upload date (assumed Jan 9) and the FL HOSA SLC rules are unverified. | Advisor confirms by Dec 7; the plan uploads Jan 8. |
| C20 | L | "Warning signs" is ambiguous: the public ABCDE rule vs the dermoscopic ABCD rule (Nachbar 1994). | Use "dermoscopic features (colour contrast, border sharpness, structure detail)". |
| C21 | L | The MD Anderson prep page was last reviewed Feb 27, 2017. | Cite it with its date. |
| C22 | L | The "target population" of a bench study is unclear. | Define it: pigmented lesions as imaged at skin exams (ISIC images), Tampa Bay residents aged 13+ (survey), and Tampa Bay dermatology practices (audit). |
| C23 | L | The person capturing photos knows the condition, so capture cannot be blinded. | All measurements are automatic and the outline comes from bare photos, which limits bias; state it. |
| C24 | L | ISIC images are CC BY-NC: attribution is required. | One reference line plus an acknowledgement. |

## D. Final research concept

**Working title (team rewords it):** "Clear Enough to Check? How Sunscreen and Makeup Change What a Dermatoscope Sees"

Four linked parts, each feeding the next:

1. **Community survey (Tampa Bay, ages 13+):** an anonymous 13-question survey of what people wear on their skin, whether they have had skin checks, and what they plan to do with sunscreen and makeup before one. This is the community research arm: it shows how often the tested products are actually on people's skin.
2. **Guidance audit (context, Tampa):** what Tampa Bay dermatology practices tell patients to remove before a skin exam. This establishes the gap (expected: makeup yes, sunscreen rarely), with the result reported whatever it is.
3. **Bench study (primary):** 120 printed dermoscopic images (60 melanoma, 60 benign naevi) photographed bare, through a clean plate, and through 5 weighed films (plain lotion, clear chemical sunscreen, white mineral sunscreen, tinted mineral sunscreen, liquid foundation). Outcomes: lesion colour contrast (primary), border sharpness, structure detail, and the film's own noticeability.
4. **AI reader (secondary):** a melanoma classifier, never trained on these 120 images, scores every photo. Does a film shift the melanoma score or flip a melanoma flag, compared with the clean plate?

**How the parts connect:** the survey shows what people wear and plan to do, the audit shows what clinics tell them, and the bench study shows what those products do to a lesion's image. Together they answer one community question: do Tampa Bay residents arrive at skin checks with products that change what the dermatoscope sees?

**Why sunscreen is the centre:** makeup is already covered by guidance, so it serves as the "known" comparator. Sunscreen is the product patients may legitimately wear into the exam.

**What the project will never claim:** that any product causes missed melanoma; that results apply to real skin; that patients should skip sunscreen. Message: *wear sunscreen daily; ask whether to wash it off before a dermoscopy exam.*

## E. Final research question and hypotheses

**Research question:** In a controlled dermoscopy-style imaging model, do common sunscreens and a liquid foundation, applied at a realistic 1.0 mg/cm², reduce the colour contrast of melanoma and mole images more than normal photo-to-photo variation? And are the products that change the lesion most also the easiest to notice?

**Primary hypothesis (H1):** compared with a clean plate, at least one product film lowers lesion-to-skin colour contrast (ΔE00) by more than the repeatability coefficient (RC).

- **H0 (per product):** the sheet-level median difference in contrast (film minus clean) is 0.
- **Prediction (stated before data):** tinted mineral ≥ white mineral ≥ foundation > clear chemical ≈ plain lotion. This is a prediction, not a result.

**Secondary hypotheses (Holm-corrected within each family):**

- **H2:** films lower border sharpness and structure detail versus clean.
- **H3:** a product's contrast loss is weakly related to its conspicuity, so some films change lesion features while staying hard to see. Descriptive: Spearman ρ across sheet × product, plus the quadrant chart.
- **H4:** films shift the AI reader's melanoma score and reduce melanoma flags at the pre-set threshold, versus clean.
- **H5 (pilot-gated):** cross-polarized lighting reduces the film effect, which would separate surface glare from scattering and pigment.

**Exploratory, labelled as such:** melanoma vs naevus differences; perilesional skin tone (ITA); time since spread.

**Community research question (survey):** among Tampa Bay residents aged 13 and older, how often do people wear sunscreen, tinted sunscreen and makeup, and what do they plan to do with them before a skin check?

Survey outcomes, fixed before the survey opens (each is a % of respondents with a Wilson 95% CI):

- **S1 (primary survey outcome):** what people would do with sunscreen on the skin being checked: leave it on, wash it off, ask the office first, or not sure (Q7).
- **S2:** % who wear sunscreen on 5 or more days in a typical summer week (Q4).
- **S3:** % who use a tinted, mineral or SPF-makeup product, the types the bench study tests (Q5).
- **S4:** among people who have had a skin check, % who were told what to remove, and whether sunscreen was mentioned (Q9).
- **S5:** spot photos for a doctor or app, whether products were removed first, and trust in skin-check apps (Q10-Q12).
- **One planned comparison:** teens (13-17) vs adults (18+) on S1 and S2, Holm-corrected across the 2 tests.

S1 has no right or wrong answer, because guidance itself is silent or permissive on sunscreen. The survey measures what people do, not whether they are wrong.

## F. Complete experimental design

A within-sheet repeated-measures design: 10 sheets × 12 lesions × 7 film conditions × up to 2 lighting states. The sheet is the independent unit (n = 10 per product), because each sheet gets its own freshly made plates.

### Variables

| Type | Variable | Levels or definition |
| --- | --- | --- |
| Independent 1 | Film condition | bare (no plate) × 2, clean plate × 2, plain lotion, clear chemical SPF, white mineral (zinc oxide) SPF, tinted mineral SPF, liquid foundation: each film 1.0 mg/cm² (14.5 mg on a 14.52 cm² plate, ±10%) |
| Independent 2 (pilot-gated) | Lighting | parallel-polarized vs cross-polarized (one polarizer on the light, a rotatable polarizer on the lens) |
| Blocking | Sheet; lesion class; skin tone | 10 sheets; melanoma or naevus (6 + 6 per sheet); ITA measured from the bare photo |
| Primary dependent | Colour contrast **C** | ΔE00 between the mean Lab of the lesion core and the mean Lab of the surrounding skin ring |
| Secondary dependent | Border sharpness **B**; structure detail **D**; conspicuity **K**; glare **G**; AI score | B: mean L\* gradient across the outline (L\*/mm). D: SD of (L\* minus 1 mm Gaussian blur) inside the lesion. K: ΔE00 of the skin ring, film vs clean. G: % of lesion-window pixels with L\* ≥ 95. AI: melanoma logit and flag |
| Controlled |  | dose, plate area, spreading routine and person, 15-minute drying, light power and position, camera height (12 cm), ISO, shutter, white balance, focus lock, print batch, room darkness, plate thickness |
| Logged covariates |  | time since spread (min), room °C and %RH hourly, plate thickness (mm), product lot and shade |
| Possible confounds |  | drying drift, phone tone mapping, plate birefringence, shade mismatch, print fading, placement offset |

### Controls

- **Bare repeats (start and end of each sheet):** the capture noise floor (RC) and drift check.
- **Clean plate × 2:** removes the plastic's own effect; every film is compared with it.
- **Plain-lotion film:** any emulsion layer without UV filters or pigment; separates "a film" from "this ingredient".
- **Positive control (pilot only):** a frosted plate (tracing paper) must produce a large drop, proving the metrics can detect an effect.
- **Calibration:** an 18% gray card and the printed calibration target, bare × 2, at the start of every session.

### Apparatus

The phone points straight down on a copy stand, 12 cm above a black cloth, levelled with a bubble level. A ring light with a diffuser is set to a recorded power. Taped L-guides fix the tile and the plate card. The manual camera app runs ISO 100 with fixed shutter, white balance (5000 K) and focus, and HDR, beauty and AI-enhance off. Shoot JPEG at maximum quality plus RAW if available, with a 2 s timer or a remote. For lighting state 2: linear polarizer film over the ring light, a clip-on rotatable polarizer on the lens, with 2 stored exposure presets.

### Experimental matrix

| Item | Count |
| --- | --- |
| Lesions | 120 (60 melanoma, 60 naevus) on 10 sheets of 12, plus 1 pilot sheet of 12 different images |
| Passes per sheet | 9 (bare × 2, clean × 2, 5 films × 1) |
| Photos per sheet | 108 per lighting state (216 with polarization) |
| Main photos | 1,080 (2,160 with polarization) |
| Plates | 60 main (6 per sheet) + 7 pilot |
| Statistical n | 10 sheets per product comparison |

**Sample size justification:** n = 10 sheets was pre-set and checked by simulation (`08_power.py`). Re-run it with the pilot's measured noise on Dec 13. If power for a 1.0 ΔE00 contrast loss is below 80%, add sheets **before** main capture, never after seeing results. A Wilcoxon test on 10 sheets can reach p = 0.002, which survives Holm correction across 5 products.

**Randomization:** `02_make_print_sheets.py` writes `capture_plan.csv` with a recorded seed. Bare passes are fixed first and last. The order of the clean and 5 film passes is shuffled per sheet. Sheet order is shuffled across sessions, and the plate-making order follows the pass order.

### Procedure

The protocol is `docs/PROTOCOL.md`, updated to v3.0 with these changes:

1. **Every session:** lights off, gray card, calibration target bare × 2, then log °C and %RH.
2. **Plates (person B):** gloves. A new cast-acrylic plate (thickness measured), labelled `D{day}-{PRODUCT}-S{sheet}`. Tare it, dot 25 drops in a 5 × 5 grid to 14.5 mg (accept 13.1-16.0 mg), spread (30 s circles, 15 s left-right, 15 s up-down), re-weigh and record `applied_mg`. Dry 15 minutes or more under a box lid, and write the spread time. **No alcohol wipes.**
3. **Capture (person A):** follow `capture_plan.csv` row by row. Place the plate film-side up on each tile, inside the ticks, by the edges only, and take one photo per tile. With polarization: shoot all 12 tiles parallel, rotate the lens polarizer 90°, switch the exposure preset, and shoot all 12 crossed. Initial each row.
4. **Errors:** re-shoot immediately and log a deviation. Never delete a photo.
5. **End of session:** copy raw photos to `data/captures/raw/` and to 2 backups; run `04_rectify.py`; check `qc.csv`.

### Quality control (pre-registered; unchanged rules)

A photo is excluded only for: card missing, fewer than 2 markers, reprojection over 3 px, ring sharpness under 0.5 × the day's median, more than 2% clipped pixels, or a logged handling error. Lesion blur is **never** an exclusion reason, because blur is part of the effect. Calibration-target ΔE00 drift between sessions is reported; drift above the RC triggers a re-shoot of that session's bare passes.

### Reproducibility

For a second team to repeat it: protocol v3.0, `config.yaml` with seeds, the phantom list (ISIC IDs), plate log, capture log, environment log, deviation log, the commit hash of the code, software versions (`pip freeze`), and the raw photos (CC BY-NC, as derivatives of ISIC).

### Community survey (Tampa Bay, ages 13+)

The community arm asks what people actually wear and plan to do, so the bench result can be read against real habits. HOSA lists surveys as an accepted method and states: "It is the team's responsibility to obtain informed consent from any participants involved in their research. While formal IRB approval is not required for HOSA projects, competitors are expected to follow ethical research practices and document content appropriately." (Research Poster guidelines, September 2026.)

| Part | Plan |
| --- | --- |
| Target population | Tampa Bay residents aged 13 and older (Hillsborough, Pinellas, Pasco and nearby counties). Under-13s are excluded. |
| Sample | Convenience sample, reported as one. Target n = 150 (worst-case margin about ±8 percentage points at 95%); minimum to report n = 100 (about ±10). Teens and adults are both recruited. |
| Recruitment | A flyer with a QR code through the school HOSA chapter and classes (only if the school allows it), families, neighbours, faith and sports groups, and community events. The survey asks how each person got the link, so the sample can be described. |
| Consent, 18+ | The first page explains the study; choosing "I agree" is consent. |
| Permission, 13-17 | A parent or guardian says yes before the teen starts, and the teen agrees on the first page. The advisor picks the method: (A) **parent-first link**, where parents get the letter and pass the link on, or (B) school permission slips under school rules. The advisor keeps any slips; they are never linked to answers. |
| Anonymity | No names, emails, birthdays, photos, free-text boxes or medical records. County only, no ZIP code. Every question can be skipped. |
| Form settings | Google Forms: email collection off, "limit to 1 response" off (it requires sign-in), no file uploads, response receipts off. |
| Questions | 13 questions, about 3 minutes, no lesion images (appendix). Pretested with 5 people (2 teens, 3 adults) reading aloud; pretest answers are discarded and the form is locked before it opens. |
| Timing | Approvals Dec 4-7, build and pretest Dec 7-8, open Dec 9-27. School recruitment happens Dec 9-18, before winter break. |
| Data handling | Responses stay in the team's form account, visible to the team and advisor only. Raw answers never go in the public repository; only totals are shared. Raw exports are deleted after the ILC (May 2027). |
| Pre-registered exclusions | Only blank submissions and the "do not take part" or "under 13" choices. Everything else counts. |

### How data is shared (HOSA Methods item 4)

An open code folder with the bench data and survey totals (never individual survey answers), a one-page plain-language summary sent to the audited practices **for information**, a one-page results sheet for survey takers and the school, a chapter presentation, and the poster at regional, state and ILC.

## G. Quantitative analysis framework

One primary test decides the headline: per product, the sheet-level change in colour contrast versus the clean plate. A Wilcoxon signed-rank test (n = 10 sheets) with Holm correction across the 5 films. "Meaningful" means the median change is larger than the noise floor (RC) **and** its 95% confidence interval excludes 0.

### Measurements (per aligned photo, outline from the bare photos)

| Measure | Calculation | Why it matters |
| --- | --- | --- |
| C colour contrast (primary) | ΔE00(mean Lab of lesion core, mean Lab of skin ring); `sunshift/color.py` | Colour (C) is a dermoscopic ABCD criterion (Nachbar 1994). Lower contrast makes the spot blend into the skin |
| B border sharpness | mean L\* gradient (Sobel) across the outline band, L\* per mm | Border (B) criterion; scattering films soften edges |
| D structure detail | SD of (L\* minus 1 mm Gaussian blur) inside the lesion | Differential structures (D): network, dots, globules |
| K conspicuity | ΔE00(skin ring with film, skin ring with clean plate) | How visible the product is: answers "the doctor would wipe it off" |
| G glare | % of lesion-window pixels with L\* ≥ 95 | Separates surface shine from scattering |
| AI score | melanoma logit from the frozen classifier; flag at the threshold set on validation for 90% sensitivity | Level C proxy: does interpretation shift? |

### Noise floor

From the 2 bare passes of each lesion: within-lesion SD s\_w = √(Σd² / 2n), and the repeatability coefficient:

```latex
RC = 1.96 \sqrt{2}\, s_w \approx 2.77\, s_w
```

The same is calculated for the 2 clean passes (the plate's own noise). Bland-Altman plots for both (Bland & Altman 1986). Published perceptual thresholds (about 2.3 ΔE for CIE76, usually attributed to Mahy et al. 1994; full text not read) are context only, never the decision rule.

### Primary analysis

1. Per sheet s and film p: Δ\_sp = mean over the sheet's 12 lesions of (C\_film − mean C\_clean).
2. Wilcoxon signed-rank on the 10 values of Δ\_sp, two-sided, α = 0.05; Holm across the 5 films.
3. Effect: median Δ in ΔE00 units, with a 95% bootstrap CI (resampling sheets, 4,000 draws), plus % retention as secondary.
4. Assumption check: Wilcoxon assumes the differences are symmetric. Inspect a dot plot of the 10 values; if clearly skewed, report a sign test alongside it.

### Secondary and sensitivity analyses

- B, D and G: same sheet-level Wilcoxon, Holm within each measure.
- Conspicuity vs contrast loss: a scatter of 50 sheet × product points and Spearman ρ, **descriptive only** (points from the same sheet are not independent).
- Polarization (if run): per sheet, film effect crossed minus parallel; Wilcoxon.
- AI reader: sheet-level logit shift (film minus clean), Wilcoxon, Holm. Melanoma flags lost and gained, as counts.
- Sensitivity: a mixed model `C ~ product + (1|sheet) + (1|lesion)` (statsmodels); a paired t-test on sheet means; CIE76 instead of ΔE00; dropping QC-borderline photos. The conclusion should not depend on the choice of test.
- Exploratory: melanoma vs naevus; skin tone (ITA, recorded but limited range, see C9); time since spread.

### Guidance audit analysis

Per coded item (mentions makeup, nail polish, sunscreen, self-tanner, lotion, "bare skin", dermoscopy): count, %, and Wilson 95% CI. Inter-coder agreement is Cohen's κ per item; disagreements are resolved by discussion and logged.

### Community survey analysis

- Every question: count, %, and Wilson 95% CI, with its own n (skipped answers are left out of that question only).
- Q5 is check-all-that-apply: report the % of respondents choosing each product type.
- Teens vs adults (S1: leave sunscreen on vs any other answer; S2: 5+ days vs fewer): difference in % with a 95% CI and Fisher's exact test, Holm across the 2 tests. Everything else is descriptive.
- No group smaller than 10 is reported on its own. No weighting: the numbers describe respondents, not all of Tampa Bay.
- Person D runs the tallies; person C re-runs them from the exported sheet, and the numbers must match exactly (Dec 28).

### Data levels (never overwrite a lower level)

raw photos → `rectified/` + `qc.csv` → `warning_signs.csv` (one row per photo) → sheet-level table → `results_summary.md` → poster. Every poster number cites its file and row.

**Software:** Python 3.12, OpenCV 5.1.0, NumPy, SciPy, pandas, statsmodels, scikit-learn, PyTorch/timm (AI reader). Scripts `04`, `05`, `07b`, `06`, `07`, `09`. Freeze versions with `pip freeze > results/versions.txt`.

## H. AI/ML assessment

Classical computer vision answers the primary question; machine learning earns a place only as a blinded *reader*. Keep the melanoma classifier as the secondary measure, demote ClearCheck to exploratory, and add no deep learning beyond that.

| Tier | Component | Verdict | What it contributes | Go/no-go |
| --- | --- | --- | --- | --- |
| 1 | Classical CV: ArUco alignment, rectification, ΔE00, gradients, high-pass detail, glare | **Required** | All Level B evidence; interpretable; already self-tested | none |
| 2 | AI reader: EfficientNet-B0 and ResNet-50 trained on ISIC 2019 melanoma vs naevus; the 120 phantoms held out | **Keep (secondary)** | A reproducible Level C proxy without human subjects. Precedent: gentian-violet skin markings raised a CNN's melanoma scores and cut specificity from 84.1% to 45.8% (Winkler 2019) | Validation AUROC reported by **Dec 18** on Colab, else drop from the poster |
| 3 | ClearCheck: can one photo reveal that a film is changing lesion features? | **Exploratory** | A photo-quality flag, an idea with precedent (ImageQX, Jalaboi 2023; Jeong 2024) but untested for sunscreen | Poster space only if it beats the one-feature baseline under leave-one-sheet-out cross-validation |
| — | Deep learning beyond tier 2 | **No** | 1,080 photos from 120 lesions and 10 sheets cannot support it | — |

### Validity rules for tiers 2-3

1. **Baseline:** tier 2 compares each film with the clean plate and with bare prints, never with digital originals. Tier 3 must beat a logistic regression on the pre-specified white-cast index alone.
2. **Target:** tier 2 = melanoma logit. Tier 3 = "contrast fell beyond the clean plate by more than RC" (from Aim 1).
3. **Unit:** a photo is the observation; the **sheet** is the unit for cross-validation and confidence intervals.
4. **No duplicate or related images across partitions:** training splits are grouped by ISIC lesion with a pHash near-duplicate screen (`01`). The 120 phantoms are never trained on. ClearCheck is leave-one-sheet-out (**fixed Dec 3**; before, it grouped by lesion and leaked plate texture).
5. **Preprocessing fitted inside training folds only:** scaler and PCA live inside the sklearn pipeline; the threshold is chosen on training folds (Youden J).
6. **Metrics:** AUROC with a sheet-bootstrap CI; sensitivity and specificity at the fold threshold; for tier 2, logit shift and flags lost.
7. **Independent evaluation:** with 10 sheets there is no separate test set; say so. Leave-one-sheet-out is the honest maximum.
8. **Record:** seeds (`config.yaml`), `pip freeze`, model checkpoint hashes.
9. **Claims:** never "detects melanoma", never "clinically validated", and no generalization beyond printed phantoms with these 5 products.

**Self-test after the fix (synthetic data, not a result):** 24 spots on 6 sheets. White-cast baseline AUROC 0.800; 16-feature logistic regression 0.939. The pipeline works and the baseline is not trivial to beat.

**AI-assisted research use (log it for the GRR AI rule):** Claude was used for the literature checks, this design audit, code review and the CIEDE2000 implementation. No AI generates data or results.

## I. Verified literature register

Every entry below was opened on Dec 3, 2026: PubMed abstract (via NCBI E-utilities), Crossref metadata, or the page text itself. "Abstract" means the full text was **not** read, so cite only what the abstract says. **Bold** = recommended for the poster's 5-6 references.

### Peer-reviewed

| Source | Design | Finding used | Limits; relevance | Checked |
| --- | --- | --- | --- | --- |
| **Gyllencreutz JD, Boström KB, Terstappen K (2013).** Does it look like melanoma? *Br J Dermatol* 168(4):867-870. [doi:10.1111/bjd.12194](https://doi.org/10.1111/bjd.12194) | Pilot: 7 patients, 25 lesions, 38 dermoscopic images before, 1 week after, and 1-2 months after DHA self-tanner; 2 dermatologists | Facial lesions judged equivocal more often after DHA (42% vs 12%, P=0.021; 69% vs 19%, P=0.001); follicular pigmentation mimicking lentigo maligna; body naevi not significantly changed | Tiny n. Effect = **false alarms on the face**, not hiding. Reason self-tanner is excluded | Abstract |
| Laferté C, Oliel S, Pehr K (2026). Clinical use and safety of self-tanner (DHA): systematic review. *J Cutan Med Surg* 30(5):477-485. [doi:10.1177/12034754261418253](https://doi.org/10.1177/12034754261418253) | Systematic review, 16 studies | "DHA's role in altering the evaluation of melanocytic lesions with dermoscopy is minor" | Most studies low quality | Abstract |
| Black TA et al. (2026). Sunless tanners in dermatology. *J Drugs Dermatol* 25(1):30-35. [doi:10.36849/JDD.9360](https://doi.org/10.36849/JDD.9360) | Review of 37 Amazon best-seller products | All contain DHA; pigmentary changes "may complicate dermatologic assessments" | Product survey, not imaging | Abstract |
| Dodds M et al. (2018). Adult sunless tanners in the US. *JAMA Dermatol* 154(9):1066-1071. [doi:10.1001/jamadermatol.2018.2054](https://doi.org/10.1001/jamadermatol.2018.2054) | 2015 NHIS, n = 27,353 | 6.4% (SE 0.2%) of US adults reported sunless tanning | The "11.4% of women" figure is **not** in the abstract | Abstract |
| **Petersen B, Wulf HC (2014).** Application of sunscreen: theory and reality. *Photodermatol Photoimmunol Photomed* 30(2-3):96-101. [doi:10.1111/phpp.12099](https://doi.org/10.1111/phpp.12099) | Literature review | SPF tested at 2 mg/cm²; real use about 0.39-1.0 mg/cm² | Justifies the 1.0 mg/cm² dose (upper real-world) | Abstract |
| **Addae AJ, Choi H, Caram J, Weiss PS (2026).** Measuring sunscreen reflectance and white cast using an in vitro skin tone model. *ACS Appl Mater Interfaces* 18(38):52072-52079. [doi:10.1021/acsami.6c12471](https://doi.org/10.1021/acsami.6c12471) | Integrating-sphere spectroscopy; quartz skin constructs (Fitzpatrick II and V); 3 organic and 3 inorganic sunscreens | Reflectance up to 30% of UV; white cast twice as perceptible on the type V construct; formulation matters, not just filters | **Closest prior work.** It measures the film's colour on blank skin, not lesion features: this project measures what the film does to a lesion | Abstract |
| **Nachbar F et al. (1994).** The ABCD rule of dermatoscopy. *J Am Acad Dermatol* 30(4):551-559. [doi:10.1016/s0190-9622(94)70061-3](<https://doi.org/10.1016/s0190-9622(94)70061-3>) | Prospective, 172 melanocytic lesions | ABCD score accuracy 80.0% vs 64.4% naked eye | Defines the features C, B and D measured here | Abstract |
| Vestergaard ME et al. (2008). Dermoscopy vs naked eye: meta-analysis. *Br J Dermatol* 159(3):669-676. [doi:10.1111/j.1365-2133.2008.08713.x](https://doi.org/10.1111/j.1365-2133.2008.08713.x) | Meta-analysis, 9 clinical studies | Relative diagnostic odds ratio 15.6 (95% CI 2.9-83.7) | Why dermoscopic image quality matters | Abstract |
| Benvenuto-Andrade C et al. (2007). Polarized vs immersion contact dermoscopy. *Arch Dermatol* 143(3):329-338. [doi:10.1001/archderm.143.3.329](https://doi.org/10.1001/archderm.143.3.329) | 90 lesions, 3 modalities, 3 dermoscopists | Modalities "not equivalent, but complementary"; colour appearance differs | Justifies the parallel- vs cross-polarized factor | Abstract |
| **Winkler JK et al. (2019).** Surgical skin markings and CNN melanoma recognition. *JAMA Dermatol* 155(10):1135-1141. [doi:10.1001/jamadermatol.2019.1735](https://doi.org/10.1001/jamadermatol.2019.1735) | 130 lesions imaged with and without gentian-violet marks | Specificity 84.1% to 45.8% with marks; AUC 0.969 to 0.922 | Direct precedent for an AI reader shifted by something on the skin | Abstract |
| Katsch F, Rinner C, Tschandl P (2022). CNN robustness against dermatoscopic artefacts. *Dermatol Pract Concept* 12(3):e2022126. [doi:10.5826/dpc.1203a126](https://doi.org/10.5826/dpc.1203a126) | Superimposed artefacts on HAM10000 | Area under the precision-recall curve fell 0.011-0.045 | Artefacts affect models | Abstract |
| Jiang SW et al. (2022). Patient-submitted teledermatology images. *JAMA Dermatol* 158(10):1183-1186. [doi:10.1001/jamadermatol.2022.2815](https://doi.org/10.1001/jamadermatol.2022.2815) | 10 dermatologists, 3,600 evaluations (Duke) | 62.2% sufficient quality; 55.1% useful | Sunscreen not studied | Abstract |
| Jalaboi R et al. (2023). ImageQX. *Telemed J E Health* 29(9):1342-1348. [doi:10.1089/tmj.2022.0405](https://doi.org/10.1089/tmj.2022.0405) | CNN, 26,635 training photos | Image quality F1 0.73 vs inter-rater 0.77 | Precedent for ClearCheck | Abstract |
| Jeong HK et al. (2024). CNN image-quality assessment. *JID Innov* 4(4):100285. [doi:10.1016/j.xjidi.2024.100285](https://doi.org/10.1016/j.xjidi.2024.100285) | VGG16 | AUC 0.885 test, 0.864 / 0.902 external | Precedent for ClearCheck | Abstract |
| Daneshjou R et al. (2022). Disparities in dermatology AI. *Sci Adv* 8(32):eabq6147. [doi:10.1126/sciadv.abq6147](https://doi.org/10.1126/sciadv.abq6147) | DDI dataset | AI performs worse on dark skin tones | Skin-tone limitation | Abstract |
| Wen D et al. (2022). Public skin cancer image datasets: systematic review. *Lancet Digit Health* 4(1):e64-e74. [doi:10.1016/S2589-7500(21)00252-1](<https://doi.org/10.1016/S2589-7500(21)00252-1>) | 21 datasets, 106,950 images | Fitzpatrick type reported for 2.1% of images | Limits skin-tone claims | Abstract |
| **Tschandl P, Rosendahl C, Kittler H (2018).** The HAM10000 dataset. *Sci Data* 5:180161. [doi:10.1038/sdata.2018.161](https://doi.org/10.1038/sdata.2018.161) | Dataset | Source of ISIC images (attribution) | Also cite the other ISIC 2019 sources (Codella 2018, Combalia 2019) after checking them | Crossref |
| Sharma G, Wu W, Dalal EN (2005). CIEDE2000 implementation notes. *Color Res Appl* 30:21-30. [doi:10.1002/col.20070](https://doi.org/10.1002/col.20070) | Method | Formula and test data | Implementation matches 4 published pairs | Crossref + test |
| Mahy M, Van Eycken L, Oosterlinck A (1994). *Color Res Appl* 19:105-121. [doi:10.1111/j.1520-6378.1994.tb00070.x](https://doi.org/10.1111/j.1520-6378.1994.tb00070.x) | Method | Commonly cited for a CIE76 JND of about 2.3 | Full text not read: context only | Crossref |
| Bland JM, Altman DG (1986). *Lancet* 327:307-310. [doi:10.1016/s0140-6736(86)90837-8](<https://doi.org/10.1016/s0140-6736(86)90837-8>) | Method | Agreement and repeatability analysis | Basis for RC and Bland-Altman plots | Crossref |
| Pogue BW, Patterson MS (2006). Tissue-simulating phantoms review. *J Biomed Opt* 11:041102. [doi:10.1117/1.2335429](https://doi.org/10.1117/1.2335429) | Review | Context for why a phantom is a measurement model | Title only, not read | Title |

### Clinical guidance pages (text fetched Dec 3, 2026)

| Page | Makeup | Nail polish | Sunscreen | Self-tanner |
| --- | --- | --- | --- | --- |
| [Henry Ford (2023)](https://www.henryford.com/blog/2023/05/how-to-prep-for-a-full-body-skin-cancer-exam) | Don't wear (it "can hide" subtle face cancers) | Don't wear | **Allowed**: "nothing on your face but sunscreen" | **Allowed**: "That's fine" |
| [MD Anderson (reviewed Feb 27, 2017)](https://www.mdanderson.org/cancerwise/skin-cancer-screening--5-things-your-dermatologist-wants-you-to-know.h00-159142878.html) | Avoid | Avoid | Not named ("clean, bare skin") | Not named |
| [Cleveland Clinic](https://health.clevelandclinic.org/skin-cancer-screening-what-to-expect-during-a-full-body-skin-exam/) | Remove all | Remove | Not named | Not named |
| [Skin Cancer Foundation](https://www.skincancer.org/early-detection/annual-exams/) | Bring remover, remove | Remove | Not named | Not named |
| [MedlinePlus](https://medlineplus.gov/lab-tests/skin-cancer-screening/) | Don't wear | Don't wear | Not named | Not named |
| [American Cancer Society](https://www.cancer.org/cancer/latest-news/what-to-expect-during-a-skin-cancer-exam.html) | Skip | Remove | Not named | Not named |

### Local data

[NCI/CDC State Cancer Profiles](https://statecancerprofiles.cancer.gov/incidencerates/index.php?stateFIPS=12&areatype=county&cancer=053&race=00&sex=0&age=001&stage=999&year=0&type=incd&sortVariableName=rate&sortOrder=default&output=1), melanoma, 2019-2023, age-adjusted per 100,000: Hillsborough 26.7 (25.6-27.9), trend **rising** +2.1%/yr (1.5-2.8); Pinellas 29.6 (falling); Pasco 33.9; Manatee 37.5; Sarasota 37.7; Florida 26.8; US 23.8. Fetched Dec 3, 2026.

**Gaps (searched, no direct study found):** no study found on sunscreen or makeup altering dermoscopic lesion features. PubMed search "(sunscreen OR cosmetic\* OR makeup OR foundation) AND (dermoscop\* OR dermatoscop\*)": 878 hits, none of the first 8 relevant. A full screen of the hits is a Dec 4-8 task for person D. "Novel" is a claim to test, not to assume.

## J. Materials and cost

The experiment needs roughly $150-250 of new items if the team already owns a phone, a ring light and a printer. **Every price below is a rough estimate, not checked against a store.** Person B records actual prices in the purchase log.

| Item | Why | Essential? | Substitute | Where (Tampa) | Est. cost |
| --- | --- | --- | --- | --- | --- |
| Phone with a manual camera mode (RAW if possible) | Locked exposure, white balance and focus | Essential | Any phone plus a free manual camera app | Owned | $0 |
| Copy stand or overhead phone mount | Fixed 12 cm height and angle | Essential | Tripod with a horizontal arm, or a box stand | Amazon, Target, Walmart | $20-40 |
| Ring light with diffuser, fixed power | Even, repeatable light | Essential | Desk LED with a paper diffuser, fixed position | Owned or Target | $0-35 |
| Milligram scale (0.001 g) with check weight | 14.5 mg ± 10% per plate | Essential | none (a 0.01 g scale is too coarse) | Amazon | $20-35 |
| Clear **cast** acrylic squares, 1.5 in, 1.5 mm thick or less, about 70 | Film substrate, single use | Essential | Laser-cut from a cast acrylic sheet at a makerspace | Amazon, local plastics supplier | $15-30 |
| Calipers (digital) | Record plate thickness | Essential | Borrow from the school lab | Harbor Freight, school | $0-20 |
| 5 products: plain fragrance-free lotion (no SPF), clear chemical SPF lotion, white zinc oxide SPF, tinted mineral SPF, liquid foundation (one mid shade) | The 5 film conditions | Essential | Any product in the same category; record brand, lot, shade, actives | Publix, CVS, Walgreens, Target | $50-90 |
| 18% gray card | Exposure and white-balance check | Essential | Printed gray patch (less reliable) | Amazon, camera stores | $8-15 |
| Nitrile gloves, finger cots, toothpicks, lint-free cloths, box lids | Clean application and drying | Essential | — | Pharmacy | $15 |
| Thermometer-hygrometer | Logged covariates | Essential | Phone weather (worse) | Amazon, Walmart | $10-15 |
| Matte paper prints, 600 dpi, one batch (11 phantom sheets + calibration + cards) | Phantoms | Essential | School printer, or a print shop with a proof check | School, UPS Store, FedEx Office | $0-20 |
| Black cloth, painter's tape, bubble level | Background and guides | Essential | — | Any hardware store | $10 |
| Linear polarizer film sheet + clip-on rotatable lens polarizer | Cross-polarized state (H5) | Optional (pilot-gated) | Drop H5 | Amazon | $15-35 |
| Google Colab (free GPU) | Train the AI reader | Optional (tier 2) | Drop tier 2 | Online | $0 |
| 48 × 36 in matte poster print | Required at ILC | Essential (later) | School print office | School, FedEx Office | check quote |
| Google Forms (no sign-in, email collection off) | Community survey | Essential (survey) | Microsoft Forms | Online | $0 |
| Flyers with a QR code; parent letters (and slips, if the school uses them) | Recruitment and parent permission | Essential (survey) | Digital only | School printer | $0-10 |

**Product rule:** buy at one Tampa store in one trip. Pick the product with the most shelf facings in each category and log facings, SPF, filter type, price and photos of the active-ingredient panel. This is a 30-minute selection log, not the old multi-store audit.

**Local academic support (not established; do not claim it):** USF Health dermatology and Moffitt Cancer Center are plausible places to ask for a 15-minute methods review by email. Any reply goes in Acknowledgements only with permission.

## K. Shortened schedule

The bench work finishes before Christmas: photos by Dec 21 and analysis frozen Dec 23. The community survey runs Dec 9-27, with school recruitment before winter break. The PDF is uploaded Jan 8. That is 5 weeks, with about 4 of them working weeks. Owners: **A** photo, **B** product lab and verification, **C** data and ML, **D** health, community and literature. School and holiday dates are assumptions; the advisor confirms the deadline.

&#91;embedded content: SunShift v3 schedule · Dec 4, 2026 to Jan 22, 2027\]

The week of Dec 24-Jan 3 carries only desk work and the last survey days, which need only a shared link, so holiday travel cannot stall data collection.

| Dates | Task | Owner | Hours | Depends on | Output | Done when |
| --- | --- | --- | --- | --- | --- | --- |
| Dec 4-5 | Team vote on v3 and the 5 decisions; word the research question | All | 1.5 | this doc | decision log | 4 votes recorded |
| Dec 4-7 | Advisor approvals and deadline check | D | 1 | vote | written reply | email on file |
| Dec 4-8 | Survey: advisor and school approval, parent letter, build the form, pretest with 5 people | D (+ B) | 4 | vote | approved form, letter, flyer with QR | pretest done, form locked |
| Dec 5-6 | Buy materials; one-store product selection log | B | 3 | vote | products, plates, scale | purchase log complete |
| Dec 5-8 | ISIC phantom selection (Colab), print sheets, size check | C, A | 4 | — | 11 sheets + calibration | 30.0 ± 0.3 mm on 3 tiles |
| Dec 7-10 | Code v3 (see O) + self-test | C | 6 | — | passing `99_synthetic_e2e.py` | self-test passes |
| Dec 8-18 | Guidance audit: frame, saved copies, 2 coders, κ | D (+ B coding) | 8 | approval | coding sheet | all rows double-coded |
| Dec 9-27 | Community survey open: school HOSA chapter and classes (before break), families, community groups and events | D lead, all recruit | 6 | approval | responses | closes Dec 27 (target n = 150) |
| Dec 9-18 | AI reader training on Colab | C | 5 (mostly waiting) | phantom split | checkpoints + validation AUROC | go/no-go Dec 18 |
| Dec 12 | Pilot: sheet SP, all conditions, frosted control, polarizer check | A, B | 4 | prints, code | pilot photos | QC passes |
| Dec 13 | Pilot analysis, power re-run, protocol v3.0 frozen, pre-registration emailed | C, all | 3 | pilot | timestamped email | advisor has it |
| Dec 16 | Main session M1 (sheets 1-3) | A, B | 3 | freeze | photos + logs | QC clean |
| Dec 19 | Main session M2 (sheets 4-7) | A, B | 4 | M1 | photos + logs | QC clean |
| Dec 20 | Main session M3 (sheets 8-10) | A, B | 3 | M2 | photos + logs | QC clean |
| Dec 21 | Make-up session (re-shoots only) | A, B | 2 | QC | complete dataset | 0 missing passes |
| Dec 21-23 | Full analysis; independent re-run on a second computer | C, B | 6 | data | `results_summary.md` | numbers match exactly |
| Dec 28 | Survey analysis: tallies, Wilson CIs, teens vs adults | D (C re-runs) | 3 | survey closed | survey\_summary.md | re-run numbers match |
| Dec 22-30 | Poster text + 5 figures | All (C figures) | 10 | results | poster v1 | word counts met |
| Dec 24-27 | ClearCheck (optional) | C | 3 | results | `clearcheck_summary.md` | beats baseline, or dropped |
| Dec 31-Jan 2 | Scientific audit: rubric checklist, claim trace, proofreading | B, D | 4 | poster v1 | poster v2 | every number traced |
| Jan 4-6 | Advisor review | D | 1 | v2 | comments | resolved |
| Jan 8 | Upload the single PDF | D | 0.5 | final | upload receipt | screenshot saved |
| Jan 9-22 | 6 timed rehearsals, judge Q&A drills | All | 6 | poster | recorded run-throughs | under 5:00, all 4 speak |

## L. Official HOSA 2026-27 rubric audit

Source: *Research Poster ILC Guidelines (September 2026)*, 10 pages (local copy `Downloads\Research-Poster-26-27.pdf`). The rubric is Round One 95 points (pre-judged PDF) plus Round Two 70 points (5-minute talk), 165 total. Team of 2-4 (ours: 4). The research must be done Jul 1, 2026 to May 15, 2027. The ILC upload is one PDF by May 15 at midnight EST. Missing the ILC display time costs 15 points. Ties are broken by the highest-value sections. No score is predicted here: this is a compliance audit, not a judging forecast.

### Round One: poster (95)

| Criterion (pts) | HOSA requires | v3 status | Gap and correction | Impact |
| --- | --- | --- | --- | --- |
| A1 Research question (10) | Health-related, specific, deep understanding of a **local** issue, thoroughly developed | Specific and measurable (E); local hook verified (Hillsborough +2.1%/yr; Tampa guidance audit; Tampa Bay community survey, ages 13+) | Do not overstate locality: the bench study is general; the survey, the audit and the product choice are local. Team rewrites the question in its own words | High |
| B1 Title (5, all-or-nothing) | Title + every name, Division (SS), Chapter #, School, Chartered Association (Florida HOSA); 100 words max | Not yet written | Missing any one item = 0. Checklist in M | High (easy) |
| B2 References (5, all-or-nothing) | At least 1; APA preferred; about 100 words suggested | 5-6 bold entries in I | APA 7, about 100 words; register in the handout | Low risk |
| B3 Acknowledgements (5, all-or-nothing) | At least one person or organization | Advisor; ISIC archive | Add any reviewer only with permission | Low risk |
| B4 Abstract (10) | Purpose, problem, design, objectives, significant findings, interpretation; 250 words suggested | Needs real results | Draft the frame now, fill numbers Dec 23; must contain the primary effect + CI + p | High |
| B5 Method (10) | All 5: (1) target population, (2) how data were collected, (3) how analyzed, (4) **how shared**, (5) errors and biases; 200 words suggested | All 5 designed (F, G); the population covers the phantom images, the survey respondents and the audited practices | 4 of 5 drops it to 6 points. Use 5 labelled sub-bullets matching the rubric words | High |
| B6 Results (10) | Qualitative + quantitative, analysis shown, why results matter, charts | Pending data | One sentence per figure: what + number + why it matters | High |
| B7 Conclusions (10) | Justify the question, relevance to the community and world, **why conclusive**; out-of-scope conclusions score 0 | Scope guard written (D); the survey supplies the community relevance | "Conclusive" = beyond the RC + Holm-corrected + robust in sensitivity analyses. Never claim clinical harm | High |
| B8 Images (10) | **2-5** images (graphs, tables, illustrations, photos, logos); 0-1 or more than 5 = **0** | 5 planned (M) | Count logos and tables. No sixth item. Italic captions of 18 pt or more | **Critical** |
| C1 Artistic design (10) | Vibrant, balanced, "wow" | Not started | Light background, one accent colour, the before/after strip as the hero | Medium |
| C2 Appearance and organization (10) | Neat, error-free, logical flow, readable at 3 ft, digital | Not started | Tips (not required): title 65 pt or more, headings 48 pt or more, text 24 pt or more (36-42 suggested); left-justified, third person, active voice; 2 proofreaders | Medium |

### Round Two: presentation (70)

| Criterion (pts) | Requires | Plan |
| --- | --- | --- |
| Elevator pitch (15) | Enthusiastic, sets up why it matters | Open with the gap: "Every skin-check guide we read says remove makeup. Only one mentions sunscreen, and it says keep it on." |
| Presentation of research (15) | Organized; question, methods, results, implications; speak without notes | Each member owns one part and can answer N without notes |
| Connection to poster (15) | Complements, does not duplicate; points at figures | Talk tells the story behind each figure; do not read text |
| Voice (5), stage presence (5), diction (5) | Variation, poise, no fillers | 6 timed rehearsals, recorded |
| Team participation (5) | All four speak, roughly equal parts | About 75 s each: A setup, B products, C results, D community survey and guidance audit |
| Poster size (5) | 48 × 36 in, landscape | Set the canvas to 48 × 36 in from day 1 |

**Also:** business attire or the HOSA uniform earns bonus points (all members). Bring photo ID. Notecards are allowed (electronic ones are not shown to judges). At ILC, each team has 5 minutes to pin up its poster (4 push pins provided). SLC upload rules and dates come from the advisor; the ILC upload is separate.

## M. Final poster architecture

The poster is 48 × 36 in landscape with three columns, read top-left to bottom-right. It has exactly 5 images and no logos. The story in one line: *guidance says remove makeup but not sunscreen → Tampa Bay residents told us what they wear → we measured what each does to a melanoma's look → here is the change and how noticeable it is → ask before a dermoscopy exam.*

### Layout

| Zone | Content | Words (HOSA suggested max) |
| --- | --- | --- |
| Top banner | Title; names; Division: Secondary; Chapter #; School; Florida HOSA | ≤ 100 (title rule) |
| Left column | Abstract; Research question box; Background (2 bullets: Hillsborough +2.1%/yr; guidance gap); Community survey box (who answered: n, age groups, how recruited) | Abstract ≤ 250 |
| Middle column | Methods as 5 labelled bullets (population, collection, analysis, sharing, errors and biases); Figure 1; Figure 2 | Methods ≤ 200 |
| Right column | Results; Figures 3-5; Conclusions; References; Acknowledgements | Results ≤ 200; Conclusions ≤ 200; References about 100 |

### The 5 images (no more, logos included)

1. **Setup illustration:** phone, ring light, print tile, plate with film; label the film-to-print gap. *Caption: how each photo was taken.*
2. **Hero before/after strip:** one melanoma under bare, clean, lotion, chemical, mineral, tinted and foundation, with ΔE00 contrast printed under each. Built as one image.
3. **Main result:** dot plot of sheet-level contrast change (ΔE00) per product; the 10 sheet dots, median, 95% CI, and a shaded RC noise band.
4. **Noticeability vs effect:** conspicuity (x) vs contrast loss (y), one colour per product, with quadrant lines at the RC. The top-left quadrant reads "changes the lesion but hard to see".
5. **Tampa community gap:** one chart with two groups of horizontal bars on the same % axis, each with Wilson CIs and n. Survey: wears sunscreen 5+ days a week; uses tinted or SPF makeup; would leave sunscreen on for a skin check; was told what to remove. Practices: mention makeup; mention sunscreen. Built as one image.

The AI-reader result goes in Results as one sentence with numbers, not a sixth image.

### Title checklist (B1 is all-or-nothing)

- [ ] Title
- [ ] All 4 competitor names
- [ ] HOSA Division (Secondary)
- [ ] Chapter number
- [ ] School name
- [ ] Chartered Association (Florida HOSA)

### Writing rules

Third person and active voice ("The team measured..."). Bullets over sentences. Bold for emphasis; no underline, no ALL CAPS. Left-justified. Italic captions of 18 pt or more. No dark background. Every number on the poster matches `results_summary.md`. Wording to use: "lowered colour contrast in our image model", not "hides melanoma"; never "skip sunscreen". Survey numbers always carry their n and say "of respondents", never "of Tampa residents".

### Handout and QR (optional)

A one-page handout with the full source register and the data link. HOSA gives no points for links a judge cannot open, so nothing needed for scoring may live only behind a QR code.

## N. Judge challenge simulation

Every member must answer each question in 20 seconds without notes. Brackets mark numbers to fill from the results.

| # | Judge asks | Defensible answer |
| --- | --- | --- |
| 1 | "Wouldn't the dermatologist just see the sunscreen and wipe it off?" | "Maybe, if it's visible. That's why we measured noticeability separately. \[Product X\] changed contrast by \[n\] units while barely changing the look of the surrounding skin. That's the case a quick look could miss. We don't claim anyone missed a melanoma." |
| 2 | "Printed photos under plastic aren't skin." | "Correct. It's a measurement model, like a crash-test dummy. It isolates the film's optical effect with everything else held constant. It can't tell you about absorption or skin texture, and we say so." |
| 3 | "Did doctors really disagree?" | "We checked. No source we opened disagreed on makeup. The gap is sunscreen: one major health system says keep it on, and most guidance never mentions it. Our Tampa audit found \[x of n\] practices mention sunscreen." |
| 4 | "Why not test self-tanner? That's the interesting one." | "It only develops by reacting with real skin, so plastic can't model it. And the 2013 Swedish study found it made facial spots look *more* suspicious, not hidden. A 2026 review calls the effect minor." |
| 5 | "How do you know the change isn't just camera noise?" | "Every lesion was shot bare twice. The difference between those shots sets our noise floor, RC = \[ \]. A change only counts if it's bigger than that and survives correction for testing 5 products." |
| 6 | "Why is n = 10 and not 120?" | "Lesions on one sheet share the same plates, so they aren't independent. Treating 120 lesions as independent gave about 48% false positives in our simulation. Ten freshly made sheets is the honest n." |
| 7 | "What is ΔE00?" | "A standard number for how different two colours look to a person. Zero means identical; we used the CIEDE2000 formula and checked our code against published test values." |
| 8 | "Isn't 1.0 mg/cm² arbitrary?" | "Studies of real use find people apply about 0.39 to 1.0 mg/cm² (Petersen & Wulf 2014). We used the top of that range and kept it equal for every product, so differences come from the formula." |
| 9 | "Your AI result: does it mean apps miss melanoma?" | "No. It's a reproducible reader showing the film shifts an AI's score by \[n\]. Earlier work found surgical-marker ink on the skin pushed a market-approved AI toward false melanoma calls (Winkler 2019). It's a warning sign for AI, not a clinical finding." |
| 10 | "Is this new?" | "The closest work (UCLA, 2026) measured sunscreen white cast on blank skin models. We found no study measuring what sunscreen does to lesion features in dermoscopy images. Our search is in the register." |
| 11 | "Most archive images are light skin. Does it hold for darker skin?" | "We can't say. Fewer than 3% of public images record skin type (Wen 2022). The UCLA study found white cast twice as visible on darker skin, so testing darker skin is our top next step." |
| 12 | "So should people stop wearing sunscreen?" | "No. Wear it every day. Our result is about the exam: ask whether to wash it off before a dermoscopy check." |
| 13 | "Why polarized light?" | "Most modern dermatoscopes use polarized light, which cuts surface shine. Comparing both tells us whether the effect is shine, which a dermatoscope removes, or scattering and pigment, which it doesn't." (Only if H5 ran.) |
| 14 | "What would you do next?" | "Test on real skin with a dermatologist and proper approval, include darker skin tones, and test whether a standard wipe removes the effect." |
| 15 | "Is your survey representative of Tampa?" | "No, and we say so. It's a convenience sample of \[n\] people reached through our school and community. Every number carries its n and a 95% interval, and we show who answered by age group and how they got the link." |
| 16 | "How did you protect the teens who took it?" | "It was anonymous: no names, emails or photos, and every question could be skipped. Teens took it only after a parent said yes, using the method our advisor approved, and no one under 13 took part. HOSA requires informed consent, and we kept any permission records apart from the answers." |
| 17 | "What does the survey add to the lab result?" | "The lab shows what a product does to the image. The survey shows how often people in our community actually wear those products, and what they plan to do before a skin check: \[x\]% of respondents said they would leave sunscreen on." |
| 18 | "Why not show people the mole photos and ask what they see?" | "People without training can't read close-up mole images, and showing possible melanoma images to teens isn't appropriate. The AI reader handles interpretation; the survey asks about habits and plans." |

## O. Final readiness assessment

The project is not ready to start main data collection. Six blockers must clear by Dec 13; none needs more than a day.

### Must be done before the first main photo

- [ ] Team vote on v3 and the 5 decisions at the top (Dec 5)
- [ ] Advisor approval in writing: bench study at home or school, guidance audit (+ optional phone script), the community survey with its parent-permission method and any school or district survey rules, AI-use disclosure (Dec 7); survey pretested and locked (Dec 8)
- [ ] Advisor confirms the regional upload date, FL HOSA SLC rules, and the GRR rules on AI and data collection (Dec 7)
- [ ] Code updated to v3 and the self-test passes: products include foundation, dose 1.0 only, ΔE00 in `07b`, conspicuity K and glare G, polarization column, capture plan regenerated (person C, Dec 10)
- [ ] Pilot passed: frosted positive control detected; RC measured; clean plate under crossed polarizers within RC (or polarization dropped); `08_power.py` re-run (Dec 13)
- [ ] Pre-registration emailed to the advisor with a timestamp: primary outcome, test, exclusions, n (Dec 13)

### Risks and fallbacks

| Risk | Likelihood | Fallback |
| --- | --- | --- |
| Advisor reply is slow | Medium | The bench study needs no human-subject approval; start the purchases, and hold only the survey and the phone script |
| Upload deadline earlier than Jan 9 | Medium | Compress K's poster week; data is complete by Dec 21 either way |
| Polarized pilot fails (fringes) | Medium | Drop H5; single lighting state, 1,080 photos |
| AI reader not trained by Dec 18 | Medium | Drop tier 2 from the poster; mention it as future work |
| Pilot noise too high (power < 80%) | Low-medium | Add sheets before main capture; fix lighting or focus first |
| No product effect beyond RC | Possible | A valid result: "sunscreen is optically neutral in this model". Report it with the same honesty; the guidance-gap story still holds |
| Winter break availability | High | All capture done by Dec 21; analysis by C needs no lab |
| ISIC download size (9.8 GB) | Low | Colab only; phantoms need just 132 images |
| Fewer than 150 survey responses | Medium | Close on Dec 27 anyway and report the real n with its wider intervals; never extend the survey after looking at results |
| School says no to surveying students, or permission is slow | Medium | Recruit teens through parents outside school (parent-first link); adults still count; report teen numbers only if n is 10 or more |

### Unresolved and not claimable until verified

The "11.4% of women" sunless-tanning figure; the StatPearls wording; "Young 2021 6.5-22%"; that no prior study exists (finish the 878-hit screen); the full texts of Mahy 1994 and Pogue 2006; the Codella 2018 and Combalia 2019 dataset citations; whether the school or district requires its own approval for a student survey.

## Appendix: templates

These are the column sets for the workbook (`make_workbook.py`) and the CSV logs. Raw sheets are append-only; corrections go in the deviation log, never over a value.

### ID system

| Thing | Format | Example |
| --- | --- | --- |
| Sheet | `S01`-`S10`, pilot `SP` | `S04` |
| Lesion tile | `T000`-`T119` (sheet = index ÷ 12) | `T043` = S04 |
| Product code | `BARE`, `CLEAN`, `LOT`, `CHEM`, `MIN`, `TINT`, `FDN`, pilot `FROST` | `MIN` |
| Plate | `D{day}-{product}-S{sheet}` | `D2-MIN-S04` |
| Lighting | `P` parallel, `X` crossed, `U` unpolarized (if H5 dropped) | `X` |
| Photo | phone filename, never renamed + capture-log row | `IMG_4412.dng` |

### Plate log (person B)

```csv
plate_id,day,sheet,product,brand,lot,shade,plate_thickness_mm,tare_mg,plate_plus_film_mg,applied_mg,mg_per_cm2,spread_start_hhmm,spreader_initials,notes
D2-MIN-S04,2,S04,MIN,,,,1.50,,,14.6,1.006,14:05,B,
```

### Image acquisition log (person A)

```csv
seq,file,session,sheet,tile,plate_id,product,lighting,pass_rep,minutes_since_spread,shooter_initials,reshoot_of,deviation_id
1,IMG_4412.dng,M2,S04,T043,D2-MIN-S04,MIN,P,1,22,A,,
```

### Environment and session log

```csv
session,date,time,room_C,room_RH_pct,light_power_setting,iso,shutter,wb_K,graycard_file,calib_file_1,calib_file_2
M2,2026-12-19,14:00,22.5,48,70%,100,1/100,5000,IMG_4401.dng,IMG_4402.dng,IMG_4403.dng
```

### Sheet-level analysis table (auto-generated, person C)

```csv
sheet,product,lighting,n_lesions,dC_dE00,dB_Lstar_per_mm,dD,K_dE00,G_pct,ai_logit_shift,mel_flags_lost
S04,MIN,P,12,,,,,,,
```

### Guidance audit coding sheet (person D + a second coder)

```csv
practice_code,county,source_type,url_saved_as,date_checked,coder,has_prep_page,mentions_makeup,mentions_nail_polish,mentions_sunscreen,sunscreen_direction,mentions_self_tanner,mentions_lotion,mentions_bare_skin,mentions_dermoscopy,verbatim_quote
P07,Hillsborough,website,P07_2026-12-09.pdf,2026-12-09,D,yes,yes,yes,no,,no,no,yes,no,"..."
```

Coding rules: yes only if the word or an obvious synonym appears. `sunscreen_direction` = remove / allowed / unclear. Practice names live only in a private key file, never on the poster. Search frame: the first 30 dermatology practices with a website in a defined Google Maps search per county (Hillsborough, Pinellas, Pasco) on one date, plus academic centres; log the search string and date.

### Deviation log

```csv
deviation_id,date,who,what_happened,affected_files,action_taken,approved_by
DV01,2026-12-19,A,film touched on T043,IMG_4412,reshot as IMG_4413,C
```

### Results verification checklist (person B, Dec 23)

- [ ] Re-run `04`, `07b`, `07`, `09` on a second computer from raw photos; numbers match `results_summary.md` exactly
- [ ] Every poster number traced to a file and row
- [ ] Exclusions match the pre-registered rules; the count of excluded photos is reported per product
- [ ] Holm correction applied to the right families
- [ ] Figures regenerated from code, not edited by hand

### Community survey (v3, ages 13+; also in `docs/SURVEY.md`)

**First page (everyone):** "We are high-school HOSA students in Tampa Bay studying sunscreen, makeup and skin checks. This survey takes about 3 minutes. It is voluntary and anonymous: we do not ask for your name, email, photos or medical records. You may skip any question or stop at any time. We share results only as totals. You must be 13 or older. If you are 13 to 17, a parent or guardian must say yes before you start."

**Q0 (required):** I am 18 or older and agree to take part / I am 13 to 17, my parent or guardian said yes, and I agree to take part / I do not want to take part (ends) / I am under 13 (ends)

1. Your age group: 13-17 / 18-29 / 30-49 / 50-64 / 65 or older
2. Where do you live? Hillsborough / Pinellas / Pasco / another Florida county / outside Florida / prefer not to say
3. How did you get this survey? School or HOSA / family or friend / community group or event / other
4. In a typical summer week, on how many days do you put sunscreen on your face or body? 0 / 1-2 / 3-4 / 5-6 / 7
5. Which of these do you use? (check all that apply) Regular sunscreen lotion or spray / mineral sunscreen (zinc or titanium) / tinted sunscreen / moisturizer or makeup with SPF / foundation or concealer / none of these / not sure
6. Have you ever had a skin check by a doctor, dermatologist or nurse? Yes, in the past year / yes, more than a year ago / no / not sure
7. Imagine you have a skin check tomorrow. What would you do with sunscreen on the skin being checked? Leave it on / wash it off / ask the office first / not sure
8. Same question for makeup or tinted products: Leave it on / wash it off / ask the office first / not sure / I don't wear these
9. Has a doctor's office ever told you what to remove before a skin check? Yes, and sunscreen was mentioned / yes, but sunscreen was not mentioned / no / don't remember / I've never had a skin check
10. Have you ever photographed a spot on your skin to show a doctor, use in a telehealth visit, or check with an app? Doctor or telehealth / app / both / no
11. If yes: did you remove sunscreen or makeup before taking the photo? Yes / no / wasn't wearing any / don't remember
12. How much would you trust a phone app's answer about a mole? Not at all / a little / somewhat / a lot / I would not use one
13. Before today, had you heard of a dermatoscope (the lighted magnifier doctors use to look at moles)? Yes / no / not sure

**Last page:** "Thank you! Wear sunscreen every day. Before a skin check, ask the office whether to remove sunscreen or makeup. This survey is not medical advice: see a doctor about any spot that is new, changing, or looks different from your other spots."

**Parent or guardian letter (13-17):** "Your teen is invited to take a 3-minute anonymous online survey for a high-school HOSA research project on sunscreen, makeup and skin checks. It asks about sunscreen habits and what people do before a skin check. It does not ask for names, photos or medical records, shows no medical images, and every question can be skipped. Results are shared only as totals. Taking part is voluntary and has no effect on grades. If you agree, please share the link with your teen (or sign and return the slip, if the school uses slips). Questions: \[advisor name and school contact\]."

**Survey tally columns (workbook `Survey_Tally`; the example row is made up, delete it before real entries):**

```csv
response_id,date,consent_group,age_group,county,channel,sunscreen_days,products_used,ever_skin_check,plan_sunscreen,plan_makeup,told_what_to_remove,spot_photo,removed_before_photo,app_trust,heard_dermatoscope
R001,2026-12-10,13-17_parent_yes,13-17,Hillsborough,school,3-4,regular;tinted,no,not_sure,wash_off,never_checked,no,,a_little,no
```
