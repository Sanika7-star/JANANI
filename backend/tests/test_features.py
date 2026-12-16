"""Run from the project root:  python -m pytest backend/tests -q
(pip install pytest httpx first)"""
import os
import tempfile
from datetime import date, timedelta

_tmp = tempfile.mkdtemp()
os.environ["JANANI_DATA_DIR"] = _tmp
os.environ["JANANI_DB_PATH"] = os.path.join(_tmp, "test.sqlite3")
os.environ["JANANI_TOKEN_SECRET"] = "test-secret"

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.triage import triage, weeks_from_text
from backend.assistant import answer
from backend.timeline import build_timeline
from backend.schemes import check_schemes


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def login(client, user, pw):
    r = client.post("/api/auth/login", json={"username": user, "password": pw})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["access_token"]}


# ---- triage -------------------------------------------------------------
@pytest.mark.parametrize("text,expected", [
    ("Routine antenatal follow-up", "routine"),
    ("I have heavy bleeding", "emergency"),
    ("severe headache and blurred vision", "emergency"),
    ("baby is not moving since morning", "high"),
    ("no bleeding, feeling fine", "routine"),
    ("मुझे बहुत खून आ रहा है", "emergency"),
    ("बच्चे की हलचल कम है", "high"),
    ("तेज़ सिरदर्द और धुंधला दिखना", "emergency"),
    ("बुखार नहीं है", "routine"),
    ("खूप रक्तस्राव होत आहे", "emergency"),
    ("बाळाची हालचाल कमी झाली आहे", "high"),
    ("पाणी गळत आहे", "high"),
    ("मला चक्कर येते", "medium"),
    ("I want to end my life", "emergency"),
])
def test_triage_priorities(text, expected):
    assert triage(text)["priority"] == expected


def test_preterm_water_leak_is_emergency():
    assert triage("water broke", weeks=32)["priority"] == "emergency"
    assert triage("water broke", weeks=39)["priority"] == "high"


def test_weeks_parser():
    assert weeks_from_text("28 weeks") == 28
    assert weeks_from_text("७ महीने") == 30
    assert weeks_from_text("12") == 12
    assert weeks_from_text("") is None


# ---- assistant ----------------------------------------------------------
def test_assistant_topics_and_urgent():
    assert answer("what should I eat", "en")["topic"] == "nutrition"
    assert answer("आयरन की गोली कैसे लें", "hi")["topic"] == "iron_calcium"
    assert answer("लसीकरण कधी", "mr")["topic"] == "vaccines"
    assert answer("heavy bleeding what to do", "en")["type"] == "urgent"
    assert answer("asdkjh qwe", "en")["type"] == "fallback"
    assert "108" in answer("fits and unconscious", "hi")["text"]


# ---- timeline / schemes -------------------------------------------------
def test_timeline_math():
    lmp = date.today() - timedelta(weeks=20)
    tl = build_timeline(lmp, date.today())
    assert tl["weeks"] == 20 and tl["trimester"] == 2
    assert tl["edd"] == (lmp + timedelta(days=280)).isoformat()
    scan = next(i for i in tl["items"] if i["id"] == "scan")
    assert scan["status"] == "due_now"
    assert tl["next"] is not None


def test_schemes_rules():
    r = {s["id"]: s for s in check_schemes(24, 0, "bpl", False, "govt")["schemes"]}
    assert r["jssk"]["status"] == "likely" and r["jsy"]["status"] == "likely" and r["pmmvy"]["status"] == "likely"
    r = {s["id"]: s for s in check_schemes(30, 2, "general", True, "private")["schemes"]}
    assert r["jssk"]["status"] == "not_likely" and r["jsy"]["status"] == "not_likely" and r["pmmvy"]["status"] == "not_likely"


