"""Explainable danger-sign triage for pregnancy messages (English / Hindi / Marathi).

This is a transparent NLP rule engine, NOT a diagnosis. It reads free text, finds
pregnancy danger signs (based on commonly published maternal danger-sign lists),
applies simple negation handling, combines signs and returns a *suggested*
priority with the exact signs that triggered it. A nurse always makes the final call.
"""
from __future__ import annotations

import re
from typing import Any, Optional

ORDER = {"routine": 0, "medium": 1, "high": 2, "emergency": 3}
_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

# sev: base severity. neg: apply negation check ("no bleeding" / "खून नहीं").
SIGNS: dict[str, dict[str, Any]] = {
    "heavy_bleeding": {"sev": "emergency", "neg": True, "pats": [
        r"(heavy|severe|a lot of|too much|profuse|lots of)\s+(vaginal\s+)?(bleeding|blood)",
        r"bleeding\s+(a lot|heavily|won'?t stop|is heavy|too much)",
        r"soaking\s+(through\s+)?(a\s+)?(pad|pads|cloth)",
        r"(बहुत|ज्यादा|ज़्यादा|अधिक|भारी)\s*(खून|रक्तस्राव|रक्तस्त्राव|ब्लीडिंग)",
        r"(खून|रक्तस्राव)\s*(बहुत|ज्यादा|ज़्यादा|अधिक)",
        r"(खूप|जास्त|भरपूर)\s*(रक्तस्राव|रक्तस्त्राव|रक्त|ब्लीडिंग)",
        r"(रक्तस्राव|रक्तस्त्राव|ब्लीडिंग)\s*(खूप|जास्त)",
    ]},
    "bleeding": {"sev": "high", "neg": True, "pats": [
        r"\bbleeding\b", r"\bblood\b.{0,15}(vagina|private|discharge|clot)", r"vaginal blood",
        r"\bspotting\b", r"blood clots?",
        r"खून\s*(आ|बह|निकल|गिर)", r"रक्तस्राव", r"रक्तस्त्राव", r"ब्लीडिंग", r"योनि.{0,10}खून",
        r"रक्त\s*(जात|येत|पडत)", r"योनी.{0,10}रक्त", r"स्पॉटिंग",
    ]},
    "convulsions": {"sev": "emergency", "neg": True, "pats": [
        r"convuls", r"\bseizures?\b", r"\bfits\b", r"\bfitting\b", r"shaking uncontrollably",
        r"दौरा", r"दौरे", r"झटके", r"मिर्गी", r"आकडी", r"फेफरे", r"झटका",
    ]},
    "unconscious": {"sev": "emergency", "neg": True, "pats": [
        r"unconscious", r"\bfainted\b", r"\bfainting\b", r"passed out", r"collapsed", r"not responding",
        r"बेहोश", r"बेहोशी", r"बेशुद्ध", r"चक्कर\s*खाकर\s*गिर", r"चक्कर\s*येऊन\s*पडल",
    ]},
    "breathing": {"sev": "emergency", "neg": False, "pats": [
        r"(difficulty|trouble|hard|struggl\w*|short(ness)?)\s*(of\s*|in\s*|to\s*)?breath",
        r"can'?t breathe", r"cannot breathe", r"breathless", r"chest pain",
        r"(सा[ंँ]स|श्वास)\s*(लेने\s*में\s*)?(तकलीफ|दिक्कत|फूल|नहीं\s*आ)", r"सीने\s*में\s*दर्द",
        r"(श्वास|दम)\s*(घेण्यास\s*)?(त्रास|लागत|कोंडत)", r"धाप\s*लाग", r"छातीत\s*(दुख|वेदना)",
    ]},
    "self_harm": {"sev": "emergency", "neg": True, "pats": [
        r"suicid", r"kill\s*my\s*self", r"want\s*to\s*die", r"end\s*my\s*life", r"(harm|hurt)\s*my\s*self",
        r"no\s*reason\s*to\s*live",
        r"आत्महत्या", r"मरना\s*चाहती", r"मर\s*जाना\s*चाहती", r"जीना\s*नहीं\s*चाहती", r"खुद\s*को\s*(नुकसान|खत्म|मार)",
        r"मरावेसे\s*वाट", r"जीव\s*द्यावासा", r"जगावेसे\s*वाटत\s*नाही", r"स्वतःला\s*(इजा|संपव)",
    ]},
    "severe_headache": {"sev": "high", "neg": True, "pats": [
        r"(severe|terrible|worst|splitting|intense|strong|very bad|unbearable)\s+head\s?ache",
        r"head\s?ache.{0,25}(severe|terrible|unbearable|won'?t go|not going|not getting better|very bad)",
        r"(तेज़?|बहुत|भयंकर|असहनीय)\s*(सिर|सर)\s*दर्द", r"(सिर|सर)\s*दर्द\s*(तेज|बहुत)",
        r"(तीव्र|खूप|जास्त|असह्य)\s*(डोकेदुखी|डोके\s*दुख|डोकं\s*दुख)", r"डोके\s*खूप\s*दुख",
    ]},
    "headache": {"sev": "medium", "neg": True, "pats": [
        r"head\s?ache", r"(सिर|सर)\s*दर्द", r"सिरदर्द", r"डोकेदुखी", r"डोके\s*दुख", r"डोकं\s*दुख",
    ]},
    "blurred_vision": {"sev": "high", "neg": True, "pats": [
        r"blur(red|ry)?\s*(vision|eyes?)", r"vision\s*(is\s*)?blur", r"seeing (spots|flashes|double)",
        r"can'?t see (clearly|properly)", r"flashing lights",
        r"धुंधला", r"धुंधली", r"धुंधल", r"आँखों\s*के\s*आगे\s*अंधेरा", r"आंखों\s*के\s*आगे\s*अंधेरा",
        r"अंधुक", r"धूसर", r"धुरकट", r"डोळ्यांसमोर\s*अंधार", r"डोळ्यां.{0,10}अंधारी",
    ]},
    "swelling": {"sev": "medium", "neg": True, "pats": [
        r"swell(ing|en)?\s*(of|in|on)?\s*(the\s*)?(face|hands?|fingers|eyes)", r"face\s*(is\s*)?swol", r"puffy\s*face",
        r"(चेहरे|हाथ|उंगली|आंख|आँख)\s*(पर|में|की|का)?\s*सूजन",
        r"(चेहऱ्यावर|चेहर्यावर|हातावर|बोटांना|डोळ्यां)\s*सूज",
    ]},
    "fetal_movement": {"sev": "high", "neg": False, "pats": [
        r"(reduced|less|decreased|no|stopped|absent|slow|lower|not much)\s*(fetal|foetal|baby'?s?|baby)?\s*(movement|movements|kicks?|kicking)",
        r"baby\s*(is\s*)?(not|hardly|barely|isn'?t|stopped)\s*(moving|kicking)",
        r"not\s*(feeling|feel)\s*(the\s*)?(baby|movement|kick)", r"(can'?t|cannot|don'?t)\s*feel\s*(the\s*)?(baby|movement|kicks?)",
        r"(बच्चे|बच्चा|शिशु|बेबी)\s*(की|का|ने)?\s*(हलचल|हरकत)\s*(कम|नहीं|बंद|महसूस नहीं)", r"(हलचल|हरकत)\s*(कम|बंद|नहीं)",
        r"(बच्चा|बच्चे|बेबी)\s*(नहीं|कम)\s*(हिल|लात)", r"(बच्चा|बच्चे|बेबी)\s*(हिल|हिलता|हिलती)\s*(नहीं|कम)", r"(लात|हलचल)\s*महसूस\s*नहीं",
        r"(बाळाची|बाळाच्या)\s*(हालचाल|हलचाल)\s*(कमी|नाही|थांबली|जाणवत)", r"(हालचाल|हलचाल)\s*(कमी|नाही|जाणवत\s*नाही|थांबली)",
        r"बाळ\s*(हलत|लाथ)\s*नाही", r"बाळ\s*कमी\s*हलत",
    ]},
    "water_leaking": {"sev": "high", "neg": False, "pats": [
        r"water\s*(has\s*|have\s*)?(broke|broken|leak|leaking|breaking)", r"waters?\s*broke",
        r"(leaking|leak)\s*(of\s*)?(fluid|water|liquid)", r"fluid\s*(is\s*)?(leaking|coming)", r"watery\s*discharge",
        r"पानी\s*(का\s*)?(रिस|टूट|निकल|बह|गिर)", r"(पानी की थैली|झिल्ली)\s*(फट|टूट)",
        r"पाणी\s*(गळ|फुट|येत|जात|वाह)", r"पाण्याची\s*(पिशवी|थैली)\s*फुट", r"योनी.{0,8}पाणी",
    ]},
    "labour_pain": {"sev": "high", "neg": True, "pats": [
        r"labou?r\s*(pain|pains|started|has started|signs)", r"contractions?", r"regular\s*pains?",
        r"pain\s*(coming|every)\s*\d+\s*min",
        r"प्रसव\s*(पीड़ा|दर्द|पीडा|शुरू|हो रहा)", r"संकुचन",
        r"प्रसूती\s*(वेदना|कळा)", r"कळा\s*(येत|सुरू)", r"वेणा", r"आकुंचन",
    ]},
    "severe_abdominal_pain": {"sev": "high", "neg": True, "pats": [
        r"(severe|sharp|terrible|unbearable|intense|strong|very bad)\s+(abdominal|stomach|belly|tummy|lower\s*abdomen)\s*pain",
        r"(stomach|abdominal|belly|tummy)\s*pain.{0,20}(severe|unbearable|very bad|sharp)",
        r"(पेट|पेडू)\s*(में)?\s*(बहुत|तेज़?|असहनीय)\s*दर्द", r"(तेज़?|असहनीय|बहुत)\s*पेट\s*दर्द",
        r"(पोटात|पोट)\s*(खूप|तीव्र|जोरात|असह्य)\s*(दुख|वेदना)", r"(तीव्र|खूप)\s*पोटदुखी",
    ]},
    "abdominal_pain": {"sev": "medium", "neg": True, "pats": [
        r"(stomach|abdominal|belly|tummy|lower\s*abdomen)\s*(pain|ache|cramp)", r"पेट\s*(में\s*)?(दर्द|ऐंठन)",
        r"पोट\s*दुख", r"पोटदुखी", r"पोटात\s*दुख",
    ]},
    "high_fever": {"sev": "high", "neg": True, "pats": [
        r"(high|very high|severe|persistent)\s*(fever|temperature)",
        r"fever.{0,25}(high|since \d+ days|for \d+ days|not going|chills)", r"\bchills\b",
        r"(तेज़?|बहुत)\s*बुखार", r"बुखार.{0,15}(तेज|कई दिन|\d+\s*दिन|कंपकंपी)", r"कंपकंपी",
        r"(खूप|तीव्र|जास्त)\s*(ताप|ताव)", r"थंडी\s*वाजून",
    ]},
    "fever": {"sev": "medium", "neg": True, "pats": [
        r"\bfever\b", r"high temperature", r"feverish", r"बुखार", r"ज्वर", r"ताप", r"ताव",
    ]},
    "vomiting_severe": {"sev": "high", "neg": False, "pats": [
        r"(severe|continuous|constant|persistent|non-?stop)\s*vomit",
        r"vomit\w*\s*(all\s*day|everything|non-?stop|continuously|and\s*(can'?t|cannot)\s*keep)",
        r"(can'?t|cannot)\s*keep\s*(any\s*)?(food|water|anything)\s*down",
        r"(लगातार|बहुत|तेज़?)\s*(उल्टी|उलटी|उल्टियां|उल्टियाँ)", r"(उल्टी|उलटी).{0,15}(रुक\s*नहीं|बंद\s*नहीं)",
        r"(सतत|खूप|जास्त)\s*उलट", r"उलट्या\s*थांबत\s*नाहीत",
    ]},
    "urinary": {"sev": "medium", "neg": True, "pats": [
        r"burning\s*(while|when|during|in|on)\s*(urinat|peeing|passing urine)", r"painful\s*urination", r"burning urine",
        r"(पेशाब|मूत्र)\s*(में|के\s*समय)?\s*जलन", r"पेशाब\s*करते\s*समय\s*दर्द",
        r"लघवी.{0,15}(जळजळ|जळ)", r"लघवीला\s*जळ",
    ]},
    "weakness": {"sev": "medium", "neg": True, "pats": [
        r"(very|extreme|extremely|so)\s*weak", r"weakness", r"\bpale\b", r"anaemi", r"anemi", r"tired all the time",
        r"always tired",
        r"कमजोरी", r"कमज़ोरी", r"कमज़ोर", r"कमजोर", r"खून\s*की\s*कमी", r"पीला\s*पन", r"थकान", r"थकावट",
        r"अशक्त", r"थकवा", r"रक्त\s*कमी", r"रक्ताल्पता", r"फिकट", r"ॲनिमिया", r"अॅनिमिया",
    ]},
    "dizziness": {"sev": "medium", "neg": True, "pats": [
        r"dizz", r"light-?headed", r"giddy", r"spinning", r"चक्कर", r"भोवळ", r"गरगरत",
    ]},
    "injury": {"sev": "high", "neg": True, "pats": [
        r"(fell|fall|fallen|slipped|accident|hit|kicked|injur\w+|trauma).{0,25}(belly|abdomen|stomach|tummy)",
        r"(belly|abdomen|stomach|tummy).{0,25}(injur|trauma|hit|fall)", r"fell down", r"had a fall",
        r"गिर\s*गई", r"गिर\s*पड़ी", r"पेट\s*पर\s*(चोट|मार|लगी)",
        r"पडले", r"पडल्या", r"पोटावर\s*(मार|लागल|इजा)",
    ]},
}

