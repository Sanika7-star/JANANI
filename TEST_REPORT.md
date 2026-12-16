# JANANI prototype test report

## Verified in this build
- Python backend syntax compilation passed.
- API smoke test: demo mother login succeeded.
- API smoke test: mother camp request creation returned `requested` status.
- API smoke test: nurse could see the new camp request.
- API smoke test: nurse village-summary endpoint returned village aggregates.

## Manual frontend test checklist
1. Sign in as `mother@janani.local` / `Mother123!`.
2. Open **Request a camp**, submit a fictional village request, and confirm it appears in My village camp requests.
3. Sign out and sign in as `asha@janani.local` / `Asha123!`; check Medical camps and add a coordination note / mark under review.
4. Sign in as `nurse@janani.local` / `Nurse123!`; approve the request, then add a date and venue and schedule it.
5. Sign back in as the mother and confirm the updated status and schedule are visible.
6. Open Hospital finder, enter a test village or use GPS permission, and verify that a map search opens.
7. Sign in as ASHA and confirm Village overview groups assigned mothers, follow-ups, and camp requests.

## Limitations
- This is a development prototype and uses fictional seed data.
- Hospital search opens external map results. Facility details and availability must be verified directly.
- SMS/WhatsApp integrations and real camp booking/approval systems are not connected.
- Do not use for real patient data or as a substitute for emergency medical care.


## Update: AI, language and UX features
- Backend: 21 automated tests pass (`python -m pytest backend/tests -q`) covering triage (EN/HI/MR, negation, combos, preterm rules), timeline maths, scheme rules, chatbot routing, SOS rate-limit and role permissions.
- Frontend: `npm run build` succeeds; `npm run check:i18n` confirms English, Hindi and Marathi dictionaries have identical keys and placeholders.
- Browser check (Playwright, Chromium): mother, nurse screens in English, Hindi and Marathi at desktop and 390px mobile widths; no JavaScript errors.
- Not tested: real microphone/speech output (browser dependent), real devices, translation quality review by a native speaker/clinician.
