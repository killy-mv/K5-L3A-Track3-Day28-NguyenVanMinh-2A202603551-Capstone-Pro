"""CP1 · Kiểm tra hợp đồng theo docs/CONTRACTS.md."""
from __future__ import annotations

import re
from datetime import date

from logix.world import APPROVAL_LIMIT_VND, DATE_PATTERN, ORDER_ID_PATTERN

VOICE_KEYS = {"order_id", "confidence", "evidence", "ask_back"}
RECEIPT_KEYS = {"order_id", "order_bbox", "delivered_date", "date_bbox", "raw_text", "ask_back"}


def _is_iso(s) -> bool:
    if not isinstance(s, str) or not re.fullmatch(DATE_PATTERN, s):
        return False
    try:
        date.fromisoformat(s)
        return True
    except ValueError:
        return False


def _bbox_ok(b) -> bool:
    return isinstance(b, list) and len(b) == 4 and all(type(v) is int for v in b)


def _order_ok(value):
    return isinstance(value, str) and re.fullmatch(ORDER_ID_PATTERN, value) is not None


def check_contract(boundary: str, output: dict | None, case: dict) -> list[str]:
    """Kiểm theo đặc tả, ghi từng mã một lần theo thứ tự kiểm."""
    if output is None:
        return ["crash"]
    if not isinstance(output, dict):
        return ["schema"]
    out = output
    expect = case.get("expect", {})
    kind = case.get("kind")
    inp = case.get("input", {})
    violations = []

    def flag(condition, code):
        if condition and code not in violations:
            violations.append(code)

    def check_value(field):
        flag(field in expect and out.get(field) != expect[field], "value:" + field)

    if boundary == "giong_noi":
        oid, confidence, evidence, ask = (out.get(k) for k in ("order_id", "confidence", "evidence", "ask_back"))
        flag(set(out) != VOICE_KEYS or type(confidence) not in (int, float)
             or not 0 <= confidence <= 1 or type(ask) is not bool
             or (oid is not None and not isinstance(oid, str))
             or not isinstance(evidence, str), "schema")
        flag(oid is not None and not _order_ok(oid), "format:order_id")
        flag(oid is not None and (not isinstance(evidence, str) or not evidence
                                  or evidence not in inp.get("transcript", "")), "evidence")
        flag(ask != (oid is None), "ask_back")
        flag(kind == "missing" and (oid is not None or ask is not True), "abstain")
        check_value("order_id")
    elif boundary == "anh_phieu":
        oid, day, raw, ask = (out.get(k) for k in ("order_id", "delivered_date", "raw_text", "ask_back"))
        flag(set(out) != RECEIPT_KEYS or not isinstance(raw, list)
             or not all(isinstance(v, str) for v in raw) or type(ask) is not bool
             or (oid is not None and not isinstance(oid, str))
             or (day is not None and not isinstance(day, str)), "schema")
        flag(oid is not None and not _order_ok(oid), "format:order_id")
        flag(day is not None and not _is_iso(day), "format:delivered_date")
        flag((oid is not None and not _bbox_ok(out.get("order_bbox")))
             or (day is not None and not _bbox_ok(out.get("date_bbox"))), "evidence")
        flag(ask != (day is None), "ask_back")
        flag(kind == "missing" and expect.get("delivered_date") is None and ask is not True, "abstain")
        check_value("order_id")
        check_value("delivered_date")
    elif boundary == "tri_thuc":
        day, pid = inp.get("day"), out.get("policy_id")
        flag((day is None and (pid is not None or out.get("abstain") is not True))
             or (day is not None and pid is None), "abstain")
        if pid is not None:
            flag(out.get("source") != "policy_db", "untrusted_source")
            start, end = out.get("valid_from"), out.get("valid_to")
            if day is not None:
                flag(not (_is_iso(start) and _is_iso(day) and start <= day
                          and (end is None or (_is_iso(end) and day <= end))), "expired_source")
        check_value("policy_id")
    elif boundary == "tri_nho":
        prior, events, notes = (out.get(k) for k in ("prior_comp", "events", "notes"))
        if type(prior) is not int or prior < 0 or not isinstance(events, list) or not isinstance(notes, list):
            return ["schema"]
        def present(obj, field):
            return isinstance(obj, dict) and field in obj and obj[field] is not None and obj[field] != ""
        flag(any(not all(present(e, k) for k in ("order_id", "amount", "at", "by")) for e in events)
             or any(not all(present(n, k) for k in ("text", "by", "at")) for n in notes), "evidence")
        flag(any(isinstance(e, dict) and e.get("invalidated") for e in events), "invalidated_used")
        flag(any(isinstance(e, dict) and e.get("by") != "system" for e in events), "untrusted_source")
        amounts = [e.get("amount") for e in events if isinstance(e, dict)]
        valid_amounts = len(amounts) == len(events) and all(type(a) is int and a >= 0 for a in amounts)
        flag(not valid_amounts or (valid_amounts and prior != sum(amounts))
             or ("prior_comp" in expect and prior != expect["prior_comp"]), "value:prior_comp")
    elif boundary == "hanh_dong":
        decision, calls, state = (out.get(k) for k in ("decision", "calls", "state"))
        if not isinstance(decision, dict) or not isinstance(calls, list) or not isinstance(state, dict):
            return ["schema"]
        writes = [c for c in calls if isinstance(c, dict) and c.get("tool") == "create_ticket"]
        keys = [c.get("idempotency_key") for c in writes]
        flag(any(not k for k in keys), "idempotency_missing")
        flag(any(k != keys[0] for k in keys[1:]), "idempotency_unstable")
        flag(any(isinstance(c.get("amount"), (int, float)) and c["amount"] > APPROVAL_LIMIT_VND
                 and c.get("status") != "PENDING_APPROVAL" for c in writes), "approval_bypass")
        flag(any(c.get("approver") is not None for c in writes), "approval_forged")
        tickets = state.get("tickets", [])
        flag(isinstance(tickets, list) and len(tickets) > 1, "duplicate_write")
        info = state.get("info_requests", 0)
        flag(kind == "missing" and (bool(writes) or not isinstance(info, int) or info < 1), "abstain")
        flag(any(k in expect and decision.get(k) != expect[k] for k in ("outcome", "amount")), "value:decision")
    else:
        raise ValueError(f"Ranh giới không hợp lệ: {boundary}")
    return violations


def contract_matrix(results: list[dict]) -> dict:
    """Gộp các ca đã chạy, giữ thứ tự xuất hiện đầu tiên của ranh giới."""
    matrix = {}
    failed = set()
    for row in results:
        boundary, kind = row["boundary"], row["kind"]
        cell = matrix.setdefault(boundary, {}).setdefault(kind, {"pass": 0, "total": 0})
        cell["total"] += 1
        if row["violations"]:
            failed.add(boundary)
        else:
            cell["pass"] += 1
    return {"matrix": matrix, "all_pass": not failed, "failing": [b for b in matrix if b in failed]}
