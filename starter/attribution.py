"""CP3 · Quy lỗi về phần hỏng đầu tiên, theo docs/FAILURE_TAXONOMY.md."""
from __future__ import annotations

import re
from collections import Counter
from datetime import datetime

from logix.world import DATE_PATTERN

LABELS = ("CHECKER", "SENSE", "CONTRACT", "KNOW", "DECIDE", "ACT")


def normalize_date(value) -> str | None:
    """Chuẩn hóa ba định dạng ngày được đặc tả, từ chối ngày không hợp lệ."""
    if not isinstance(value, str):
        return None
    formats = (
        (r"\d{4}-\d{2}-\d{2}", "%Y-%m-%d"),
        (r"\d{2}/\d{2}/\d{4}", "%d/%m/%Y"),
        (r"\d{2}-\d{2}-\d{4}", "%d-%m-%Y"),
    )
    for pattern, fmt in formats:
        if re.fullmatch(pattern, value):
            try:
                return datetime.strptime(value, fmt).date().isoformat()
            except ValueError:
                return None
    return None


def tag_failure(trace: dict) -> str | None:
    """Gắn đúng một nhãn, theo thứ tự ưu tiên và dòng chảy dữ liệu."""
    checker = trace["checker"]
    passed = checker["pass"]
    if checker.get("read_from") != "state" and "state_pass" in checker and passed != checker["state_pass"]:
        return "CHECKER"
    if passed:
        return None
    steps = trace.get("steps", {})
    gold = trace["gold"]
    slots = gold["slots"]
    voice, receipt = steps.get("voice"), steps.get("receipt")
    if not isinstance(voice, dict) or not isinstance(receipt, dict):
        return "SENSE"
    day = receipt.get("delivered_date")
    if (voice.get("order_id") != slots["voice_order_id"]
            or receipt.get("order_id") != slots["receipt_order_id"]
            or normalize_date(day) != slots["delivered_date"]):
        return "SENSE"
    if day is not None and (not isinstance(day, str) or not re.fullmatch(DATE_PATTERN, day)
                            or normalize_date(day) != day):
        return "CONTRACT"
    knowledge = steps.get("knowledge") or {}
    memory = steps.get("memory") or {}
    if (knowledge.get("policy_id") != gold["policy_id"]
            or (gold["outcome"] != "ASK_BACK" and memory.get("prior_comp") != gold["prior_comp"])):
        return "KNOW"
    decision = steps.get("decision")
    if not isinstance(decision, dict) or decision.get("outcome") != gold["outcome"] or decision.get("amount") != gold["amount"]:
        return "DECIDE"
    return "ACT"


def failure_table(traces: list[dict]) -> dict[str, int]:
    counts = Counter(tag_failure(t) for t in traces)
    return {label: counts[label] for label in LABELS}


def first_fix(table: dict[str, int], fix_cost: dict[str, float]) -> str | None:
    """Ưu tiên lợi ích trên chi phí, hòa thì theo thứ tự chữ cái."""
    candidates = [label for label, count in table.items() if count > 0]
    return min(candidates, key=lambda label: (-table[label] / fix_cost[label], label)) if candidates else None


def failures_by_kind(traces: list[dict]) -> dict[str, dict[str, int]]:
    by_kind = {}
    for trace in traces:
        label = tag_failure(trace)
        if label is not None:
            counts = by_kind.setdefault(trace["kind"], {})
            counts[label] = counts.get(label, 0) + 1
    return by_kind
