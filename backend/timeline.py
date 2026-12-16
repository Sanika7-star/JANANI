"""Pregnancy timeline: due date, trimester and a typical antenatal care schedule.

The windows follow commonly published Indian antenatal-care guidance (at least four
ANC visits, PMSMA on the 9th of every month, Td vaccine, IFA from the second trimester,
anomaly scan, glucose screening). They are general guidance; a doctor/ANM may advise
different dates for an individual mother.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Optional

# id, kind, start_week, end_week
MILESTONES = [
    ("anc1", "visit", 0, 12),
    ("td1", "vaccine", 4, 14),
    ("anc2", "visit", 14, 26),
    ("ifa", "supplement", 14, 40),
    ("td2", "vaccine", 8, 18),
    ("scan", "test", 18, 22),
    ("gtt", "test", 24, 28),
    ("anc3", "visit", 28, 34),
    ("birth_plan", "plan", 32, 36),
    ("anc4", "visit", 36, 40),
    ("delivery", "delivery", 38, 42),
]


def parse_lmp(value: Optional[str]) -> Optional[date]:
    if not value:
        return None
    return date.fromisoformat(value[:10])


def weeks_at(lmp: date, today: Optional[date] = None) -> int:
    today = today or date.today()
    return max(0, (today - lmp).days // 7)


def _ninth_dates(start: date, end: date, count: int, today: date) -> list[str]:
    out, y, m = [], max(start, today).year, max(start, today).month
    while len(out) < count and date(y, m, 1) <= end + timedelta(days=31):
        d = date(y, m, 9)
        if today <= d <= end:
            out.append(d.isoformat())
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def build_timeline(lmp: date, today: Optional[date] = None) -> dict[str, Any]:
    today = today or date.today()
    edd = lmp + timedelta(days=280)
    elapsed = (today - lmp).days
    weeks, days = max(0, elapsed) // 7, max(0, elapsed) % 7
    trimester = 1 if weeks < 14 else 2 if weeks < 28 else 3
    items = []
    for mid, kind, w0, w1 in MILESTONES:
        start, end = lmp + timedelta(weeks=w0), lmp + timedelta(weeks=w1)
        if today < start:
            status = "upcoming"
        elif today <= end:
            status = "due_now"
        else:
            status = "past"
        items.append({"id": mid, "kind": kind, "start_week": w0, "end_week": w1,
                      "start": start.isoformat(), "end": end.isoformat(), "status": status,
                      "days_until_start": (start - today).days})
    due = [i for i in items if i["status"] == "due_now" and i["id"] != "ifa"]
    upcoming = [i for i in items if i["status"] == "upcoming"]
    nxt = min(due, key=lambda i: i["end"]) if due else (upcoming[0] if upcoming else None)
    return {"lmp": lmp.isoformat(), "edd": edd.isoformat(), "weeks": weeks, "days": days,
            "trimester": trimester, "days_left": (edd - today).days,
            "progress": round(min(100, max(0, elapsed / 280 * 100)), 1),
            "items": items, "next": nxt,
            "pmsma": _ninth_dates(lmp, edd, 3, today),
            "beyond_term": elapsed > 294, "not_started": elapsed < 0}


def reminder_candidates(tl: dict[str, Any], today: Optional[date] = None) -> list[dict[str, str]]:
    """Milestones worth a one-time in-app reminder (window open, or opening within 7 days)."""
    today = today or date.today()
    out = []
    for item in tl["items"]:
        if item["status"] == "due_now":
            out.append({"milestone": item["id"], "stage": "due"})
        elif item["status"] == "upcoming" and item["days_until_start"] <= 7:
            out.append({"milestone": item["id"], "stage": "soon"})
    for d in tl["pmsma"]:
        if 0 <= (date.fromisoformat(d) - today).days <= 3:
            out.append({"milestone": "pmsma", "stage": "soon", "date": d})
    return out
