"""Indicative government-scheme eligibility checker for pregnant women (India / Maharashtra).

Only eligibility *signals* are returned (likely / maybe / not_likely + reason codes).
Texts live in the frontend translation files. Rules change, so the UI always tells the
mother to confirm with her ASHA/ANM or the local health office.
"""
from __future__ import annotations

from typing import Any


def check_schemes(age: int, live_births: int, category: str, govt_employee: bool,
                  delivery_plan: str) -> dict[str, Any]:
    results = []

    # JSSK: free services at public health facilities for every pregnant woman.
    if delivery_plan == "govt":
        results.append({"id": "jssk", "status": "likely", "reasons": ["jssk_public"]})
    elif delivery_plan == "undecided":
        results.append({"id": "jssk", "status": "maybe", "reasons": ["jssk_choose_public"]})
    else:
        results.append({"id": "jssk", "status": "not_likely", "reasons": ["jssk_public_only"]})

    # JSY (Maharashtra is a "high performing" state: BPL / SC / ST women, 19+, up to two live births).
    reasons, status = [], "likely"
    if category == "general":
        status = "not_likely"
        reasons.append("jy_category")
    else:
        reasons.append("jy_category_ok")
    if age < 19:
        status = "maybe" if status == "likely" else status
        reasons.append("jy_age")
    if live_births >= 2:
        status = "not_likely"
        reasons.append("jy_births")
    if delivery_plan == "undecided" and status == "likely":
        status = "maybe"
        reasons.append("jy_choose_facility")
    elif delivery_plan in ("private", "home") and status != "not_likely":
        status = "maybe"
        reasons.append("jy_facility")
    results.append({"id": "jsy", "status": status, "reasons": reasons})

    # PMMVY: cash support, mainly for the first living child; not for paid-maternity-leave employees.
    reasons, status = [], "likely"
    if govt_employee:
        status = "not_likely"
        reasons.append("pmmvy_employee")
    if age < 19:
        status = "maybe" if status == "likely" else status
        reasons.append("pmmvy_age")
    if live_births == 0:
        reasons.append("pmmvy_first")
    elif live_births == 1:
        status = "maybe" if status == "likely" else status
        reasons.append("pmmvy_second")
    else:
        status = "not_likely"
        reasons.append("pmmvy_births")
    results.append({"id": "pmmvy", "status": status, "reasons": reasons})

    # PMSMA: free check-up on the 9th of every month at government facilities.
    results.append({"id": "pmsma", "status": "likely", "reasons": ["pmsma_all"]})

    documents = ["aadhaar", "bank", "mcp_card", "pregnancy_registration"]
    if category in ("bpl", "sc_st"):
        documents.append("category_proof")
    return {"schemes": results, "documents": documents}
