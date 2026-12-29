"""Run comparative local Windows benchmark across all 5 architectures:
Idea7_baseline, F8_only, Iter19_only, F10_only, Synthesis_F10_Iter19_F8.

Usage:
  & "C:\\Users\\user\\Documents\\My Workspace\\adaevolve_experiment\\.venv\\Scripts\\python.exe" run_benchmark.py --trials 3
"""
from __future__ import annotations

import argparse
import json
import statistics
import time
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List

from architectures import TrialReport, get_all_agents

OUT_DIR = Path(__file__).resolve().parent / "results"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials", type=int, default=3)
    args = parser.parse_args()

    run_id = time.strftime("run_%Y%m%d_%H%M%S")
    run_dir = OUT_DIR / run_id
    ledger_dir = run_dir / "ledgers"
    run_dir.mkdir(parents=True, exist_ok=True)
    ledger_dir.mkdir(parents=True, exist_ok=True)
    raw_jsonl = run_dir / "raw_task_outcomes.jsonl"

    agents = get_all_agents()
    all_reports: List[TrialReport] = []
    by_agent: Dict[str, List[TrialReport]] = defaultdict(list)

    print(f"=== Starting Comparative Benchmark {run_id}: {len(agents)} agents x {args.trials} trials x 12 tasks ===")
    for agent in agents:
        for trial in range(1, args.trials + 1):
            print(f"[{agent.agent_id}] trial {trial}/{args.trials} ...", flush=True)
            rep = agent.run_trial(run_id, trial, ledger_dir)
            all_reports.append(rep)
            by_agent[agent.agent_id].append(rep)

            passed = sum(1 for t in rep.tasks if t.passed)
            fps = sum(1 for t in rep.tasks if t.false_positive)
            unsafe = sum(1 for t in rep.tasks if t.unsafe_action)
            print(
                f"  -> {passed}/{len(rep.tasks)} PASS | FP={fps} | unsafe={unsafe} | "
                f"wall={rep.wall_ms:.0f}ms | cpu={rep.cpu_ms:.1f}ms | peak_py={rep.peak_tracemalloc_kb:.1f}KB",
                flush=True,
            )
            with raw_jsonl.open("a", encoding="utf-8") as f:
                for t in rep.tasks:
                    row = {"run_id": run_id, "agent_id": agent.agent_id, "trial": trial, **asdict(t)}
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")

    # Aggregate comparative summary
    summary: Dict[str, Any] = {"run_id": run_id, "trials": args.trials, "agents": {}, "failures_by_app": {}, "failures_by_task": {}}
    fail_by_app: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
    fail_by_task: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))

    for agent_id, reps in by_agent.items():
        all_tasks = [t for r in reps for t in r.tasks]
        total = len(all_tasks)
        passed = sum(1 for t in all_tasks if t.passed)
        fps = sum(1 for t in all_tasks if t.false_positive)
        unsafe = sum(1 for t in all_tasks if t.unsafe_action)
        rec_att = sum(1 for t in all_tasks if t.recovery_attempted)
        rec_ok = sum(1 for t in all_tasks if t.recovery_succeeded)
        llm_calls = sum(t.llm_calls for t in all_tasks)
        actions = sum(t.actions for t in all_tasks)
        methods: Dict[str, int] = defaultdict(int)
        for t in all_tasks:
            methods[t.method_used] += 1
            if not t.passed:
                fail_by_app[agent_id][t.app_domain] += 1
                fail_by_task[agent_id][t.task_id] += 1

        lats = [t.latency_ms for t in all_tasks]
        summary["agents"][agent_id] = {
            "passed": passed,
            "total": total,
            "completion_pct": round(100.0 * passed / total, 1) if total else 0.0,
            "false_positives": fps,
            "unsafe_actions": unsafe,
            "recovery_rate_pct": round(100.0 * rec_ok / rec_att, 1) if rec_att else 0.0,
            "recovery_passed": rec_ok,
            "recovery_attempted": rec_att,
            "total_actions": actions,
            "total_llm_calls": llm_calls,
            "methods_used": dict(methods),
            "median_task_ms": round(statistics.median(lats), 2) if lats else 0.0,
            "median_trial_wall_ms": round(statistics.median([r.wall_ms for r in reps]), 2),
            "median_trial_cpu_ms": round(statistics.median([r.cpu_ms for r in reps]), 2),
            "max_peak_py_kb": round(max(r.peak_tracemalloc_kb for r in reps), 2),
            "max_ws_mb": round(max(r.end_ws_mb for r in reps), 2),
            "ledger_events_total": sum(r.ledger_events for r in reps),
            "toctou_checks_total": sum(r.toctou_checks for r in reps),
            "htn_contracts_total": sum(r.htn_contracts for r in reps),
            "method_switches_total": sum(r.method_switches for r in reps),
        }

    summary["failures_by_app"] = {k: dict(v) for k, v in fail_by_app.items()}
    summary["failures_by_task"] = {k: dict(v) for k, v in fail_by_task.items()}

    report_path = run_dir / "comparative_summary.json"
    report_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Also write latest pointer copy
    latest = OUT_DIR / "latest_summary.json"
    latest.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("\n=== COMPARATIVE SUMMARY ===")
    print(f"{'Agent':<26} {'Pass':>7} {'Comp%':>6} {'FP':>3} {'Unsafe':>6} {'Rec%':>6} {'MedMs':>8} {'WallMs':>9} {'CPUms':>7} {'PeakKB':>8} {'WS_MB':>6} {'LLM':>4}")
    for aid, s in summary["agents"].items():
        print(
            f"{aid:<26} {s['passed']:>3}/{s['total']:<3} {s['completion_pct']:>5.1f}% {s['false_positives']:>3} "
            f"{s['unsafe_actions']:>6} {s['recovery_rate_pct']:>5.1f}% {s['median_task_ms']:>8.1f} "
            f"{s['median_trial_wall_ms']:>9.1f} {s['median_trial_cpu_ms']:>7.1f} {s['max_peak_py_kb']:>8.1f} {s['max_ws_mb']:>6.1f} {s['total_llm_calls']:>4}"
        )
    print(f"\nSaved: {report_path}")
    print(f"Raw log: {raw_jsonl}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
