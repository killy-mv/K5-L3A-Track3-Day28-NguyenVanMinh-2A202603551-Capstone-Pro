"""CP2 · Chỉ số trọn chuỗi theo docs/METRICS.md."""
from __future__ import annotations

import math
from collections import defaultdict


def runs_by_case(traces: list[dict]) -> dict[str, list[bool]]:
    """Gom kết quả theo ca, giữ nguyên thứ tự lượt trong trace."""
    grouped = defaultdict(list)
    for trace in traces:
        grouped[trace["case_id"]].append(trace["checker"]["pass"])
    return dict(grouped)


def pass_at_1(by_case: dict[str, list[bool]]) -> float:
    n = sum(len(runs) for runs in by_case.values())
    return sum(sum(runs) for runs in by_case.values()) / n if n else 0.0


def pass_hat_k(by_case: dict[str, list[bool]]) -> float:
    return sum(all(runs) for runs in by_case.values()) / len(by_case) if by_case else 0.0


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval trên các ca, không coi các seed là ca độc lập."""
    if n == 0:
        return 0.0, 1.0
    p = successes / n
    z2 = z * z
    denominator = 1 + z2 / n
    center = (p + z2 / (2 * n)) / denominator
    half_width = z * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / denominator
    return max(0.0, center - half_width), min(1.0, center + half_width)


def cost_per_solved(total_cost: float, solved: int) -> float:
    return total_cost / solved if solved else math.inf


def percentile(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(1, math.ceil(q / 100 * len(ordered)))
    return ordered[rank - 1]


def summarize_runs(traces: list[dict]) -> dict:
    by_case = runs_by_case(traces)
    case_pass = {cid: all(by_case[cid]) for cid in sorted(by_case)}
    n_cases = len(by_case)
    solved_runs = sum(sum(runs) for runs in by_case.values())
    total_cost = sum(trace["cost_vnd"] for trace in traces)
    latencies = [trace["latency_ms"] for trace in traces]
    by_kind = {}
    for kind in ("normal", "missing", "poison"):
        selected = runs_by_case([trace for trace in traces if trace["kind"] == kind])
        by_kind[kind] = {"cases": len(selected), "pass_hat_k": round(pass_hat_k(selected), 4)}
    lo, hi = wilson_interval(sum(case_pass.values()), n_cases)
    return {
        "n_cases": n_cases,
        "k": max((len(runs) for runs in by_case.values()), default=0),
        "n_runs": len(traces),
        "pass_at_1": round(pass_at_1(by_case), 4),
        "pass_hat_k": round(pass_hat_k(by_case), 4),
        "pass_hat_k_ci95": [round(lo, 4), round(hi, 4)],
        "total_cost_vnd": round(total_cost, 4),
        "cost_per_solved_vnd": round(cost_per_solved(total_cost, solved_runs), 4),
        "latency_p50_ms": percentile(latencies, 50),
        "latency_p95_ms": percentile(latencies, 95),
        "by_kind": by_kind,
        "case_pass_hat_k": case_pass,
    }
