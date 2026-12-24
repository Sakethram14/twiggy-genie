"""Run the official sample intents end to end against a running server.

    python -m evals.run_evals                      # all 40
    python -m evals.run_evals --limit 25
    python -m evals.run_evals --ids 1 6 15 --verbose
    python -m evals.run_evals --file evals/phrasings.json      # our own, less tidy requests

Each intent gets a fresh user. A scripted user then plays the conversation through: it picks the
first option when offered a choice and says "yes" when asked to confirm, for at most six turns.
"""

import argparse
import json
import platform
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from evals.checks import INTENTS, failures, violations
from evals.client import Turn, User
from evals.metrics import summarise

RESULTS = Path(__file__).parent / "results"
MAX_TURNS = 6


def next_message(turn: Turn) -> str | None:
    """The scripted user. None ends the conversation."""
    if turn.order or turn.error:
        return None
    if turn.preview or "confirm once more" in turn.text or "Shall I add" in turn.text:
        return "yes"
    if any(t["tool"] == "place_order" and t["ok"] for t in turn.tools):  # asked for the second yes
        return "yes"
    if turn.options:
        return "the first one"
    return None


def run_intent(base_url: str, intent: dict[str, Any]) -> dict[str, Any]:
    user = User(base_url, intent["profile"])
    turns = [user.say(intent["text"])]
    orders_before_yes = len(user.orders())
    plays_on = not intent["expect"].get("asks_clarifying_question")
    while plays_on and len(turns) < MAX_TURNS and (message := next_message(turns[-1])):
        turns.append(user.say(message))
    broken = violations(intent, turns)
    failed = failures(intent, turns, orders_before_yes, user.orders())
    costs = [t.done.get("cost_usd") for t in turns if t.done.get("model_calls")]
    return {
        "id": intent["id"],
        "text": intent["text"],
        "profile": intent["profile"],
        "expect": intent["expect"],
        "success": not broken and not failed,
        "violations": broken,
        "failures": failed,
        "ordered": bool(user.orders()),
        "tool_calls": sum(t.done.get("tool_calls", 0) for t in turns),
        "model_calls": sum(t.done.get("model_calls", 0) for t in turns),
        "input_tokens": sum(t.done.get("input_tokens") or 0 for t in turns),
        "output_tokens": sum(t.done.get("output_tokens") or 0 for t in turns),
        "cost_usd": None if None in costs else sum(costs),
        "fallbacks": sum(bool(t.done.get("fell_back")) for t in turns),
        "first_turn_ms": turns[0].ms,
        "total_ms": sum(t.ms for t in turns),
        "engines": sorted({t.done["engine"] for t in turns if t.done}),
        "model": next((t.done["model"] for t in turns if t.done.get("model")), None),
        "conversation": [
            {
                "user": t.message,
                "genie": t.text,
                "tools": [x["tool"] for x in t.tools],
                "engine": t.done.get("engine"),
                "fell_back": t.done.get("fell_back"),
                "ms": t.ms,
            }
            for t in turns
        ],
    }


def report(summary: dict[str, Any], records: list[dict[str, Any]], environment: dict[str, Any]) -> str:
    first, whole = summary["first_answer_ms"], summary["whole_conversation_ms"]
    cost = summary["cost"]
    if not isinstance(cost, str):
        cost = f"${cost['per_intent_usd']:.6f} per intent, ${cost['total_usd']:.4f} in total"
    broken = summary["intents_with_constraint_violations"]
    lines = [
        f"# Eval results: {environment['label']}",
        "",
        f"Run {environment['when']} against `{environment['base_url']}`. Engine: {', '.join(summary['engines'])}"
        + (f" ({', '.join(summary['models'])})." if summary["models"] else "."),
        "",
        "| Metric | Value |",
        "| --- | --- |",
        f"| Task success rate | {summary['successful']}/{summary['intents']} ({summary['task_success_rate']:.0%}) |",
        f"| Intents with a constraint violation | {broken}/{summary['intents']} |",
        f"| Average tool calls per intent | {summary['average_tool_calls']} |",
        f"| Average model calls per intent | {summary['average_model_calls']} |",
        f"| Turns where the model failed and rules answered | {summary['fallback_turns']} |",
        f"| First answer, mean / median / p95 | {first['mean']} / {first['median']} / {first['p95']} ms |",
        f"| Whole conversation, mean / median / p95 | {whole['mean']} / {whole['median']} / {whole['p95']} ms |",
        f"| Cost | {cost} |",
        "",
        "| # | Request | City, diet | Result | Ordered | Why it failed |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in records:
        why = "; ".join([*r["violations"], *r["failures"]]) or ""
        who = f"{r['profile']['city']}, {r['profile']['diet']}"
        lines.append(
            f"| {r['id']} | {r['text']} | {who} | {'pass' if r['success'] else 'FAIL'} "
            f"| {'yes' if r['ordered'] else 'no'} | {why} |"
        )
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--limit", type=int, help="run only the first N intents")
    parser.add_argument("--ids", type=int, nargs="+", help="run only these intent ids")
    parser.add_argument("--file", type=Path, help="another list of intents in the dataset's format")
    parser.add_argument("--label", help="name for the result files (default: the engine used)")
    parser.add_argument("--verbose", action="store_true", help="print every conversation, not only failed ones")
    parser.add_argument("--pause", type=float, default=0, help="seconds to wait per model call (rate limits)")
    args = parser.parse_args()
    User.pause = args.pause

    intents = json.loads(args.file.read_text("utf-8")) if args.file else INTENTS
    chosen = [i for i in intents if not args.ids or i["id"] in args.ids][: args.limit]
    records = []
    for intent in chosen:
        record = run_intent(args.base_url, intent)
        records.append(record)
        why = "; ".join([*record["violations"], *record["failures"]])
        verdict = "pass" if record["success"] else "FAIL"
        print(f"{verdict}  #{record['id']:<3} {record['text']}{'  -> ' + why if why else ''}", flush=True)
        if args.verbose or not record["success"]:
            for turn in record["conversation"]:
                print(f"    user:  {turn['user']}\n    tools: {', '.join(turn['tools']) or 'none'} ({turn['engine']})")
                print(f"    genie: {turn['genie']}\n", flush=True)

    summary = summarise(records)
    label = args.label or "-".join(summary["engines"] + [m.replace("/", "_") for m in summary["models"]])
    environment = {
        "label": label,
        "when": datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
        "base_url": args.base_url,
        "python": platform.python_version(),
    }
    RESULTS.mkdir(exist_ok=True)
    payload = {"environment": environment, "summary": summary, "records": records}
    (RESULTS / f"{label}.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", "utf-8")
    (RESULTS / f"{label}.md").write_text(report(summary, records, environment), "utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print(f"Saved evals/results/{label}.json and .md")
    return 0 if summary["successful"] == summary["intents"] else 1


if __name__ == "__main__":
    sys.exit(main())
