"""Safe pregnancy assistant: danger-sign check first, then retrieval from a vetted FAQ."""
from __future__ import annotations

import re
from typing import Any, Optional

from .knowledge import FALLBACK, TOPICS, URGENT
from .triage import triage

LANGS = ("en", "hi", "mr")


def _lang(value: str) -> str:
    return value if value in LANGS else "en"


def _kw_hit(keyword: str, text: str) -> bool:
    keyword = keyword.lower().strip()
    if not keyword:
        return False
    if re.fullmatch(r"[a-z0-9 \-]+", keyword):
        return re.search(r"(?<![a-z0-9])" + re.escape(keyword) + r"(?![a-z0-9])", text) is not None
    return keyword in text


def topic_list(lang: str) -> list[dict[str, str]]:
    lang = _lang(lang)
    return [{"id": tid, "title": t["title"][lang], "question": t["question"][lang]}
            for tid, t in TOPICS.items() if t["question"][lang]]


def answer(message: str, lang: str = "en", weeks: Optional[int] = None) -> dict[str, Any]:
    lang = _lang(lang)
    text = (message or "").lower().strip()
    tri = triage(text, weeks)
    if tri["urgent"]:
        self_harm = any(s["id"] == "self_harm" for s in tri["signs"])
        key = "self_harm" if self_harm else ("emergency" if tri["priority"] == "emergency" else "high")
        return {"type": "urgent", "topic": None, "title": None, "text": URGENT[key][lang],
                "triage": tri, "related": []}

    scores: list[tuple[int, str]] = []
    for tid, topic in TOPICS.items():
        hits = sum(1 for kw in topic["keywords"] if _kw_hit(kw, text))
        if hits:
            scores.append((hits * topic["weight"], tid))
    scores.sort(reverse=True)
    # A bare greeting should not beat a real question.
    real = [s for s in scores if s[1] != "greeting"]
    pick = (real or scores)[0] if (real or scores) else None
    if not pick:
        return {"type": "fallback", "topic": None, "title": None, "text": FALLBACK[lang],
                "triage": tri, "related": []}
    tid = pick[1]
    related = [{"id": t, "title": TOPICS[t]["title"][lang], "question": TOPICS[t]["question"][lang]}
               for _, t in real if t != tid and TOPICS[t]["question"][lang]][:2]
    return {"type": "answer", "topic": tid, "title": TOPICS[tid]["title"][lang],
            "text": TOPICS[tid]["answer"][lang], "triage": tri if tri["signs"] else None, "related": related}
