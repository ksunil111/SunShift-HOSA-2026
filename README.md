# SunShift v3: HOSA Research Poster 2026-27

Does sunscreen change how a skin spot's melanoma warning signs (colour, border, pattern) look in close-up photos, and what do people in Tampa Bay actually wear to a skin check? Four parts:

1. **Community survey:** an anonymous survey of Tampa Bay residents aged 13+ about sunscreen habits and skin-check plans (`4_Code/docs/SURVEY.md`).
2. **Guidance audit:** what Tampa Bay dermatology practices tell patients to remove before a skin exam.
3. **Bench study (primary):** printed, public ISIC dermoscopy images photographed through weighed sunscreen and makeup films on clear plastic plates. No human skin is photographed.
4. **AI reader (secondary):** a melanoma classifier scores every photo.

**Download everything:** [SunShift_v3_package.zip](https://github.com/ksunil111/SunShift-HOSA-2026/releases/latest/download/SunShift_v3_package.zip)

**Live plan (always the newest version):** https://claude.ai/artifact/We8LLes4KhiGGbTFw2QEcB

| Folder | What is in it |
|---|---|
| `1_Blueprint/` | The v3 research audit and plan: PDF to read, Markdown to copy from. Sections A-O cover the corrections, final research question, experimental design, analysis, AI/ML, sources, materials, schedule, HOSA rubric audit, poster layout, judge questions, readiness checklist and templates. |
| `2_HOSA_Guidelines/` | Official Research Poster ILC Guidelines (September 2026), with both rubrics. |
| `3_Team_Docs/` | "SunShift: What We Changed" (Dec 3, 2026), the rewrite that v3 responds to. |
| `4_Code/` | Analysis code. Start with `4_Code/README.md`. The bench protocol is `4_Code/docs/PROTOCOL.md` (its v3 changes are listed in Blueprint section F). The community survey, parent letter and tally plan are in `4_Code/docs/SURVEY.md`. |

## Run the code (Python 3.12)

```
cd 4_Code
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m sunshift.color
python scripts/99_synthetic_e2e.py
```

`sunshift.color` checks the CIEDE2000 colour-difference code against published test values. `99_synthetic_e2e.py` runs the whole pipeline on synthetic data. Neither produces study results.

## Status (Dec 3, 2026)

Plan only: no experiment has been run, the survey has not opened, and no results exist yet. The team votes on the v3 changes by Dec 5. Raw survey answers will never be posted here; only totals.

Nothing here is medical advice. ISIC archive images (not included) are licensed CC BY-NC 4.0.