_NEG_BEFORE = re.compile(r"\b(no|not|without|never|don'?t|do not|didn'?t|haven'?t|hasn'?t|none)\b[^.,;!?]{0,18}$")
_NEG_AFTER = re.compile(r"^[^.,;!?।]{0,14}?(नहीं|नही|नाही|नाहीये|नको)")
_COMPILED = {sid: [re.compile(p, re.IGNORECASE) for p in spec["pats"]] for sid, spec in SIGNS.items()}
# A more specific sign hides its milder twin so a message is not double counted.
_SUPERSEDES = {"heavy_bleeding": "bleeding", "severe_headache": "headache",
               "severe_abdominal_pain": "abdominal_pain", "high_fever": "fever"}


def weeks_from_text(text: Optional[str]) -> Optional[int]:
    if not text:
        return None
    s = text.lower().translate(_DIGITS)
    m = re.search(r"(\d{1,2})\s*(weeks?|wks?|w\b|सप्ताह|हफ्ते|हफ़्ते|आठवडे|आठवड्य\w*)", s)
    if m:
        return min(int(m.group(1)), 44)
    m = re.search(r"(\d{1,2})\s*(months?|महीने|महिने|माह|महिन\w*)", s)
    if m:
        return min(int(round(int(m.group(1)) * 4.345)), 44)
    m = re.fullmatch(r"\s*(\d{1,2})\s*", s)
    if m and 1 <= int(m.group(1)) <= 42:
        return int(m.group(1))
    return None


