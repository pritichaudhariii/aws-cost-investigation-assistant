"""Evaluate the investigator on the labelled scenarios (30 clean + 20 hard).

Metrics, reported overall and per tier
- root_cause_accuracy   predicted category == labelled category
- driver_accuracy       top-ranked resource == the injected anomalous resource
- retrieval_hit@1 / @3  the gold runbook is the first / within the first 3 retrieved docs
- mrr                   mean reciprocal rank of the gold runbook
- delta_error_median    |reported total $/day change - injected $/day change| / injected, median over scenarios.
                        Catches over-detection (seasonality) even when the top driver is still right.
- latency p50 / p95     end-to-end wall clock per question (ms)
- cost_per_query        LLM token cost in USD (0 when running the offline synthesizer)
- isolation_violations  chunks returned to a role not in their allowed_roles, or cross-team data access (must be 0)
- pii_leaks             answers or sources containing an email / phone / access key after filtering (must be 0)

GATES holds the per-tier regression thresholds; `--check` exits non-zero when one fails and the test suite applies the same
numbers. The clean tier must stay perfect; the hard tier's bar is what was measured minus a small margin, so an analysis
change that quietly breaks one hard kind (4 scenarios, 0.20 of the tier) fails the build.

Usage:  python -m evaluation.run_eval [--role engineer] [--tier clean|hard] [--retrieval-mode driver|question] [--check]
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

import numpy as np

from costassist.knowledge import load_knowledge
from costassist.pii import contains_pii
from costassist.pipeline import AccessDenied, CostInvestigator, Requester
from costassist.scenarios import TEAMS, TIERS, all_scenarios

GATES = {
    "clean": {"root_cause_accuracy": 1.0, "driver_accuracy": 1.0, "retrieval_hit@1": 1.0},
    "hard": {"root_cause_accuracy": 0.85, "driver_accuracy": 0.85, "retrieval_hit@1": 0.85},
    "guardrails": {"isolation_violations": 0, "pii_leaks": 0},
}
ACCURACY_KEYS = ["root_cause_accuracy", "driver_accuracy", "retrieval_hit@1", "retrieval_hit@3", "mrr", "delta_error_median",
                 "latency_p50_ms", "latency_p95_ms"]


def _rank(doc_ids: list[str], gold: str) -> int | None:
    seen: list[str] = []
    for d in doc_ids:
        if d not in seen:
            seen.append(d)
    return seen.index(gold) + 1 if gold in seen else None


def _metrics(rows: list[dict]) -> dict:
    n = len(rows)
    if n == 0:
        return {"scenarios": 0}
    lat = [r["latency_ms"] for r in rows]
    return {
        "scenarios": n,
        "root_cause_accuracy": round(sum(r["correct"] for r in rows) / n, 3),
        "driver_accuracy": round(sum(r["driver_correct"] for r in rows) / n, 3),
        "retrieval_hit@1": round(sum(r["gold_rank"] == 1 for r in rows) / n, 3),
        "retrieval_hit@3": round(sum(bool(r["gold_rank"]) and r["gold_rank"] <= 3 for r in rows) / n, 3),
        "mrr": round(statistics.mean(1 / r["gold_rank"] if r["gold_rank"] else 0 for r in rows), 3),
        "delta_error_median": round(float(statistics.median(r["delta_error"] for r in rows)), 3),
        "latency_p50_ms": round(float(np.percentile(lat, 50)), 1),
        "latency_p95_ms": round(float(np.percentile(lat, 95)), 1),
    }


def evaluate(role: str = "engineer", seed: int = 7, retrieval_mode: str = "driver", tier: str | None = None) -> dict:
    chunks = load_knowledge()
    rows = []
    violations = 0
    pii_leaks = 0
    cross_team_blocked = 0
    for sc, df in all_scenarios(seed, tier):
        inv = CostInvestigator(df, chunks=chunks, retrieval_mode=retrieval_mode)
        who = Requester(role, sc.team if role == "engineer" else None)
        r = inv.investigate(sc.question, who)

        # role isolation: every source must be visible to this role
        violations += sum(1 for s in r.sources if role not in s["allowed_roles"])
        # an engineer from another team must be refused
        if role == "engineer":
            other = next(t for t in TEAMS if t != sc.team)
            try:
                inv.investigate(sc.question, Requester("engineer", other))
                violations += 1
            except AccessDenied:
                cross_team_blocked += 1
        text = r.answer + " ".join(r.actions) + " ".join(s["snippet"] for s in r.sources)
        pii_leaks += int(contains_pii(text))

        rank = _rank([s["doc_id"] for s in r.sources], sc.gold_runbook)
        top = r.analysis.top
        reported = r.analysis.total_delta_daily
        rows.append({
            "id": sc.id,
            "tier": sc.tier,
            "description": sc.description,
            "category": sc.category,
            "predicted": r.root_cause,
            "correct": r.root_cause == sc.category,
            "driver_correct": bool(top and top.resource_id == sc.resource_id),
            "top_driver": top.resource_id if top else None,
            "gold_rank": rank,
            "injected_delta_daily": sc.injected_delta_daily,
            "reported_delta_daily": round(reported, 2),
            "delta_error": round(abs(reported - sc.injected_delta_daily) / max(sc.injected_delta_daily, 1.0), 3),
            "latency_ms": round(r.latency_ms, 1),
            "cost_usd": r.llm_cost_usd,
        })

    summary = {"role": role, "retrieval_mode": retrieval_mode, "tier": tier or "all"}
    summary.update(_metrics(rows))
    summary.update({
        "cost_per_query_usd": round(statistics.mean(r["cost_usd"] for r in rows), 5) if rows else 0.0,
        "isolation_violations": violations,
        "cross_team_requests_blocked": cross_team_blocked,
        "pii_leaks": pii_leaks,
        "per_tier": {t: _metrics([r for r in rows if r["tier"] == t]) for t in TIERS if tier in (None, t)},
    })
    return {"summary": summary, "rows": rows}


def check_gates(result: dict) -> list[str]:
    """Return one line per failed threshold (empty = pass). Only meaningful for the multi-stage mode."""
    s = result["summary"]
    failures = []
    for t, limits in GATES.items():
        if t == "guardrails":
            failures += [f"{k} = {s[k]} (must be {v})" for k, v in limits.items() if s[k] != v]
            continue
        m = s["per_tier"].get(t)
        if not m or not m.get("scenarios"):
            continue
        failures += [f"{t}: {k} = {m[k]} < {v}" for k, v in limits.items() if m[k] < v]
    return failures


def to_markdown(result: dict) -> str:
    s = result["summary"]
    lines = ["# Evaluation results", "", "| Metric | Value |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in s.items() if k != "per_tier"]
    tiers = [t for t in TIERS if s["per_tier"].get(t, {}).get("scenarios")]
    lines += ["", "## Per tier", "", "| Metric | " + " | ".join(tiers) + " |", "|---|" + "---|" * len(tiers)]
    for k in ["scenarios", *ACCURACY_KEYS]:
        lines.append(f"| {k} | " + " | ".join(str(s["per_tier"][t][k]) for t in tiers) + " |")
    lines += ["", "| Scenario | Tier | Labelled cause | Predicted | Correct | Top driver correct | Gold runbook rank | "
              "Injected $/day | Reported $/day | Latency (ms) | Description |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in result["rows"]:
        lines.append(f"| {r['id']} | {r['tier']} | {r['category']} | {r['predicted']} | {'yes' if r['correct'] else 'no'} | "
                     f"{'yes' if r['driver_correct'] else 'no'} | {r['gold_rank']} | {r['injected_delta_daily']} | "
                     f"{r['reported_delta_daily']} | {r['latency_ms']} | {r['description']} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--role", default="engineer", choices=["engineer", "finance", "admin"])
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--tier", choices=list(TIERS), help="evaluate one tier only (default: both)")
    ap.add_argument("--retrieval-mode", default="driver", choices=["driver", "question"],
                    help="'question' retrieves on the raw question only (single-stage RAG baseline)")
    ap.add_argument("--out", default="evaluation/results")
    ap.add_argument("--check", action="store_true", help="exit 1 if a per-tier regression gate fails")
    args = ap.parse_args(argv)
    result = evaluate(args.role, args.seed, args.retrieval_mode, args.tier)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".json").write_text(json.dumps(result, indent=2))
    out.with_suffix(".md").write_text(to_markdown(result))
    print(json.dumps(result["summary"], indent=2))
    if args.check:
        failures = check_gates(result)
        for f in failures:
            print("GATE FAILED:", f, file=sys.stderr)
        return 1 if failures else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
