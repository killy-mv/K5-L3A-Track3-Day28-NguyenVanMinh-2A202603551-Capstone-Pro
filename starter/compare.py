"""CP4 · So sánh có cặp trên manifest cố định."""
from __future__ import annotations

from math import comb


def paired_table(before: dict[str, bool], after: dict[str, bool]) -> dict[str, int]:
    table = dict.fromkeys(("both_pass", "both_fail", "fixed", "broken"), 0)
    for cid in before.keys() & after.keys():
        b, a = before[cid], after[cid]
        key = ("both_pass" if b else "fixed") if a else ("broken" if b else "both_fail")
        table[key] += 1
    return table


def mcnemar_exact_p(fixed: int, broken: int) -> float:
    n = fixed + broken
    if not n:
        return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(fixed, broken) + 1)) / (2 ** n))


def same_manifest(sha_before: str, sha_after: str, frozen_sha: str) -> bool:
    return sha_before.strip() == sha_after.strip() == frozen_sha.strip()


def compare_runs(before: dict, after: dict, sha_before: str, sha_after: str, frozen_sha: str) -> dict:
    b, a = before["case_pass_hat_k"], after["case_pass_hat_k"]
    paired = paired_table(b, a)
    return {
        "same_manifest": same_manifest(sha_before, sha_after, frozen_sha),
        "paired": paired,
        "mcnemar_p": round(mcnemar_exact_p(paired["fixed"], paired["broken"]), 6),
        "delta_pass_hat_k": round(after["pass_hat_k"] - before["pass_hat_k"], 4),
        "delta_cost_per_solved_vnd": round(after["cost_per_solved_vnd"] - before["cost_per_solved_vnd"], 4),
        "regressed_cases": sorted(cid for cid in b.keys() & a.keys() if b[cid] and not a[cid]),
    }
