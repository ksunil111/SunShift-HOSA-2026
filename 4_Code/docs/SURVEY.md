# SunShift community survey (v3, ages 13+)

Part of the SunShift v3 plan (blueprint sections D-G and the appendix). It asks Tampa Bay residents aged 13 and older what they wear on their skin and what they plan to do before a skin check. It shows no medical images and collects no names, emails, photos or medical records.

HOSA Research Poster guidelines (September 2026): "It is the team's responsibility to obtain informed consent from any participants involved in their research. While formal IRB approval is not required for HOSA projects, competitors are expected to follow ethical research practices and document content appropriately."

## Before the survey opens (Dec 4-8)

1. The advisor approves the survey and picks the parent-permission method for ages 13-17:
   - **A. Parent-first link:** parents get the letter below and pass the link to their teen.
   - **B. School slips:** signed permission slips under school rules; the link goes only to students with a slip. The advisor keeps the slips. They are never linked to answers.
2. The advisor checks whether the school or district needs its own approval for a student survey. If it does and approval is not ready in time, use method A outside school.
3. Build the form in Google Forms with these settings:
   - Collect email addresses: **off**
   - Limit to 1 response: **off** (it requires sign-in)
   - No file-upload or free-text questions
   - Response receipts: **off**
   - Only Q0 is required; every other question can be skipped
   - Q0 answers "I do not want to take part" and "I am under 13" go straight to the end
4. Pretest with 5 people (2 teens, 3 adults) reading the questions aloud. Fix anything confusing, discard the pretest answers, and lock the form.

The survey is open from Dec 9 to Dec 27. Recruit through school (if allowed) from Dec 9 to 18, before winter break. Recruit through families, neighbours, faith and sports groups, and community events until Dec 27.

## First page (everyone)

"We are high-school HOSA students in Tampa Bay studying sunscreen, makeup and skin checks. This survey takes about 3 minutes. It is voluntary and anonymous: we do not ask for your name, email, photos or medical records. You may skip any question or stop at any time. We share results only as totals. You must be 13 or older. If you are 13 to 17, a parent or guardian must say yes before you start."

**Q0 (required):**
- I am 18 or older and agree to take part
- I am 13 to 17, my parent or guardian said yes, and I agree to take part
- I do not want to take part (ends the survey)
- I am under 13 (ends the survey)

## Questions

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

## Last page

"Thank you! Wear sunscreen every day. Before a skin check, ask the office whether to remove sunscreen or makeup. This survey is not medical advice: see a doctor about any spot that is new, changing, or looks different from your other spots."

## Parent or guardian letter (ages 13-17)

"Your teen is invited to take a 3-minute anonymous online survey for a high-school HOSA research project on sunscreen, makeup and skin checks. It asks about sunscreen habits and what people do before a skin check. It does not ask for names, photos or medical records, shows no medical images, and every question can be skipped. Results are shared only as totals. Taking part is voluntary and has no effect on grades. If you agree, please share the link with your teen (or sign and return the slip, if the school uses slips). Questions: [advisor name and school contact]."

## Outcomes (fixed before the survey opens)

Each outcome is a % of respondents with a Wilson 95% CI.

- **S1 (primary survey outcome):** what people would do with sunscreen on the skin being checked (Q7).
- **S2:** % who wear sunscreen on 5 or more days in a typical summer week (Q4).
- **S3:** % who use a tinted, mineral or SPF-makeup product (Q5).
- **S4:** among people who have had a skin check, % who were told what to remove, and whether sunscreen was mentioned (Q9).
- **S5:** spot photos, removing products before them, and trust in apps (Q10-Q12).
- **One planned comparison:** teens (13-17) vs adults (18+) on S1 (leave sunscreen on vs any other answer) and S2 (5+ days vs fewer). Report the difference in % with a 95% CI and Fisher's exact test, Holm across the 2 tests.

S1 has no right or wrong answer: guidance itself is silent or permissive on sunscreen.

## Analysis and reporting rules

- Each question uses its own n; skipped answers are left out of that question only.
- Exclusions (pre-registered): only blank submissions and the "do not take part" or "under 13" choices.
- No group smaller than 10 is reported on its own. No weighting.
- Say "of respondents", never "of Tampa residents". This is a convenience sample.
- Person D runs the tallies; person C re-runs them from the exported sheet, and the numbers must match exactly (Dec 28).

## Data handling

- Responses stay in the team's form account, visible to the team and advisor only.
- Raw answers never go in the public repository. Only totals are shared.
- Raw exports are deleted after the ILC (May 2027).

## Tally sheet (workbook `Survey_Tally`)

The example row is made up. Delete it before real entries.

```csv
response_id,date,consent_group,age_group,county,channel,sunscreen_days,products_used,ever_skin_check,plan_sunscreen,plan_makeup,told_what_to_remove,spot_photo,removed_before_photo,app_trust,heard_dermatoscope
R001,2026-12-10,13-17_parent_yes,13-17,Hillsborough,school,3-4,regular;tinted,no,not_sure,wash_off,never_checked,no,,a_little,no
```
