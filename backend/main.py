from __future__ import annotations

import base64
import csv
import hashlib
import hmac
import json
import math
import os
import secrets
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator, model_validator

from .assistant import answer as chat_answer, topic_list
from .schemes import check_schemes
from .timeline import build_timeline, parse_lmp, reminder_candidates, weeks_at
from .triage import triage, weeks_from_text

APP_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("JANANI_DATA_DIR", APP_DIR / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = Path(os.environ.get("JANANI_DB_PATH", DATA_DIR / "janani.sqlite3"))
TOKEN_SECRET = os.environ.get("JANANI_TOKEN_SECRET", "CHANGE_THIS_SECRET_BEFORE_DEPLOYMENT")
TOKEN_TTL_SECONDS = int(os.environ.get("JANANI_TOKEN_TTL_SECONDS", "43200"))
MAX_DISTANCE_KM = float(os.environ.get("JANANI_MAX_DISTANCE_KM", "50"))
DAILY_CAPACITY = int(os.environ.get("JANANI_DAILY_CAPACITY", "5"))

app = FastAPI(title="JANANI Maternal Care API", version="1.2.0",
              description="Role-based maternal care coordination API. Not a medical device.")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def db():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 15000")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def hash_password(password: str, salt: Optional[bytes] = None) -> str:
    salt = salt or secrets.token_bytes(16)
    derived = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 240_000)
    return salt.hex() + "$" + derived.hex()


def verify_password(password: str, encoded: str) -> bool:
    try:
        salt_hex, digest_hex = encoded.split("$", 1)
        expected = bytes.fromhex(digest_hex)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), 240_000)
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def create_token(user: dict[str, Any]) -> str:
    payload = {"uid": user["id"], "role": user["role"], "exp": int(time.time()) + TOKEN_TTL_SECONDS,
               "nonce": secrets.token_hex(8)}
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    encoded = base64.urlsafe_b64encode(raw).rstrip(b"=").decode()
    signature = hmac.new(TOKEN_SECRET.encode(), encoded.encode(), hashlib.sha256).hexdigest()
    return encoded + "." + signature


def decode_token(token: str) -> dict[str, Any]:
    try:
        encoded, signature = token.split(".", 1)
        expected = hmac.new(TOKEN_SECRET.encode(), encoded.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            raise ValueError("signature")
        raw = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))
        payload = json.loads(raw)
        if int(payload["exp"]) < int(time.time()):
            raise ValueError("expired")
        return payload
    except Exception:
        raise HTTPException(status_code=401, detail="Session expired or invalid. Please log in again.")


def row_dict(row):
    return dict(row) if row is not None else None