# ---- API ----------------------------------------------------------------
def test_end_to_end_api(client):
    mother = login(client, "mother@janani.local", "Mother123!")
    nurse = login(client, "nurse@janani.local", "Nurse123!")
    asha = login(client, "asha@janani.local", "Asha123!")

    assert client.post("/api/triage", json={"text": "heavy bleeding"}, headers=mother).json()["priority"] == "emergency"
    assert client.post("/api/triage", json={"text": "x"}).status_code == 401

    topics = client.get("/api/chat/topics?lang=mr", headers=mother).json()
    assert len(topics) >= 10
    chat = client.post("/api/chat", json={"message": "हलकी मळमळ आहे", "lang": "mr"}, headers=mother).json()
    assert chat["topic"] == "nausea"

    # mother edits registration with an LMP date and a worrying concern
    case = client.get("/api/dashboard", headers=mother).json()["cases"][0]
    lmp = (date.today() - timedelta(weeks=22)).isoformat()
    r = client.patch(f"/api/mothers/{case['id']}", headers=mother,
                     json={"lmp_date": lmp, "concern": "severe headache and blurred vision since last night"})
    assert r.status_code == 200, r.text
    assert r.json()["ai_priority"] == "emergency"
    tl = client.get(f"/api/mothers/{case['id']}/timeline", headers=mother).json()
    assert tl["weeks"] == 22
    assert client.get(f"/api/mothers/{case['id']}/timeline", headers=asha).status_code == 403
    assert client.get(f"/api/mothers/{case['id']}/timeline", headers=nurse).status_code == 200

    # bad LMP rejected
    bad = (date.today() + timedelta(days=3)).isoformat()
    assert client.patch(f"/api/mothers/{case['id']}", headers=mother, json={"lmp_date": bad}).status_code == 422

    # nurse notification carries translation key; reminders created for mother
    nn = client.get("/api/notifications", headers=nurse).json()
    assert any(n["key"] == "ai_flag" for n in nn)
    mn = client.get("/api/dashboard", headers=mother).json()["notifications"]
    assert any(n["key"] == "reminder" for n in mn)
    n_before = len(mn)
    mn2 = client.get("/api/dashboard", headers=mother).json()["notifications"]
    assert len(mn2) == n_before  # reminders are not duplicated

    # nurse registry is sorted so AI-flagged emergencies come first
    cases = client.get("/api/dashboard", headers=nurse).json()["cases"]
    assert cases[0]["ai_priority"] == "emergency"

    # schemes
    s = client.post("/api/schemes/check", headers=mother,
                    json={"age": 25, "live_births": 0, "category": "bpl", "govt_employee": False, "delivery_plan": "govt"})
    assert s.status_code == 200 and len(s.json()["schemes"]) == 4
    assert client.post("/api/schemes/check", headers=mother, json={"age": 5}).status_code == 422

    # SOS: mother only, alerts nurse, rate-limited duplicates
    r1 = client.post("/api/sos", headers=mother, json={"latitude": 18.6, "longitude": 73.8}).json()
    assert r1["duplicate"] is False
    assert client.post("/api/sos", headers=mother, json={}).json()["duplicate"] is True
    assert client.post("/api/sos", headers=nurse, json={}).status_code == 403
    nn = client.get("/api/notifications", headers=nurse).json()
    sos = next(n for n in nn if n["key"] == "sos_alert")
    assert "maps?q=18.6,73.8" in sos["params"]

    # registering through the API returns the live triage result
    other = client.post("/api/mothers", headers=nurse, json={
        "full_name": "Test Mother", "phone": "9000099999", "village": "Pimpri",
        "pregnancy_stage": "30 weeks", "concern": "बच्चे की हलचल कम है"}).json()
    assert other["triage"]["priority"] == "high"


def test_demo_csv_is_triaged(client):
    nurse = login(client, "nurse@janani.local", "Nurse123!")
    cases = client.get("/api/dashboard", headers=nurse).json()["cases"]
    assert len(cases) >= 50
    assert all(c["ai_priority"] for c in cases)
