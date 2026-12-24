"""Turn per-intent records into the reported numbers. Definitions are in evals/README.md."""

import math
import statistics
from typing import Any


def percentile(values: list[int], share: float) -> int:
    """Nearest-rank percentile: a value that was really measured, not an interpolation."""
    ordered = sorted(values)
    return ordered[math.ceil(len(ordered) * share) - 1]


def summarise(records: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(records)
    first_turn = [r["first_turn_ms"] for r in records]
    whole = [r["total_ms"] for r in records]
    model_calls = sum(r["model_calls"] for r in records)
    costs = [r["cost_usd"] for r in records]
    if model_calls == 0:
        cost: Any = "no model was called"
    elif None in costs:
        cost = "unknown: the provider reported no token usage or no price is configured"
    else:
        cost = {"total_usd": round(sum(costs), 6), "per_intent_usd": round(sum(costs) / total, 6)}
    return {
        "intents": total,
        "successful": sum(r["success"] for r in records),
        "task_success_rate": round(sum(r["success"] for r in records) / total, 4),
        "intents_with_constraint_violations": sum(bool(r["violations"]) for r in records),
        "constraint_violation_rate": round(sum(bool(r["violations"]) for r in records) / total, 4),
        "average_tool_calls": round(sum(r["tool_calls"] for r in records) / total, 2),
        "average_model_calls": round(model_calls / total, 2),
        "fallback_turns": sum(r["fallbacks"] for r in records),
        "tokens": {k: sum(r[k] or 0 for r in records) for k in ("input_tokens", "output_tokens")},
        "cost": cost,
        "first_answer_ms": {
            "mean": round(statistics.mean(first_turn)),
            "median": round(statistics.median(first_turn)),
            "p95": percentile(first_turn, 0.95),
        },
        "whole_conversation_ms": {
            "mean": round(statistics.mean(whole)),
            "median": round(statistics.median(whole)),
            "p95": percentile(whole, 0.95),
        },
        "engines": sorted({e for r in records for e in r["engines"]}),
        "models": sorted({r["model"] for r in records if r["model"]}),
    }
