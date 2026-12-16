# JANANI — React + Python Backend Project Starter

This version has a **separately running React frontend and FastAPI Python backend**.

- Frontend: React + Vite, served on `http://127.0.0.1:5173`
- Backend: FastAPI + SQLite, served on `http://127.0.0.1:8000`
- API documentation: `http://127.0.0.1:8000/docs`
- Frontend API calls use Vite's `/api` proxy to the backend.

## Requirements

- Python 3.10+
- Node.js 20+ and npm
- Internet access on first install to download dependencies

## Windows setup (two terminals)

### Terminal 1 — backend

Open PowerShell in the extracted `JANANI` project folder:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
$env:JANANI_TOKEN_SECRET = "replace-with-a-long-random-local-development-secret"
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

If PowerShell blocks activation, use `.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt` then `.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000`.

### Terminal 2 — frontend

Open a second PowerShell window in `JANANI\frontend`:

```powershell
npm install
npm run dev
```

Open **http://127.0.0.1:5173**. Keep both terminals running.

### Optional Windows startup helpers

- Double-click `start_backend_windows.bat` from the project root.
- Double-click `start_frontend_windows.bat` from the project root.
- Each opens its own terminal window. The first run may take a few minutes while dependencies install.

## macOS/Linux

Terminal 1, from project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
export JANANI_TOKEN_SECRET="replace-with-a-long-random-local-development-secret"
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Terminal 2, from `frontend/`:

```bash
npm install
npm run dev -- --host 127.0.0.1
```

## Local development accounts

| Role | Username | Password |
|---|---|---|
| Mother | `mother@janani.local` | `Mother123!` |
| Nurse | `nurse@janani.local` | `Nurse123!` |
| ASHA worker | `asha@janani.local` | `Asha123!` |
| Second ASHA worker | `asha2@janani.local` | `Asha123!` |

These accounts are seeded in a local SQLite database on first startup. They are for local development only; replace them before deployment. If you change the token secret after creating sessions, sign in again.

## Main workflow

See [`TEST_REPORT.md`](TEST_REPORT.md) for the refinement summary, automated checks, and known build-test limitation.

1. Mother submits registration.
2. Nurse sees the shared registration and reviews priority/assessment.
3. For non-emergency cases, the backend tries to assign an eligible ASHA worker using available capacity and location information.
4. ASHA sees only cases assigned to their account and records visit status/outcome.
5. Nurse, mother and assigned ASHA see shared status, review and visit updates from the same database. Open dashboards poll every 2 seconds so changes appear without a manual refresh.
6. Nurse can verify/update nearest-hospital name, area and contact number; changes are shown to the mother and assigned ASHA.
7. Nurse can manually assign/reassign a reviewed non-emergency case. The backend checks the configured service radius when coordinates are available, area matching when they are not, and the daily assignment cap.

## Included demo dataset

- `data/demo_mothers.csv` contains **50 fictional demo registrations**.
- On first startup, the backend imports these rows into SQLite when the database is empty or contains only the initial demo mother. The CSV records appear in the nurse dashboard as submitted cases awaiting nurse review.
- The dataset uses fictional names, placeholder phone numbers, and sample coordinates. Do not use it as real patient data.
- If you already started the app before adding this dataset, stop the backend and remove `data/janani.sqlite3` only if you are comfortable resetting your local demo database; restarting will recreate it and load the CSV. Back up anything you want to keep first.

## Project layout

```text
JANANI/
  backend/
    main.py
    requirements.txt
  data/
    demo_mothers.csv
  frontend/
    index.html
    package.json
    vite.config.js
    src/
      main.jsx
      App.jsx
      styles.css
  start_backend_windows.bat
  start_frontend_windows.bat
  README.md
  TEST_REPORT.md
```

## Important behavior and safety boundaries

- English-only UI; no language toggle.
- The nurse's priority field is a coordination aid, not a validated clinical decision or diagnosis.
- Emergency priority is **not** handled by routine ASHA assignment. A human must immediately follow local emergency escalation procedures. This starter does not call an ambulance, hospital, SMS or WhatsApp.
- The nearest-hospital fields accept incomplete information; the nurse can verify and update it.
- Automatic and manual assignment use coordinates for the configured service-radius check when both sides have coordinates. Without coordinates, assignment requires a clear area-name match; it does not claim to calculate distance from text alone. The default daily assignment cap is five per ASHA worker and can be configured with `JANANI_DAILY_CAPACITY`.
- Mother accounts are scoped to their own linked registration and case-specific notifications. A mother account can have one registration; use **Edit details** to change it instead of creating duplicates.
- ASHA workers see only currently assigned cases, not cases assigned to another worker or historical assignments.
- Shared changes appear through dashboard polling (normally within 2 seconds while both dashboards are open); this is not a push/SMS notification service.
- Only fictional data should be used during development.

## Before real deployment

This is a development foundation, not a production-ready clinical system. Add proper account provisioning and recovery, rate limiting, stronger session management, audit logs, secure HTTPS, backups, database migrations, consent/privacy notices, retention controls, and verified real notification integrations. Validate the clinical and emergency workflow with qualified local stakeholders. Never use this prototype as a substitute for emergency services or professional care.

## Added field-coordination features

- **Village medical camp requests:** Mothers can request a camp for their village, add the reason, an optional preferred date, contact number and estimated attendance. Requests are persisted in SQLite and create in-app notifications for the nurse and relevant ASHA workers.
- **Camp review and scheduling:** ASHA workers can add coordination notes and mark a request under review. Nurses can approve, decline, or schedule it with a date and venue; the mother receives an in-app status update. A request is not a confirmed booking until an authorised nurse schedules it.
- **Village management overview:** ASHA workers and nurses can see village-wise mother counts, open follow-ups, camp requests and scheduled camps. Villages with camp demand but no assigned mother record are included too.
- **Hospital finder:** The dashboard accepts a manual village/district/PIN or browser GPS and opens a live Google Maps hospital search. Map results are external listings and must be verified before travel; the prototype does not claim live clinician availability.

These are prototype coordination features. The hospital finder relies on an external map search, not a curated/verified hospital registry. Camp coordination notifications are in-app only; SMS/WhatsApp delivery and real-world camp approval integrations are not configured. Continue using fictional records for testing, and do not use JANANI as an emergency response or diagnosis system.

## Extra manual checks for the new features
1. Switch language (EN / हिं / मरा) on the login page and inside the app; reload and confirm it is remembered.
2. Mother → *Pregnancy timeline*: enter an LMP date, press Calculate, then *Save to my record*; the dashboard ring updates.
3. Registration: type "severe headache and blurred vision" in the concern box; a live AI safety check appears. Try Hindi/Marathi text too.
4. Nurse → open *Review*: the AI suggestion appears with the matched words and a "Use this suggestion" button.
5. Mother → *Assistant*: tap a topic; then type "heavy bleeding" and confirm the urgent answer with call buttons.
6. Mother → *Schemes*: run the checker and read the results aloud.
7. Mother → red **SOS** button: get location, press *Alert my care team*; sign in as the nurse and see the SOS notification.
8. Resize to phone width: bottom navigation and "More" sheet appear.
