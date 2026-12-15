"""Giọng nói → lõi: chuẩn hoá mã đơn từ transcript."""
from __future__ import annotations

import re

WORD2DIGIT = {"không": "0", "linh": "0", "một": "1", "mốt": "1", "hai": "2", "ba": "3", "bốn": "4",
              "tư": "4", "năm": "5", "lăm": "5", "sáu": "6", "bảy": "7", "bẩy": "7", "tám": "8", "chín": "9"}
FILLERS = {"à", "ừ", "ờ", "thì", "là", "số"}
_WRITTEN = re.compile(r"\b(dh)[\s\-]?(\d{3})\b", re.I)
_SPOKEN = re.compile(r"\bđê\s+hát\b", re.I)


def parse(transcript: str) -> dict:
    """Chỉ nhận đủ ba chữ số; nếu khách tự sửa, dùng mã sau cùng."""
    out = {"order_id": None, "confidence": 0.0, "evidence": "", "ask_back": True}
    candidates = [(m.start(), f"DH-{m.group(2)}", 0.95, m.group(0)) for m in _WRITTEN.finditer(transcript)]
    for prefix in _SPOKEN.finditer(transcript):
        digits = []
        tail = transcript[prefix.end():]
        for token in re.finditer(r"[^\s,.!?;:]+", tail):
            word = token.group(0).lower()
            if word in WORD2DIGIT:
                digits.append(WORD2DIGIT[word])
            elif word not in FILLERS:
                break
            if len(digits) == 3:
                end = prefix.end() + token.end()
                candidates.append((prefix.start(), "DH-" + "".join(digits), 0.8, transcript[prefix.start():end]))
                break
    if candidates:
        _, oid, confidence, evidence = max(candidates, key=lambda candidate: candidate[0])
        out.update(order_id=oid, confidence=confidence, evidence=evidence, ask_back=False)
    return out