def init_db():
    with db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          username TEXT NOT NULL UNIQUE,
          password_hash TEXT NOT NULL,
          role TEXT NOT NULL CHECK(role IN ('mother','nurse','asha')),
          full_name TEXT NOT NULL,
          phone TEXT,
          village TEXT,
          area TEXT,
          latitude REAL,
          longitude REAL,
          active INTEGER NOT NULL DEFAULT 1,
          created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS mothers (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          user_id INTEGER REFERENCES users(id),
          full_name TEXT NOT NULL,
          phone TEXT NOT NULL,
          village TEXT NOT NULL,
          address TEXT,
          latitude REAL,
          longitude REAL,
          pregnancy_stage TEXT NOT NULL,
          concern TEXT NOT NULL,
          preferred_contact_time TEXT,
          hospital_name TEXT,
          hospital_area TEXT,
          hospital_phone TEXT,
          status TEXT NOT NULL DEFAULT 'submitted',
          priority TEXT NOT NULL DEFAULT 'pending',
          nurse_notes TEXT,
          assigned_asha_id INTEGER REFERENCES users(id),
          created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS reviews (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          mother_id INTEGER NOT NULL REFERENCES mothers(id) ON DELETE CASCADE,
          nurse_id INTEGER NOT NULL REFERENCES users(id),
          priority TEXT NOT NULL,
          assessment TEXT NOT NULL,
          notes TEXT,
          created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS visits (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          mother_id INTEGER NOT NULL REFERENCES mothers(id) ON DELETE CASCADE,
          asha_id INTEGER NOT NULL REFERENCES users(id),
          visit_status TEXT NOT NULL DEFAULT 'assigned',
          outcome TEXT,
          notes TEXT,
          planned_for TEXT,
          created_at TEXT,
          updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS camp_requests (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          requester_user_id INTEGER NOT NULL REFERENCES users(id),
          village TEXT NOT NULL,
          requested_by TEXT NOT NULL,
          contact_phone TEXT,
          reason TEXT NOT NULL,
          preferred_date TEXT,
          expected_mothers INTEGER NOT NULL DEFAULT 10,
          status TEXT NOT NULL DEFAULT 'requested',
          review_notes TEXT DEFAULT '',
          scheduled_date TEXT DEFAULT '',
          venue TEXT DEFAULT '',
          created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_camps_village_status ON camp_requests(village, status);
        CREATE TABLE IF NOT EXISTS notifications (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          recipient_user_id INTEGER REFERENCES users(id),
          recipient_role TEXT NOT NULL,
          mother_id INTEGER REFERENCES mothers(id) ON DELETE CASCADE,
          title TEXT NOT NULL,
          message TEXT NOT NULL,
          kind TEXT NOT NULL DEFAULT 'info',
          read_at TEXT,
          created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_mothers_status ON mothers(status);
        CREATE INDEX IF NOT EXISTS idx_mothers_assigned ON mothers(assigned_asha_id);
        CREATE INDEX IF NOT EXISTS idx_visits_asha ON visits(asha_id, visit_status);
        CREATE INDEX IF NOT EXISTS idx_notifications_user ON notifications(recipient_user_id, created_at);
        CREATE TABLE IF NOT EXISTS sos_events (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          user_id INTEGER NOT NULL REFERENCES users(id),
          mother_id INTEGER REFERENCES mothers(id),
          latitude REAL,
          longitude REAL,
          note TEXT,
          created_at TEXT NOT NULL
        );
        """)

        # Lightweight migrations so databases created by earlier versions keep working.
        mother_cols = {c[1] for c in conn.execute("PRAGMA table_info(mothers)").fetchall()}
        for col, ddl in (("lmp_date", "TEXT"), ("ai_priority", "TEXT"), ("ai_score", "INTEGER"), ("ai_signs", "TEXT")):
            if col not in mother_cols:
                conn.execute(f"ALTER TABLE mothers ADD COLUMN {col} {ddl}")
        notif_cols = {c[1] for c in conn.execute("PRAGMA table_info(notifications)").fetchall()}
        for col in ("key", "params"):
            if col not in notif_cols:
                conn.execute(f"ALTER TABLE notifications ADD COLUMN {col} TEXT")

        visit_columns = {column[1] for column in conn.execute("PRAGMA table_info(visits)").fetchall()}
        if "created_at" not in visit_columns:
            conn.execute("ALTER TABLE visits ADD COLUMN created_at TEXT")
            conn.execute("UPDATE visits SET created_at=updated_at WHERE created_at IS NULL")

        count = conn.execute("SELECT COUNT(*) AS n FROM users").fetchone()["n"]
        if count == 0:
            seed_users = [
                ("mother@janani.local", hash_password("Mother123!"), "mother", "Demo Mother", "9000000001", "Pimpri", "Pimpri", 18.6298, 73.7997),
                ("nurse@janani.local", hash_password("Nurse123!"), "nurse", "Demo Nurse", "9000000002", "Pimpri", "Pimpri-Chinchwad", 18.6298, 73.7997),
                ("asha@janani.local", hash_password("Asha123!"), "asha", "Demo ASHA Worker", "9000000003", "Pimpri", "Pimpri-Chinchwad", 18.6298, 73.7997),
                ("asha2@janani.local", hash_password("Asha123!"), "asha", "Demo ASHA Worker 2", "9000000004", "Akurdi", "Akurdi", 18.6470, 73.7700),
            ]
            for u in seed_users:
                conn.execute("""INSERT INTO users(username,password_hash,role,full_name,phone,village,area,latitude,longitude,created_at)
                                VALUES(?,?,?,?,?,?,?,?,?,?)""", (*u, now_iso()))
            mother_id = conn.execute("SELECT id FROM users WHERE username='mother@janani.local'").fetchone()["id"]
            # Link the demo mother's own account to a fictional record.
            cur = conn.execute("""INSERT INTO mothers(user_id,full_name,phone,village,address,pregnancy_stage,concern,
                preferred_contact_time,hospital_name,hospital_area,hospital_phone,status,priority,created_at,updated_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (mother_id, "Demo Mother", "9000000001", "Pimpri", "Demo address only", "28 weeks",
                 "Routine antenatal follow-up", "Afternoon", "", "", "", "submitted", "pending", now_iso(), now_iso()))
            demo_mother_id = cur.lastrowid
            add_notification(conn, "nurse", "New mother registration", f"Registration #{demo_mother_id} is ready for nurse review.",
                             demo_mother_id, None, "case", key="new_registration", params={"id": demo_mother_id})
            add_notification(conn, "mother", "Registration received", f"Your registration #{demo_mother_id} was saved.",
                             demo_mother_id, None, "status", key="registration_received", params={"id": demo_mother_id})
        # Load the included fictional CSV once into a fresh/near-empty local database.
        # This makes the demo dataset visible to the nurse without overwriting real app entries.
        existing_mothers = conn.execute("SELECT COUNT(*) AS n FROM mothers").fetchone()["n"]
        demo_csv = APP_DIR / "data" / "demo_mothers.csv"
        if existing_mothers <= 1 and demo_csv.exists():
            with demo_csv.open("r", newline="", encoding="utf-8-sig") as csv_file:
                for record in csv.DictReader(csv_file):
                    conn.execute("""INSERT INTO mothers(
                        user_id,full_name,phone,village,address,latitude,longitude,pregnancy_stage,concern,
                        preferred_contact_time,hospital_name,hospital_area,hospital_phone,status,priority,created_at,updated_at
                    ) VALUES(NULL,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (record["full_name"], record["phone"], record["village"], record["address"],
                     float(record["latitude"]) if record.get("latitude") else None,
                     float(record["longitude"]) if record.get("longitude") else None,
                     record["pregnancy_stage"], record["concern"], record["preferred_contact_time"],
                     record.get("hospital_name", ""), record.get("hospital_area", ""), record.get("hospital_phone", ""),
                     "submitted", "pending", now_iso(), now_iso()))
        # AI triage backfill for rows created before the feature existed (or imported from CSV).
        for row in conn.execute("SELECT id,concern,pregnancy_stage,lmp_date FROM mothers WHERE ai_priority IS NULL").fetchall():
            store_triage(conn, row["id"], row["concern"], row["pregnancy_stage"], row["lmp_date"])


@app.on_event("startup")
def startup():
    init_db()


class LoginBody(BaseModel):
    username: str
    password: str


def _validate_lmp(value: Optional[str]) -> Optional[str]:
    if value in (None, ""):
        return None
    try:
        d = parse_lmp(value)
    except ValueError:
        raise ValueError("Last menstrual period must be a date like 2026-03-15.")
    today = datetime.now(timezone.utc).date()
    if d > today:
        raise ValueError("Last menstrual period cannot be in the future.")
    if (today - d).days > 300:
        raise ValueError("Last menstrual period is more than 300 days ago; please check the date.")
    return d.isoformat()


class MotherCreate(BaseModel):
    lmp_date: Optional[str] = Field(default=None, max_length=10)
    full_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(min_length=5, max_length=30)
    village: str = Field(min_length=1, max_length=120)
    address: str = Field(default="", max_length=300)
    pregnancy_stage: str = Field(min_length=1, max_length=80)
    concern: str = Field(min_length=2, max_length=2000)
    preferred_contact_time: str = Field(default="", max_length=80)
    hospital_name: str = Field(default="", max_length=150)
    hospital_area: str = Field(default="", max_length=150)
    hospital_phone: str = Field(default="", max_length=30)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)

    @field_validator("lmp_date")
    @classmethod
    def check_lmp(cls, value):
        return _validate_lmp(value)

    @model_validator(mode="after")
    def validate_coordinate_pair(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Latitude and longitude must be provided together.")
        return self


class MotherUpdate(BaseModel):
    lmp_date: Optional[str] = Field(default=None, max_length=10)
    full_name: Optional[str] = Field(default=None, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=30)
    village: Optional[str] = Field(default=None, max_length=120)
    address: Optional[str] = Field(default=None, max_length=300)
    pregnancy_stage: Optional[str] = Field(default=None, max_length=80)
    concern: Optional[str] = Field(default=None, max_length=2000)
    preferred_contact_time: Optional[str] = Field(default=None, max_length=80)
    hospital_name: Optional[str] = Field(default=None, max_length=150)
    hospital_area: Optional[str] = Field(default=None, max_length=150)
    hospital_phone: Optional[str] = Field(default=None, max_length=30)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)

    @field_validator("lmp_date")
    @classmethod
    def check_lmp(cls, value):
        return _validate_lmp(value)

    @model_validator(mode="after")
    def validate_coordinate_pair(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Latitude and longitude must be provided together.")
        return self


class TriageBody(BaseModel):
    text: str = Field(default="", max_length=2000)
    pregnancy_stage: str = Field(default="", max_length=80)
    lmp_date: Optional[str] = Field(default=None, max_length=10)

    @field_validator("lmp_date")
    @classmethod
    def check_lmp(cls, value):
        return _validate_lmp(value)


class ChatBody(BaseModel):
    message: str = Field(min_length=1, max_length=600)
    lang: str = Field(default="en", max_length=5)


class TimelineCalcBody(BaseModel):
    lmp_date: str = Field(min_length=10, max_length=10)

    @field_validator("lmp_date")
    @classmethod
    def check_lmp(cls, value):
        return _validate_lmp(value)


class SchemeBody(BaseModel):
    age: int = Field(ge=10, le=60)
    live_births: int = Field(default=0, ge=0, le=15)
    category: str = Field(default="general", pattern="^(bpl|sc_st|general)$")
    govt_employee: bool = False
    delivery_plan: str = Field(default="undecided", pattern="^(govt|private|home|undecided)$")


class SosBody(BaseModel):
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    note: str = Field(default="", max_length=300)


class ReviewBody(BaseModel):
    priority: str
    assessment: str = Field(min_length=2, max_length=2000)
    notes: str = Field(default="", max_length=2000)
    hospital_name: Optional[str] = None
    hospital_area: Optional[str] = None
    hospital_phone: Optional[str] = None
    assign_asha_id: Optional[int] = None


class VisitBody(BaseModel):
    visit_status: str
    outcome: str = Field(default="", max_length=1000)
    notes: str = Field(default="", max_length=2000)


class HospitalUpdate(BaseModel):
    hospital_name: str = Field(default="", max_length=150)
    hospital_area: str = Field(default="", max_length=150)
    hospital_phone: str = Field(default="", max_length=30)


class CampRequestBody(BaseModel):
    village: str = Field(min_length=2, max_length=120)
    reason: str = Field(min_length=5, max_length=1000)
    contact_phone: str = Field(default="", max_length=30)
    preferred_date: str = Field(default="", max_length=30)
    expected_mothers: int = Field(default=10, ge=1, le=1000)


class CampUpdateBody(BaseModel):
    status: str
    review_notes: str = Field(default="", max_length=1000)
    scheduled_date: str = Field(default="", max_length=30)
    venue: str = Field(default="", max_length=250)


def current_user(authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Please log in.")
    payload = decode_token(authorization.split(" ", 1)[1].strip())
    with db() as conn:
        user = conn.execute("SELECT * FROM users WHERE id=? AND active=1", (payload["uid"],)).fetchone()
    if not user or user["role"] != payload["role"]:
        raise HTTPException(status_code=401, detail="Account is not available.")
    return row_dict(user)


def require_role(*roles):
    def checker(user=Depends(current_user)):
        if user["role"] not in roles:
            raise HTTPException(status_code=403, detail="You do not have permission to perform this action.")
        return user
    return checker


def add_notification(conn, role: str, title: str, message: str, mother_id: Optional[int] = None,
                     user_id: Optional[int] = None, kind: str = "info", key: Optional[str] = None,
                     params: Optional[dict] = None):
    """Store a notification. `title`/`message` are the English fallback; `key`+`params`
    let the frontend show the same notification in the reader's own language."""
    conn.execute("""INSERT INTO notifications(recipient_user_id,recipient_role,mother_id,title,message,kind,created_at,key,params)
                    VALUES(?,?,?,?,?,?,?,?,?)""",
                 (user_id, role, mother_id, title, message, kind, now_iso(), key,
                  json.dumps(params, ensure_ascii=False) if params else None))


def mother_weeks(stage: Optional[str], lmp: Optional[str]) -> Optional[int]:
    if lmp:
        try:
            return weeks_at(parse_lmp(lmp))
        except ValueError:
            pass
    return weeks_from_text(stage)


def store_triage(conn, mother_id: int, concern: str, stage: Optional[str], lmp: Optional[str]) -> dict:
    result = triage(concern or "", mother_weeks(stage, lmp))
    conn.execute("UPDATE mothers SET ai_priority=?, ai_score=?, ai_signs=? WHERE id=?",
                 (result["priority"], result["score"],
                  json.dumps({"signs": result["signs"], "combos": result["combos"]}, ensure_ascii=False), mother_id))
    return result


def ensure_reminders(conn, mother: dict) -> None:
    """One-time in-app reminders for upcoming/open care-schedule windows."""
    if not mother.get("lmp_date") or not mother.get("user_id"):
        return
    try:
        tl = build_timeline(parse_lmp(mother["lmp_date"]))
    except ValueError:
        return
    for cand in reminder_candidates(tl):
        payload = json.dumps(cand, ensure_ascii=False, sort_keys=True)
        exists = conn.execute("""SELECT 1 FROM notifications WHERE key='reminder' AND mother_id=? AND params=? LIMIT 1""",
                              (mother["id"], payload)).fetchone()
        if not exists:
            conn.execute("""INSERT INTO notifications(recipient_user_id,recipient_role,mother_id,title,message,kind,created_at,key,params)
                            VALUES(?,?,?,?,?,?,?,?,?)""",
                         (mother["user_id"], "mother", mother["id"], "Care reminder",
                          f"A care milestone ({cand['milestone']}) is coming up. Open your Pregnancy timeline.",
                          "reminder", now_iso(), "reminder", payload))


def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2-lat1)
    dl = math.radians(lon2-lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1-a)))


def assign_asha(conn, mother_id: int, forced_id: Optional[int] = None) -> Optional[int]:
    mother = conn.execute("SELECT * FROM mothers WHERE id=?", (mother_id,)).fetchone()
    if not mother:
        return None
    if forced_id:
        candidate = conn.execute("SELECT * FROM users WHERE id=? AND role='asha' AND active=1", (forced_id,)).fetchone()
        if not candidate:
            raise HTTPException(status_code=400, detail="Selected worker is not an active ASHA account.")
        assigned_today = conn.execute("""SELECT COUNT(*) n FROM visits WHERE asha_id=?
            AND date(COALESCE(created_at,updated_at))=date('now') AND visit_status!='cancelled'""", (candidate["id"],)).fetchone()["n"]
        if assigned_today >= DAILY_CAPACITY:
            raise HTTPException(status_code=400, detail=f"Selected ASHA worker has reached the daily assignment capacity of {DAILY_CAPACITY} cases.")
        if mother["latitude"] is not None and mother["longitude"] is not None and candidate["latitude"] is not None and candidate["longitude"] is not None:
            if haversine_km(mother["latitude"], mother["longitude"], candidate["latitude"], candidate["longitude"]) > MAX_DISTANCE_KM:
                raise HTTPException(status_code=400, detail=f"Selected ASHA worker is outside the {MAX_DISTANCE_KM:g} km service radius.")
        elif candidate["area"] and mother["village"]:
            worker_area, mother_area = candidate["area"].strip().lower(), mother["village"].strip().lower()
            if worker_area not in mother_area and mother_area not in worker_area:
                raise HTTPException(status_code=400, detail="Location could not be verified within the worker's service area. Update coordinates or choose an eligible worker.")
        worker = candidate
    else:
        workers = conn.execute("SELECT * FROM users WHERE role='asha' AND active=1 ORDER BY id").fetchall()
        eligible = []
        for worker in workers:
            assigned_today = conn.execute("""SELECT COUNT(*) n FROM visits WHERE asha_id=?
                AND date(COALESCE(created_at,updated_at))=date('now') AND visit_status!='cancelled'""", (worker["id"],)).fetchone()["n"]
            if assigned_today >= DAILY_CAPACITY:
                continue
            distance = None
            if mother["latitude"] is not None and mother["longitude"] is not None and worker["latitude"] is not None and worker["longitude"] is not None:
                distance = haversine_km(mother["latitude"], mother["longitude"], worker["latitude"], worker["longitude"])
                if distance > MAX_DISTANCE_KM:
                    continue
            elif worker["area"] and mother["village"]:
                # Without coordinates, allow only a clear area-name match; never claim a computed distance.
                worker_area = worker["area"].strip().lower()
                mother_area = mother["village"].strip().lower()
                if worker_area not in mother_area and mother_area not in worker_area:
                    continue
            eligible.append((worker, distance if distance is not None else 0))
        if not eligible:
            return None
        eligible.sort(key=lambda pair: pair[1])
        worker = eligible[0][0]

    conn.execute("UPDATE mothers SET assigned_asha_id=?, status='assigned', updated_at=? WHERE id=?",
                 (worker["id"], now_iso(), mother_id))
    conn.execute("""INSERT INTO visits(mother_id,asha_id,visit_status,created_at,updated_at)
                    VALUES(?,?,?,?,?)""", (mother_id, worker["id"], "assigned", now_iso(), now_iso()))
    add_notification(conn, "asha", "New case assigned", f"A nurse-reviewed case #{mother_id} has been assigned to you.",
                     mother_id, worker["id"], "assignment", key="asha_new_case", params={"id": mother_id})
    add_notification(conn, "mother", "ASHA worker assigned", "An ASHA worker has been assigned to your case.",
                     mother_id, None, "status", key="asha_assigned", params={"id": mother_id})
    return worker["id"]


def get_mother(conn, mother_id: int):
    return conn.execute("""SELECT m.*, u.full_name AS assigned_asha_name
        FROM mothers m LEFT JOIN users u ON u.id=m.assigned_asha_id WHERE m.id=?""", (mother_id,)).fetchone()


def serialize_mother(row):
    if not row:
        return None
    result = dict(row)
    result["id"] = int(result["id"])
    return result


@app.get("/")
def home():
    return {"service": "JANANI API", "docs": "/docs", "health": "/api/health",
            "frontend": "Run the separate Vite frontend at http://localhost:5173"}


@app.get("/api/health")
def health():
    return {"ok": True, "service": "JANANI API", "time": now_iso()}


@app.post("/api/auth/login")
def login(body: LoginBody):
    with db() as conn:
        user = conn.execute("SELECT * FROM users WHERE lower(username)=lower(?) AND active=1", (body.username.strip(),)).fetchone()
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Incorrect username or password.")
    user_obj = row_dict(user)
    token = create_token(user_obj)
    return {"access_token": token, "token_type": "bearer",
            "user": {"id": user_obj["id"], "username": user_obj["username"], "role": user_obj["role"],
                     "full_name": user_obj["full_name"]}}


@app.get("/api/auth/me")
def me(user=Depends(current_user)):
    return {k: user[k] for k in ("id", "username", "role", "full_name", "phone", "village", "area")}


@app.post("/api/auth/logout")
def logout(user=Depends(current_user)):
    # Client discards its bearer token. Stateless token expires automatically.
    return {"ok": True, "message": "Logged out on this device."}


@app.get("/api/dashboard")
def dashboard(user=Depends(current_user)):
    with db() as conn:
        if user["role"] == "mother":
            rows = conn.execute("""SELECT m.*, u.full_name AS assigned_asha_name,
                v.visit_status, v.outcome AS visit_outcome, v.notes AS visit_notes, v.updated_at AS visit_updated_at,
                r.assessment AS nurse_assessment, r.notes AS nurse_review_notes, r.created_at AS nurse_reviewed_at
                FROM mothers m LEFT JOIN users u ON u.id=m.assigned_asha_id
                LEFT JOIN reviews r ON r.id=(SELECT r2.id FROM reviews r2 WHERE r2.mother_id=m.id ORDER BY r2.created_at DESC LIMIT 1)
                LEFT JOIN visits v ON v.id=(SELECT v2.id FROM visits v2 WHERE v2.mother_id=m.id
                    AND v2.asha_id=m.assigned_asha_id
                    ORDER BY v2.updated_at DESC, v2.id DESC LIMIT 1)
                WHERE m.user_id=? ORDER BY m.created_at DESC""", (user["id"],)).fetchall()
            own = [serialize_mother(r) for r in rows]
            for m in own:
                ensure_reminders(conn, m)
            notifications =conn.execute("""SELECT * FROM notifications WHERE recipient_role='mother'
                AND (recipient_user_id=? OR (recipient_user_id IS NULL AND mother_id IN
                (SELECT id FROM mothers WHERE user_id=?))) ORDER BY created_at DESC LIMIT 30""", (user["id"], user["id"])).fetchall()
            return {"role": "mother", "counts": {"my_cases": len(own)}, "cases": own, "notifications": [dict(n) for n in notifications]}
        if user["role"] == "nurse":
            rows = conn.execute("""SELECT m.*, u.full_name AS assigned_asha_name,
                v.visit_status, v.outcome AS visit_outcome, v.notes AS visit_notes, v.updated_at AS visit_updated_at,
                r.assessment AS nurse_assessment, r.notes AS nurse_review_notes, r.created_at AS nurse_reviewed_at
                FROM mothers m LEFT JOIN users u ON u.id=m.assigned_asha_id
                LEFT JOIN reviews r ON r.id=(SELECT r2.id FROM reviews r2 WHERE r2.mother_id=m.id ORDER BY r2.created_at DESC LIMIT 1)
                LEFT JOIN visits v ON v.id=(SELECT v2.id FROM visits v2 WHERE v2.mother_id=m.id
                    AND v2.asha_id=m.assigned_asha_id ORDER BY v2.updated_at DESC, v2.id DESC LIMIT 1) ORDER BY
                CASE (CASE WHEN m.priority='pending' THEN COALESCE(m.ai_priority,'routine') ELSE m.priority END)
                     WHEN 'emergency' THEN 0 WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END,
                m.created_at DESC""").fetchall()
            counts = {
                "total": conn.execute("SELECT COUNT(*) n FROM mothers").fetchone()["n"],
                "pending": conn.execute("SELECT COUNT(*) n FROM mothers WHERE status IN ('submitted','needs_review')").fetchone()["n"],
                "emergency": conn.execute("SELECT COUNT(*) n FROM mothers WHERE priority='emergency'").fetchone()["n"],
                "assigned": conn.execute("SELECT COUNT(*) n FROM mothers WHERE assigned_asha_id IS NOT NULL").fetchone()["n"],
            }
            notifications = conn.execute("SELECT * FROM notifications WHERE recipient_role='nurse' AND recipient_user_id IS NULL ORDER BY created_at DESC LIMIT 30").fetchall()
            return {"role": "nurse", "counts": counts, "cases": [serialize_mother(r) for r in rows], "notifications": [dict(n) for n in notifications]}
        rows = conn.execute("""SELECT m.*, u.full_name AS assigned_asha_name, v.visit_status, v.outcome AS visit_outcome,
            v.notes AS visit_notes, v.updated_at AS visit_updated_at,
            r.assessment AS nurse_assessment, r.notes AS nurse_review_notes, r.created_at AS nurse_reviewed_at
            FROM mothers m JOIN visits v ON v.id=(SELECT v2.id FROM visits v2 WHERE v2.mother_id=m.id
                AND v2.asha_id=? ORDER BY v2.updated_at DESC, v2.id DESC LIMIT 1) AND m.assigned_asha_id=?
            LEFT JOIN users u ON u.id=m.assigned_asha_id
            LEFT JOIN reviews r ON r.id=(SELECT r2.id FROM reviews r2 WHERE r2.mother_id=m.id ORDER BY r2.created_at DESC LIMIT 1)
            ORDER BY CASE m.priority WHEN 'emergency' THEN 0 WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END,
            v.updated_at DESC""", (user["id"], user["id"])).fetchall()
        counts = {"assigned": len(rows), "open": sum(1 for r in rows if r["visit_status"] not in ("completed", "cancelled")),
                  "completed": sum(1 for r in rows if r["visit_status"] == "completed")}
        notifications = conn.execute("SELECT * FROM notifications WHERE recipient_role='asha' AND recipient_user_id=? ORDER BY created_at DESC LIMIT 30", (user["id"],)).fetchall()
        return {"role": "asha", "counts": counts, "cases": [serialize_mother(r) for r in rows], "notifications": [dict(n) for n in notifications]}


@app.get("/api/mothers")
def list_mothers(user=Depends(current_user)):
    with db() as conn:
        if user["role"] == "mother":
            rows = conn.execute("""SELECT m.*, u.full_name AS assigned_asha_name, v.visit_status,
                v.outcome AS visit_outcome, v.notes AS visit_notes, v.updated_at AS visit_updated_at,
                r.assessment AS nurse_assessment, r.notes AS nurse_review_notes, r.created_at AS nurse_reviewed_at
                FROM mothers m LEFT JOIN users u ON u.id=m.assigned_asha_id
                LEFT JOIN reviews r ON r.id=(SELECT r2.id FROM reviews r2 WHERE r2.mother_id=m.id ORDER BY r2.created_at DESC LIMIT 1)
                LEFT JOIN visits v ON v.id=(SELECT v2.id FROM visits v2 WHERE v2.mother_id=m.id
                    AND v2.asha_id=m.assigned_asha_id ORDER BY v2.updated_at DESC, v2.id DESC LIMIT 1)
                WHERE m.user_id=? ORDER BY m.created_at DESC""", (user["id"],)).fetchall()
        elif user["role"] == "nurse":
            rows = conn.execute("""SELECT m.*,u.full_name AS assigned_asha_name FROM mothers m LEFT JOIN users u
                ON u.id=m.assigned_asha_id ORDER BY m.created_at DESC""").fetchall()
        else:
            rows = conn.execute("""SELECT m.*,v.visit_status,v.outcome AS visit_outcome,v.notes AS visit_notes,
                r.assessment AS nurse_assessment,r.notes AS nurse_review_notes,r.created_at AS nurse_reviewed_at
                FROM mothers m JOIN visits v ON v.id=(SELECT v2.id FROM visits v2 WHERE v2.mother_id=m.id
                    AND v2.asha_id=? ORDER BY v2.updated_at DESC, v2.id DESC LIMIT 1) AND m.assigned_asha_id=v.asha_id
                LEFT JOIN reviews r ON r.id=(SELECT r2.id FROM reviews r2 WHERE r2.mother_id=m.id ORDER BY r2.created_at DESC LIMIT 1)
                WHERE v.asha_id=? ORDER BY m.created_at DESC""", (user["id"], user["id"])).fetchall()
        return [serialize_mother(r) for r in rows]


@app.post("/api/mothers")
def create_mother(body: MotherCreate, user=Depends(require_role("mother", "nurse"))):
    with db() as conn:
        owner_id = user["id"] if user["role"] == "mother" else None
        if owner_id and conn.execute("SELECT 1 FROM mothers WHERE user_id=? LIMIT 1", (owner_id,)).fetchone():
            raise HTTPException(status_code=409, detail="Your account already has a registration. Please edit your existing case instead of creating another.")
        cur = conn.execute("""INSERT INTO mothers(user_id,full_name,phone,village,address,latitude,longitude,pregnancy_stage,concern,
            preferred_contact_time,hospital_name,hospital_area,hospital_phone,status,priority,created_at,updated_at,lmp_date)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (owner_id, body.full_name.strip(), body.phone.strip(), body.village.strip(), body.address.strip(),
             body.latitude, body.longitude, body.pregnancy_stage.strip(), body.concern.strip(), body.preferred_contact_time.strip(),
             body.hospital_name.strip(), body.hospital_area.strip(), body.hospital_phone.strip(),
             "submitted", "pending", now_iso(), now_iso(), body.lmp_date))
        mother_id = cur.lastrowid
        tri = store_triage(conn, mother_id, body.concern, body.pregnancy_stage, body.lmp_date)
        add_notification(conn, "nurse", "New mother registration", f"Registration #{mother_id} is ready for nurse review.",
                         mother_id, None, "case", key="new_registration", params={"id": mother_id})
        if tri["urgent"]:
            add_notification(conn, "nurse", "AI triage flag", f"AI triage suggests {tri['priority']} priority for case #{mother_id}. Review soon.",
                             mother_id, None, "emergency" if tri["priority"] == "emergency" else "case",
                             key="ai_flag", params={"id": mother_id, "priority": tri["priority"]})
        if owner_id:
            add_notification(conn, "mother", "Registration received", f"Your registration #{mother_id} was saved.", mother_id, owner_id, "status",
                             key="registration_received", params={"id": mother_id})
        result = serialize_mother(get_mother(conn, mother_id))
        result["triage"] = tri
        return result


@app.get("/api/mothers/{mother_id}")
def mother_detail(mother_id: int, user=Depends(current_user)):
    with db() as conn:
        row = get_mother(conn, mother_id)
        if not row:
            raise HTTPException(status_code=404, detail="Case not found.")
        allowed = (user["role"] == "nurse" or
                   (user["role"] == "mother" and row["user_id"] == user["id"]) or
                   (user["role"] == "asha" and row["assigned_asha_id"] == user["id"]))
        if not allowed:
            raise HTTPException(status_code=403, detail="This case is not available to your account.")
        reviews = conn.execute("""SELECT r.*,u.full_name AS nurse_name FROM reviews r JOIN users u ON u.id=r.nurse_id
            WHERE r.mother_id=? ORDER BY r.created_at DESC""", (mother_id,)).fetchall()
        if user["role"] == "asha":
            visits = conn.execute("""SELECT v.*,u.full_name AS asha_name FROM visits v JOIN users u ON u.id=v.asha_id
                WHERE v.mother_id=? AND v.asha_id=? ORDER BY v.updated_at DESC""", (mother_id, user["id"])).fetchall()
        else:
            visits = conn.execute("""SELECT v.*,u.full_name AS asha_name FROM visits v JOIN users u ON u.id=v.asha_id
                WHERE v.mother_id=? ORDER BY v.updated_at DESC""", (mother_id,)).fetchall()
        return {"case": serialize_mother(row), "reviews": [dict(r) for r in reviews], "visits": [dict(v) for v in visits]}


@app.patch("/api/mothers/{mother_id}")
def update_mother(mother_id: int, body: MotherUpdate, user=Depends(current_user)):
    data = body.model_dump(exclude_unset=True)
    if not data:
        raise HTTPException(status_code=400, detail="No changes supplied.")
    with db() as conn:
        row = get_mother(conn, mother_id)
        if not row:
            raise HTTPException(status_code=404, detail="Case not found.")
        if user["role"] == "mother":
            if row["user_id"] != user["id"]:
                raise HTTPException(status_code=403, detail="You can only update your own registration.")
            # Mothers can update their submitted contact/location details and concern, but not clinical status.
            allowed_fields = {"full_name", "phone", "village", "address", "latitude", "longitude", "pregnancy_stage", "concern", "preferred_contact_time", "hospital_name", "hospital_area", "hospital_phone", "lmp_date"}
            data = {k: v for k, v in data.items() if k in allowed_fields}
        elif user["role"] == "nurse":
            allowed_fields = {"full_name", "phone", "village", "address", "latitude", "longitude", "pregnancy_stage", "concern", "preferred_contact_time", "hospital_name", "hospital_area", "hospital_phone", "lmp_date"}
            data = {k: v for k, v in data.items() if k in allowed_fields}
        else:
            raise HTTPException(status_code=403, detail="ASHA workers update visit records, not registration details.")
        if not data:
            raise HTTPException(status_code=400, detail="No permitted fields supplied.")
        assignments = ", ".join(f"{key}=?" for key in data)
        conn.execute(f"UPDATE mothers SET {assignments}, updated_at=? WHERE id=?", (*data.values(), now_iso(), mother_id))
        add_notification(conn, "nurse", "Registration updated", f"Case #{mother_id} was updated.", mother_id, None, "update",
                         key="registration_updated_nurse", params={"id": mother_id})
        if row["user_id"]:
            add_notification(conn, "mother", "Registration updated", f"Your case #{mother_id} details were updated.", mother_id, row["user_id"], "status",
                             key="registration_updated_mother", params={"id": mother_id})
        if row["assigned_asha_id"]:
            add_notification(conn, "asha", "Case details updated", f"Details for assigned case #{mother_id} changed.", mother_id, row["assigned_asha_id"], "update",
                             key="registration_updated_asha", params={"id": mother_id})
        if {"concern", "pregnancy_stage", "lmp_date"} & set(data):
            fresh = get_mother(conn, mother_id)
            tri = store_triage(conn, mother_id, fresh["concern"], fresh["pregnancy_stage"], fresh["lmp_date"])
            if tri["urgent"] and tri["priority"] != row["ai_priority"]:
                add_notification(conn, "nurse", "AI triage flag", f"AI triage suggests {tri['priority']} priority for case #{mother_id}. Review soon.",
                                 mother_id, None, "emergency" if tri["priority"] == "emergency" else "case",
                                 key="ai_flag", params={"id": mother_id, "priority": tri["priority"]})
        return serialize_mother(get_mother(conn, mother_id))


@app.post("/api/mothers/{mother_id}/review")
def review_mother(mother_id: int, body: ReviewBody, user=Depends(require_role("nurse"))):
    priority = body.priority.strip().lower()
    if priority not in {"routine", "medium", "high", "emergency"}:
        raise HTTPException(status_code=400, detail="Priority must be routine, medium, high, or emergency.")
    with db() as conn:
        row = get_mother(conn, mother_id)
        if not row:
            raise HTTPException(status_code=404, detail="Case not found.")
        conn.execute("""INSERT INTO reviews(mother_id,nurse_id,priority,assessment,notes,created_at)
            VALUES(?,?,?,?,?,?)""", (mother_id, user["id"], priority, body.assessment.strip(), body.notes.strip(), now_iso()))
        conn.execute("""UPDATE mothers SET priority=?, nurse_notes=?, status=?, hospital_name=COALESCE(?,hospital_name),
            hospital_area=COALESCE(?,hospital_area), hospital_phone=COALESCE(?,hospital_phone), updated_at=? WHERE id=?""",
            (priority, body.notes.strip(), "needs_escalation" if priority == "emergency" else ("assigned" if row["assigned_asha_id"] else "reviewed"),
             body.hospital_name or None, body.hospital_area or None, body.hospital_phone or None, now_iso(), mother_id))
        add_notification(conn, "mother", "Nurse reviewed your case", f"Your case #{mother_id} was reviewed. Status: {priority}.",
                         mother_id, row["user_id"], "status", key="nurse_reviewed", params={"id": mother_id, "priority": priority})
        if priority == "emergency":
            # Flag for care-team follow-up; no external alert is sent by this starter project.
            add_notification(conn, "nurse", "Emergency escalation required",
                             f"Case #{mother_id} is marked emergency. Contact the appropriate emergency services/care team immediately.",
                             mother_id, None, "emergency", key="emergency_escalation", params={"id": mother_id})
            if row["assigned_asha_id"]:
                add_notification(conn, "asha", "Emergency case flagged",
                                 f"Case #{mother_id} is marked emergency. This notification is not a substitute for emergency services.",
                                 mother_id, row["assigned_asha_id"], "emergency", key="emergency_flagged", params={"id": mother_id})
            return {"case": serialize_mother(get_mother(conn, mother_id)), "assigned_asha_id": row["assigned_asha_id"],
                    "assignment_message": "Emergency flagged for immediate human escalation; routine auto-assignment is not used."}
        # Reassign only if no worker currently assigned; otherwise preserve current owner.
        assigned = row["assigned_asha_id"]
        if not assigned:
            assigned = assign_asha(conn, mother_id, body.assign_asha_id)
        else:
            add_notification(conn, "asha", "Nurse updated case", f"Nurse updated priority/details for case #{mother_id}.",
                             mother_id, assigned, "review", key="nurse_updated_case", params={"id": mother_id})
        return {"case": serialize_mother(get_mother(conn, mother_id)), "assigned_asha_id": assigned,
                "assignment_message": "Assigned to ASHA worker." if assigned else "No eligible worker found. Case remains available for manual assignment."}


@app.post("/api/mothers/{mother_id}/assign")
def manual_assign(mother_id: int, asha_id: int, user=Depends(require_role("nurse"))):
    with db() as conn:
        row = get_mother(conn, mother_id)
        if not row:
            raise HTTPException(status_code=404, detail="Case not found.")
        if row["priority"] == "emergency":
            raise HTTPException(status_code=400, detail="Emergency cases must be escalated by a human; do not rely on routine assignment.")
        if row["priority"] == "pending":
            raise HTTPException(status_code=400, detail="A nurse must review the case before assigning an ASHA worker.")
        if row["assigned_asha_id"]:
            conn.execute("UPDATE visits SET visit_status='cancelled',updated_at=? WHERE mother_id=? AND asha_id=? AND visit_status!='completed'",
                         (now_iso(), mother_id, row["assigned_asha_id"]))
        assigned = assign_asha(conn, mother_id, asha_id)
        if row["user_id"]:
            add_notification(conn, "mother", "ASHA assignment updated", "The nurse updated the ASHA worker assigned to your case.", mother_id, row["user_id"], "status",
                             key="assignment_updated", params={"id": mother_id})
        add_notification(conn, "nurse", "ASHA assignment saved", f"Case #{mother_id} assignment was updated.", mother_id, None, "assignment",
                         key="assignment_saved", params={"id": mother_id})
        return {"case": serialize_mother(get_mother(conn, mother_id)), "assigned_asha_id": assigned}


@app.patch("/api/mothers/{mother_id}/hospital")
def update_hospital(mother_id: int, body: HospitalUpdate, user=Depends(require_role("nurse"))):
    with db() as conn:
        row = get_mother(conn, mother_id)
        if not row:
            raise HTTPException(status_code=404, detail="Case not found.")
        conn.execute("""UPDATE mothers SET hospital_name=?,hospital_area=?,hospital_phone=?,updated_at=? WHERE id=?""",
                     (body.hospital_name.strip(), body.hospital_area.strip(), body.hospital_phone.strip(), now_iso(), mother_id))
        if row["user_id"]:
            add_notification(conn, "mother", "Hospital details updated", f"Hospital details for your case #{mother_id} were updated by the nurse.",
                             mother_id, row["user_id"], "status", key="hospital_updated_mother", params={"id": mother_id})
        if row["assigned_asha_id"]:
            add_notification(conn, "asha", "Hospital details updated", f"Hospital details for case #{mother_id} were updated by the nurse.",
                             mother_id, row["assigned_asha_id"], "update", key="hospital_updated_asha", params={"id": mother_id})
        return serialize_mother(get_mother(conn, mother_id))


@app.patch("/api/mothers/{mother_id}/visit")
def update_visit(mother_id: int, body: VisitBody, user=Depends(require_role("asha"))):
    status = body.visit_status.strip().lower()
    if status not in {"accepted", "in_progress", "completed", "unable_to_contact", "reschedule_requested", "cancelled"}:
        raise HTTPException(status_code=400, detail="Unsupported visit status.")
    with db() as conn:
        row = get_mother(conn, mother_id)
        if not row:
            raise HTTPException(status_code=404, detail="Case not found.")
        if row["assigned_asha_id"] != user["id"]:
            raise HTTPException(status_code=403, detail="This case is not assigned to your account.")
        conn.execute("""UPDATE visits SET visit_status=?,outcome=?,notes=?,updated_at=?
            WHERE id=(SELECT id FROM visits WHERE mother_id=? AND asha_id=? ORDER BY updated_at DESC LIMIT 1)""",
            (status, body.outcome.strip(), body.notes.strip(), now_iso(), mother_id, user["id"]))
        if row["priority"] == "emergency":
            new_status = "needs_escalation"
        else:
            new_status = {
                "accepted": "assigned", "in_progress": "in_progress", "completed": "completed",
                "unable_to_contact": "needs_follow_up", "reschedule_requested": "reschedule_requested",
                "cancelled": "cancelled",
            }[status]
        conn.execute("UPDATE mothers SET status=?,updated_at=? WHERE id=?", (new_status, now_iso(), mother_id))
        add_notification(conn, "nurse", "ASHA visit updated", f"ASHA updated case #{mother_id}: {status}.", mother_id, None, "visit",
                         key="visit_updated_nurse", params={"id": mother_id, "status": status})
        add_notification(conn, "mother", "Visit status updated", f"Your case #{mother_id} visit status is now: {status}.",
                         mother_id, row["user_id"], "status", key="visit_updated_mother", params={"id": mother_id, "status": status})
        return {"case": serialize_mother(get_mother(conn, mother_id)), "visit_status": status}


@app.get("/api/camps")
def list_camps(user=Depends(current_user)):
    with db() as conn:
        if user["role"] == "mother":
            rows = conn.execute("SELECT * FROM camp_requests WHERE requester_user_id=? ORDER BY created_at DESC", (user["id"],)).fetchall()
        elif user["role"] == "asha":
            # The prototype has no verified village-to-worker coverage table yet, so show all requests
            # rather than silently hiding a remote village request because its service area is unconfigured.
            rows = conn.execute("SELECT * FROM camp_requests ORDER BY created_at DESC").fetchall()
        else:
            rows = conn.execute("SELECT * FROM camp_requests ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]


@app.post("/api/camps")
def create_camp(body: CampRequestBody, user=Depends(require_role("mother"))):
    village = body.village.strip()
    with db() as conn:
        cur = conn.execute("""INSERT INTO camp_requests(requester_user_id,village,requested_by,contact_phone,reason,preferred_date,expected_mothers,status,created_at,updated_at)
            VALUES(?,?,?,?,?,?,?,'requested',?,?)""", (user["id"], village, user["full_name"], body.contact_phone.strip() or user.get("phone") or "", body.reason.strip(), body.preferred_date.strip(), body.expected_mothers, now_iso(), now_iso()))
        camp_id = cur.lastrowid
        add_notification(conn, "nurse", "Village medical camp requested", f"Camp request #{camp_id} for {village} is waiting for review.", None, None, "camp",
                         key="camp_requested", params={"id": camp_id, "village": village})
        # Notify ASHA accounts whose service area resembles the village; if no area is configured, notify all ASHA workers.
        workers = conn.execute("SELECT id,area,village FROM users WHERE role='asha' AND active=1").fetchall()
        matched = [w for w in workers if not (w["area"] or w["village"]) or village.lower() in ((w["area"] or "") + " " + (w["village"] or "")).lower() or ((w["area"] or "") + " " + (w["village"] or "")).lower() in village.lower()]
        for worker in matched:
            add_notification(conn, "asha", "Medical camp request in your area", f"Village {village} requested a medical camp (request #{camp_id}). Review demand and coordinate with the nurse.", None, worker["id"], "camp",
                             key="camp_area", params={"id": camp_id, "village": village})
        return dict(conn.execute("SELECT * FROM camp_requests WHERE id=?", (camp_id,)).fetchone())


@app.patch("/api/camps/{camp_id}")
def update_camp(camp_id: int, body: CampUpdateBody, user=Depends(require_role("nurse", "asha"))):
    allowed = {"under_review", "approved", "not_approved", "scheduled", "completed"}
    if body.status not in allowed:
        raise HTTPException(status_code=400, detail="Choose a valid camp status.")
    if body.status == "scheduled" and (not body.scheduled_date.strip() or not body.venue.strip()):
        raise HTTPException(status_code=400, detail="Add a scheduled date and venue before marking the camp as scheduled.")
    with db() as conn:
        camp = conn.execute("SELECT * FROM camp_requests WHERE id=?", (camp_id,)).fetchone()
        if not camp:
            raise HTTPException(status_code=404, detail="Camp request not found.")
        if user["role"] == "asha" and body.status not in ("under_review", "completed"):
            raise HTTPException(status_code=403, detail="ASHA workers can review and coordinate requests; only the nurse can approve or schedule a camp.")
        conn.execute("UPDATE camp_requests SET status=?,review_notes=?,scheduled_date=?,venue=?,updated_at=? WHERE id=?", (body.status, body.review_notes.strip(), body.scheduled_date.strip(), body.venue.strip(), now_iso(), camp_id))
        updated = dict(conn.execute("SELECT * FROM camp_requests WHERE id=?", (camp_id,)).fetchone())
        add_notification(conn, "mother", "Medical camp request updated", f"Your village camp request #{camp_id} status is now {body.status.replace('_',' ')}.", None, camp["requester_user_id"], "camp",
                         key="camp_updated", params={"id": camp_id, "status": body.status})
        if user["role"] == "nurse":
            workers = conn.execute("SELECT id FROM users WHERE role='asha' AND active=1").fetchall()
            for worker in workers:
                add_notification(conn, "asha", "Medical camp status updated", f"Camp request #{camp_id} for {camp['village']} is now {body.status.replace('_',' ')}.", None, worker["id"], "camp",
                                  key="camp_status", params={"id": camp_id, "village": camp["village"], "status": body.status})
        return updated


@app.get("/api/village-summary")
def village_summary(user=Depends(require_role("asha", "nurse"))):
    with db() as conn:
        if user["role"] == "asha":
            rows = conn.execute("""SELECT m.village,COUNT(DISTINCT m.id) AS mothers,
                SUM(CASE WHEN v.visit_status NOT IN ('completed','cancelled') THEN 1 ELSE 0 END) AS followups
                FROM mothers m LEFT JOIN visits v ON v.mother_id=m.id AND v.asha_id=?
                WHERE m.assigned_asha_id=? GROUP BY m.village ORDER BY m.village""", (user["id"], user["id"])).fetchall()
        else:
            rows = conn.execute("SELECT village,COUNT(*) AS mothers,SUM(CASE WHEN status IN ('submitted','needs_review') THEN 1 ELSE 0 END) AS followups FROM mothers GROUP BY village ORDER BY village").fetchall()
        camps = conn.execute("SELECT village,COUNT(*) AS camp_requests,SUM(CASE WHEN status='scheduled' THEN 1 ELSE 0 END) AS scheduled_camps FROM camp_requests GROUP BY village").fetchall()
        camp_map = {r["village"].lower(): dict(r) for r in camps}
        result=[]
        seen=set()
        for row in rows:
            item=dict(row); key=(item.get("village") or "").lower(); extra=camp_map.get(key, {})
            item["camp_requests"]=extra.get("camp_requests",0) or 0
            item["scheduled_camps"]=extra.get("scheduled_camps",0) or 0
            item["followups"]=item.get("followups",0) or 0
            result.append(item); seen.add(key)
        # Include villages that have requested camps even if no mother record is assigned there yet.
        for key, extra in camp_map.items():
            if key not in seen:
                result.append({"village": extra["village"], "mothers": 0, "followups": 0,
                               "camp_requests": extra.get("camp_requests",0) or 0,
                               "scheduled_camps": extra.get("scheduled_camps",0) or 0})
        return sorted(result, key=lambda item: (item.get("village") or "").lower())


@app.get("/api/notifications")
def get_notifications(user=Depends(current_user)):
    with db() as conn:
        if user["role"] == "nurse":
            rows = conn.execute("SELECT * FROM notifications WHERE recipient_role='nurse' AND recipient_user_id IS NULL ORDER BY created_at DESC LIMIT 100").fetchall()
        elif user["role"] == "mother":
            rows = conn.execute("""SELECT * FROM notifications WHERE recipient_role='mother' AND
                (recipient_user_id=? OR (recipient_user_id IS NULL AND mother_id IN
                (SELECT id FROM mothers WHERE user_id=?))) ORDER BY created_at DESC LIMIT 100""",
                (user["id"], user["id"])).fetchall()
        else:
            rows = conn.execute("SELECT * FROM notifications WHERE recipient_role='asha' AND recipient_user_id=? ORDER BY created_at DESC LIMIT 100",
                                (user["id"],)).fetchall()
        return [dict(r) for r in rows]


@app.post("/api/notifications/{notification_id}/read")
def read_notification(notification_id: int, user=Depends(current_user)):
    with db() as conn:
        if user["role"] == "nurse":
            cur = conn.execute("UPDATE notifications SET read_at=? WHERE id=? AND recipient_role='nurse' AND recipient_user_id IS NULL",
                               (now_iso(), notification_id))
        elif user["role"] == "mother":
            cur = conn.execute("""UPDATE notifications SET read_at=? WHERE id=? AND recipient_role='mother' AND
                (recipient_user_id=? OR (recipient_user_id IS NULL AND mother_id IN
                (SELECT id FROM mothers WHERE user_id=?)))""",
                (now_iso(), notification_id, user["id"], user["id"]))
        else:
            cur = conn.execute("UPDATE notifications SET read_at=? WHERE id=? AND recipient_role='asha' AND recipient_user_id=?",
                               (now_iso(), notification_id, user["id"]))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Notification not found.")
        return {"ok": True}


@app.get("/api/workers")
def list_workers(user=Depends(require_role("nurse"))):
    with db() as conn:
        workers = conn.execute("""SELECT u.id,u.full_name,u.username,u.phone,u.village,u.area,u.latitude,u.longitude,
            (SELECT COUNT(*) FROM visits v WHERE v.asha_id=u.id AND v.visit_status NOT IN ('completed','cancelled')) AS open_visits,
            (SELECT COUNT(*) FROM visits v WHERE v.asha_id=u.id AND date(COALESCE(v.created_at,v.updated_at))=date('now') AND v.visit_status!='cancelled') AS assigned_today
            FROM users u WHERE u.role='asha' AND u.active=1 ORDER BY u.full_name""").fetchall()
        return [dict(w) for w in workers]


@app.get("/api/admin/summary")
def summary(user=Depends(require_role("nurse"))):
    with db() as conn:
        return {
            "mothers": conn.execute("SELECT COUNT(*) n FROM mothers").fetchone()["n"],
            "pending": conn.execute("SELECT COUNT(*) n FROM mothers WHERE status IN ('submitted','needs_review')").fetchone()["n"],
            "emergency": conn.execute("SELECT COUNT(*) n FROM mothers WHERE priority='emergency'").fetchone()["n"],
            "assigned": conn.execute("SELECT COUNT(*) n FROM mothers WHERE assigned_asha_id IS NOT NULL").fetchone()["n"],
            "unassigned": conn.execute("SELECT COUNT(*) n FROM mothers WHERE assigned_asha_id IS NULL AND priority!='emergency'").fetchone()["n"],
        }


def _own_or_visible_case(conn, mother_id: int, user: dict):
    row = get_mother(conn, mother_id)
    if not row:
        raise HTTPException(status_code=404, detail="Case not found.")
    allowed = (user["role"] == "nurse" or
               (user["role"] == "mother" and row["user_id"] == user["id"]) or
               (user["role"] == "asha" and row["assigned_asha_id"] == user["id"]))
    if not allowed:
        raise HTTPException(status_code=403, detail="This case is not available to your account.")
    return row


@app.post("/api/triage")
def triage_preview(body: TriageBody, user=Depends(current_user)):
    """Live danger-sign check used while a mother types her concern. Nothing is stored."""
    return triage(body.text, mother_weeks(body.pregnancy_stage, body.lmp_date))


@app.get("/api/chat/topics")
def chat_topics(lang: str = "en", user=Depends(current_user)):
    return topic_list(lang)


@app.post("/api/chat")
def chat(body: ChatBody, user=Depends(current_user)):
    """Pregnancy assistant. Answers only from the vetted knowledge base; messages are not stored."""
    weeks = None
    if user["role"] == "mother":
        with db() as conn:
            row = conn.execute("SELECT pregnancy_stage,lmp_date FROM mothers WHERE user_id=? LIMIT 1", (user["id"],)).fetchone()
            if row:
                weeks = mother_weeks(row["pregnancy_stage"], row["lmp_date"])
    return chat_answer(body.message, body.lang, weeks)


@app.post("/api/timeline/calc")
def timeline_calc(body: TimelineCalcBody, user=Depends(current_user)):
    return build_timeline(parse_lmp(body.lmp_date))


@app.get("/api/mothers/{mother_id}/timeline")
def mother_timeline(mother_id: int, user=Depends(current_user)):
    with db() as conn:
        row = _own_or_visible_case(conn, mother_id, user)
    if not row["lmp_date"]:
        raise HTTPException(status_code=404, detail="No last menstrual period date saved for this case yet.")
    return build_timeline(parse_lmp(row["lmp_date"]))


@app.post("/api/schemes/check")
def schemes_check(body: SchemeBody, user=Depends(current_user)):
    return check_schemes(body.age, body.live_births, body.category, body.govt_employee, body.delivery_plan)


@app.post("/api/sos")
def sos(body: SosBody, user=Depends(require_role("mother"))):
    """Alert the care team in-app. This never replaces calling 112/108 — the UI says so."""
    maps = f"https://www.google.com/maps?q={body.latitude},{body.longitude}" if body.latitude is not None and body.longitude is not None else ""
    with db() as conn:
        recent = conn.execute("""SELECT id FROM sos_events WHERE user_id=? AND created_at>=? LIMIT 1""",
                              (user["id"], datetime.fromtimestamp(time.time() - 60, timezone.utc).isoformat(timespec="seconds"))).fetchone()
        mother = conn.execute("SELECT * FROM mothers WHERE user_id=? LIMIT 1", (user["id"],)).fetchone()
        if recent:
            return {"ok": True, "duplicate": True, "hospital_name": mother["hospital_name"] if mother else "",
                    "hospital_phone": mother["hospital_phone"] if mother else ""}
        mid = mother["id"] if mother else None
        conn.execute("INSERT INTO sos_events(user_id,mother_id,latitude,longitude,note,created_at) VALUES(?,?,?,?,?,?)",
                     (user["id"], mid, body.latitude, body.longitude, body.note.strip(), now_iso()))
        params = {"name": user["full_name"], "id": mid or 0, "maps": maps or "-"}
        text = f"{user['full_name']} pressed SOS (case #{mid or '-'}). Location: {maps or 'not shared'}. Call her now."
        add_notification(conn, "nurse", "SOS alert", text, mid, None, "emergency", key="sos_alert", params=params)
        if mother and mother["assigned_asha_id"]:
            add_notification(conn, "asha", "SOS alert", text, mid, mother["assigned_asha_id"], "emergency", key="sos_alert", params=params)
        add_notification(conn, "mother", "SOS sent", "Your care team was alerted in the app. Call 112 or 108 now if you have not already.",
                         mid, user["id"], "status", key="sos_sent", params={"id": mid or 0})
        return {"ok": True, "duplicate": False, "hospital_name": mother["hospital_name"] if mother else "",
                "hospital_phone": mother["hospital_phone"] if mother else ""}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