def _is_negated(text: str, match: re.Match) -> bool:
    before = text[max(0, match.start() - 40):match.start()]
    after = text[match.end():match.end() + 25]
    return bool(_NEG_BEFORE.search(before) or _NEG_AFTER.search(after))


def triage(text: str, weeks: Optional[int] = None) -> dict[str, Any]:
    """Return a suggested priority + the signs that explain it."""
    clean = (text or "").lower().translate(_DIGITS)
    found: dict[str, dict[str, Any]] = {}
    for sid, spec in SIGNS.items():
        for rx in _COMPILED[sid]:
            hit = None
            for m in rx.finditer(clean):
                if spec["neg"] and _is_negated(clean, m):
                    continue
                hit = m
                break
            if hit:
                found[sid] = {"id": sid, "severity": spec["sev"], "text": clean[hit.start():hit.end()].strip()[:40]}
                break
    for strong, mild in _SUPERSEDES.items():
        if strong in found:
            found.pop(mild, None)

    # Stage-aware adjustment: leaking water or labour pain before 37 weeks is preterm.
    for sid in ("water_leaking", "labour_pain"):
        if sid in found and weeks is not None and weeks < 37:
            found[sid]["severity"] = "emergency"

    ids = set(found)
    combos: list[str] = []
    if ids & {"headache", "severe_headache"} and "blurred_vision" in ids:
        combos.append("preeclampsia_pattern")
    if ids & {"headache", "severe_headache"} and "swelling" in ids:
        combos.append("preeclampsia_pattern")
    combos = sorted(set(combos))

    levels = [ORDER[s["severity"]] for s in found.values()]
    top = max(levels, default=0)
    if "preeclampsia_pattern" in combos:
        top = max(top, ORDER["emergency"] if "blurred_vision" in ids else ORDER["high"])
    if sum(1 for s in found.values() if s["severity"] == "high") >= 2:
        top = max(top, ORDER["emergency"])
    if sum(1 for s in found.values() if s["severity"] == "medium") >= 3:
        top = max(top, ORDER["high"])
    priority = next(k for k, v in ORDER.items() if v == top)

    base = {"routine": 10, "medium": 40, "high": 70, "emergency": 90}[priority]
    score = min(99, base + 3 * min(3, max(0, len(found) - 1)))
    return {"priority": priority, "score": score, "signs": list(found.values()), "combos": combos,
            "weeks": weeks, "urgent": priority in ("high", "emergency")}
