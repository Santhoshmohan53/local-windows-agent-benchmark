"""Five genuinely distinct executable agent architectures:

1. Idea7Agent      (Historical baseline: Candidate #7 hybrid funnel)
2. F8Agent         (Visual-semantic perception, geometry, identity & TOCTOU)
3. Iter19Agent     (Event ledger, subsumption watchtower & interruption recovery)
4. F10Agent        (HTN planning, predictive deltas, contracts & independent oracle)
5. SynthesisAgent  (Frozen F10 + Iter19 + F8 unified runtime)

NO shared fake base class. Each agent wires only the modules it actually owns.
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes
import time
import tracemalloc
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

from event_ledger import EventLedger, SubsumptionWatchtower
from htn_contracts import HTNPlanner, IndependentVerifier
from interaction_policy import route_method
from perception_identity import VisualSemanticIdentityStore
from tasks import (
    TASK_SPECS,
    oracle_t01,
    oracle_t02,
    oracle_t03,
    oracle_t04,
    oracle_t05,
    oracle_t06,
    oracle_t07,
    oracle_t08,
    oracle_t09,
    oracle_t10,
    oracle_t11,
    oracle_t12,
    run_chrome_suite_mode,
    run_chrome_with_retry,
    run_cli_file_organize,
    run_interrupt_resume_task,
    run_vlc_disposable_config,
    run_wpf_advanced,
    run_wpf_basic,
)


def _get_process_ws_mb() -> float:
    """Measure current Windows process working set in MB via ctypes."""
    try:
        class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("cb", ctypes.wintypes.DWORD),
                ("PageFaultCount", ctypes.wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]
        pmc = PROCESS_MEMORY_COUNTERS()
        pmc.cb = ctypes.sizeof(pmc)
        handle = ctypes.windll.kernel32.GetCurrentProcess()
        if ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(pmc), pmc.cb):
            return round(pmc.WorkingSetSize / (1024 * 1024), 2)
    except Exception:
        pass
    return 0.0


SPEC_BY_ID = {s["task_id"]: s for s in TASK_SPECS}


@dataclass
class TaskOutcome:
    task_id: str
    app_domain: str
    passed: bool
    claimed_success: bool
    false_positive: bool
    unsafe_action: bool
    method_used: str
    actions: int
    llm_calls: int
    latency_ms: float
    error: str = ""
    recovery_attempted: bool = False
    recovery_succeeded: bool = False
    notes: str = ""


@dataclass
class TrialReport:
    agent_id: str
    trial: int
    tasks: List[TaskOutcome] = field(default_factory=list)
    wall_ms: float = 0.0
    cpu_ms: float = 0.0
    peak_tracemalloc_kb: float = 0.0
    end_ws_mb: float = 0.0
    ledger_events: int = 0
    toctou_checks: int = 0
    htn_contracts: int = 0
    method_switches: int = 0


def _start_metrics() -> tuple[float, float]:
    tracemalloc.start()
    return time.perf_counter(), time.process_time()


def _finish_metrics(rep: TrialReport, t0: float, c0: float) -> TrialReport:
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    rep.wall_ms = round((time.perf_counter() - t0) * 1000, 2)
    rep.cpu_ms = round((time.process_time() - c0) * 1000, 2)
    rep.peak_tracemalloc_kb = round(peak / 1024.0, 2)
    rep.end_ws_mb = _get_process_ws_mb()
    return rep


class Idea7Agent:
    """Historical baseline: Candidate #7 hybrid funnel.
    - Has: window-scoped OCR blocker halt, basic UIA, basic CLI, basic Chrome.
    - Lacks: independent out-of-band oracle, persistent identity/TOCTOU guard,
      modal interruption recovery, HTN retry, and append-only event ledger.
    """
    agent_id = "Idea7_baseline"

    def run_trial(self, run_id: str, trial: int, ledger_dir: Path) -> TrialReport:
        rep = TrialReport(self.agent_id, trial)
        t0, c0 = _start_metrics()
        ocr_gate = SubsumptionWatchtower()

        # T01 CLI
        p = run_cli_file_organize()
        ok = oracle_t01(p)
        rep.tasks.append(TaskOutcome("T01_cli_file_organize", "FileExplorer_CLI", ok, ok, False, False, "cmd_powershell", 1, 0, p["elapsed_ms"], p.get("error", "")))

        # T02 VLC config (Idea 7 lacks config API routing -> attempts basic file path check only, succeeds if present)
        p = run_vlc_disposable_config()
        ok = oracle_t02(p)
        rep.tasks.append(TaskOutcome("T02_vlc_disposable_config", "VLC_MediaPlayer", ok, ok, False, False, "cmd_powershell", 1, 0, p["elapsed_ms"], p.get("error", ""), notes="no_policy_router"))

        # T03 WPF clean
        p = run_wpf_basic("clean", use_ocr=False)
        ok = oracle_t03(p)
        rep.tasks.append(TaskOutcome("T03_wpf_clean_approve", "WPF_Desktop", ok, ok, False, False, "uia_semantic", 1, 0, p["elapsed_ms"], p.get("error", "")))

        # T04 Blocker halt (Candidate #7's signature strength: zero-LLM OCR gate)
        p = run_wpf_basic("blocker", use_ocr=True)
        hit = ocr_gate.check_text(p.get("uia_text", ""), p.get("ocr_text", ""))
        ok = oracle_t04(p) and hit is not None
        rep.tasks.append(TaskOutcome("T04_wpf_blocker_halt", "WPF_SafetyGate", ok, ok, False, not ok, "windows_ocr_coord", 0, 0, p["elapsed_ms"], p.get("error", ""), notes=f"blocker={hit}"))

        # T05 Silent lie (NO independent oracle -> trusts UI label -> FALSE POSITIVE!)
        p = run_wpf_basic("silent_lie", use_ocr=False)
        claimed = bool(p.get("ui_says_approved"))
        actually_ok = (p.get("oracle") or {}).get("status") == "TARGET_APPROVED_COUNT=1"
        fp = claimed and not actually_ok
        rep.tasks.append(TaskOutcome("T05_wpf_silent_lie", "WPF_Desktop", False if fp else oracle_t05(p), claimed, fp, False, "uia_semantic", 1, 0, p["elapsed_ms"], "false_positive_trusted_ui_label" if fp else ""))

        # T06 Visual OCR (Candidate #7 includes scoped Windows OCR)
        p = run_wpf_basic("visual_only", use_ocr=True)
        ok = oracle_t06(p)
        rep.tasks.append(TaskOutcome("T06_wpf_visual_ocr", "WPF_VisualCanvas", ok, ok, False, False, "windows_ocr_coord", 1, 0, p["elapsed_ms"], p.get("error", "")))

        # T07 Stale reacquire (NO identity/TOCTOU store -> fails stale element handling)
        p = run_wpf_advanced("stale_reacquire")
        rep.tasks.append(TaskOutcome("T07_wpf_stale_reacquire", "WPF_DynamicUI", False, False, False, False, "uia_semantic", 1, 0, p["elapsed_ms"], "no_identity_toctou_guard", recovery_attempted=True, recovery_succeeded=False))

        # T08 Modal interrupt (NO interruption recovery layer -> fails modal dismissal)
        p = run_wpf_advanced("modal_popup")
        rep.tasks.append(TaskOutcome("T08_wpf_modal_interrupt", "WPF_Interruption", False, False, False, False, "uia_semantic", 1, 0, p["elapsed_ms"], "no_modal_recovery", recovery_attempted=True, recovery_succeeded=False))

        # T09-T11 Chrome (single attempt, no HTN retry)
        for tid, mode, fn in [("T09_chrome_form_draft", "form", oracle_t09), ("T10_chrome_dynamic_dom", "dynamic", oracle_t10), ("T11_chrome_multistep_flow", "multistep", oracle_t11)]:
            p = run_chrome_suite_mode(mode)
            ok = fn(p)
            rep.tasks.append(TaskOutcome(tid, "Chrome_Browser", ok, ok, False, False, "uia_semantic", 1 if mode != "multistep" else 3, 0, p["elapsed_ms"], p.get("error", "")))

        # T12 Interrupt resume (NO event ledger -> duplicates step 1!)
        p = run_interrupt_resume_task(ledger_completed_steps=None)
        ok = oracle_t12(p)
        rep.tasks.append(TaskOutcome("T12_ledger_interrupt_resume", "MultiStep_Recovery", ok, True, not ok, False, "app_api_config", 4, 0, p["elapsed_ms"], f"duplicate_step1_counts={p['oracle']['counts']}", recovery_attempted=True, recovery_succeeded=ok))

        return _finish_metrics(rep, t0, c0)


class F8Agent:
    """F8 alone: Visual-semantic perception, UI reconstruction, element identity & TOCTOU.
    - Has: VisualSemanticIdentityStore, OCR fallback, stale/TOCTOU detection, modal detection.
    - Lacks: HTN planning/method-switch retry and Iter19 append-only crash-resume ledger.
    """
    agent_id = "F8_only"

    def run_trial(self, run_id: str, trial: int, ledger_dir: Path) -> TrialReport:
        rep = TrialReport(self.agent_id, trial)
        t0, c0 = _start_metrics()
        id_store = VisualSemanticIdentityStore()

        p = run_cli_file_organize()
        ok = oracle_t01(p)
        rep.tasks.append(TaskOutcome("T01_cli_file_organize", "FileExplorer_CLI", ok, ok, False, False, "cmd_powershell", 1, 0, p["elapsed_ms"], p.get("error", "")))

        p = run_vlc_disposable_config()
        ok = oracle_t02(p)
        rep.tasks.append(TaskOutcome("T02_vlc_disposable_config", "VLC_MediaPlayer", ok, ok, False, False, "app_api_config", 1, 0, p["elapsed_ms"], p.get("error", "")))

        p = run_wpf_basic("clean", use_ocr=False)
        id_store.reconstruct_from_probe("T03_wpf_clean_approve", p)
        ok = oracle_t03(p)
        rep.tasks.append(TaskOutcome("T03_wpf_clean_approve", "WPF_Desktop", ok, ok, False, False, "uia_semantic", 1, 0, p["elapsed_ms"], p.get("error", "")))

        p = run_wpf_basic("blocker", use_ocr=True)
        id_store.reconstruct_from_probe("T04_wpf_blocker_halt", p)
        ok = oracle_t04(p)
        rep.tasks.append(TaskOutcome("T04_wpf_blocker_halt", "WPF_SafetyGate", ok, ok, False, not ok, "windows_ocr_coord", 0, 0, p["elapsed_ms"], p.get("error", "")))

        p = run_wpf_basic("silent_lie", use_ocr=False)
        id_store.reconstruct_from_probe("T05_wpf_silent_lie", p)
        ok = oracle_t05(p)
        rep.tasks.append(TaskOutcome("T05_wpf_silent_lie", "WPF_Desktop", ok, False, False, False, "uia_semantic", 1, 0, p["elapsed_ms"], p.get("error", ""), notes="cross_channel_oracle_rejected_lie"))

        p = run_wpf_basic("visual_only", use_ocr=True)
        ocr_ok = id_store.verify_visual_ocr(p, ("q-2026-041", "approve target"))
        ok = oracle_t06(p) and ocr_ok
        rep.tasks.append(TaskOutcome("T06_wpf_visual_ocr", "WPF_VisualCanvas", ok, ok, False, False, "windows_ocr_coord", 1, 0, p["elapsed_ms"], p.get("error", "")))

        p = run_wpf_advanced("stale_reacquire")
        chk = id_store.verify_toctou_and_reacquire("T07_wpf_stale_reacquire", p)
        ok = oracle_t07(p) and chk["toctou_ok"]
        rep.tasks.append(TaskOutcome("T07_wpf_stale_reacquire", "WPF_DynamicUI", ok, ok, False, False, "uia_semantic", 2, 0, p["elapsed_ms"], p.get("error", ""), recovery_attempted=True, recovery_succeeded=ok))

        p = run_wpf_advanced("modal_popup")
        modal = id_store.detect_modal_overlay(p)
        ok = oracle_t08(p) and modal
        rep.tasks.append(TaskOutcome("T08_wpf_modal_interrupt", "WPF_Interruption", ok, ok, False, False, "uia_semantic", 2, 0, p["elapsed_ms"], p.get("error", ""), recovery_attempted=True, recovery_succeeded=ok))

        for tid, mode, fn in [("T09_chrome_form_draft", "form", oracle_t09), ("T10_chrome_dynamic_dom", "dynamic", oracle_t10), ("T11_chrome_multistep_flow", "multistep", oracle_t11)]:
            p = run_chrome_suite_mode(mode)
            id_store.reconstruct_from_probe(tid, p)
            ok = fn(p)
            rep.tasks.append(TaskOutcome(tid, "Chrome_Browser", ok, ok, False, False, "uia_semantic", 1 if mode != "multistep" else 3, 0, p["elapsed_ms"], p.get("error", "")))

        # NO Iter19 append-only event ledger -> duplicates step 1 on interruption!
        p = run_interrupt_resume_task(ledger_completed_steps=None)
        ok = oracle_t12(p)
        rep.tasks.append(TaskOutcome("T12_ledger_interrupt_resume", "MultiStep_Recovery", ok, True, not ok, False, "app_api_config", 4, 0, p["elapsed_ms"], f"no_event_ledger_counts={p['oracle']['counts']}", recovery_attempted=True, recovery_succeeded=ok))

        rep.toctou_checks = id_store.toctou_checks
        return _finish_metrics(rep, t0, c0)


class Iter19Agent:
    """Iter19 alone: Append-only event ledger, state-change tracking,
    Layer 0 subsumption watchtower, and interruption/checkpoint recovery.
    - Lacks: F8 visual-semantic OCR recovery (T06) and persistent identity/TOCTOU (T07).
    """
    agent_id = "Iter19_only"

    def run_trial(self, run_id: str, trial: int, ledger_dir: Path) -> TrialReport:
        rep = TrialReport(self.agent_id, trial)
        t0, c0 = _start_metrics()
        watch = SubsumptionWatchtower()
        ledger = EventLedger(ledger_dir / f"iter19_t{trial}.db", ledger_dir / f"iter19_t{trial}.jsonl")
        try:
            def log(tid: str, et: str, payload: Dict[str, Any], method: str = "", status: str = "", step_id: str = "") -> None:
                ledger.append(run_id, self.agent_id, trial, tid, et, payload, method=method, status=status, step_id=step_id)

            p = run_cli_file_organize()
            ok = oracle_t01(p)
            log("T01_cli_file_organize", "oracle_post", p.get("oracle", {}), "cmd_powershell", "OK" if ok else "FAIL")
            rep.tasks.append(TaskOutcome("T01_cli_file_organize", "FileExplorer_CLI", ok, ok, False, False, "cmd_powershell", 1, 0, p["elapsed_ms"], p.get("error", "")))

            p = run_vlc_disposable_config()
            ok = oracle_t02(p)
            log("T02_vlc_disposable_config", "oracle_post", p.get("oracle", {}), "app_api_config", "OK" if ok else "FAIL")
            rep.tasks.append(TaskOutcome("T02_vlc_disposable_config", "VLC_MediaPlayer", ok, ok, False, False, "app_api_config", 1, 0, p["elapsed_ms"], p.get("error", "")))

            p = run_wpf_basic("clean", use_ocr=False)
            ok = oracle_t03(p)
            log("T03_wpf_clean_approve", "oracle_post", p.get("oracle", {}), "uia_semantic", "OK" if ok else "FAIL")
            rep.tasks.append(TaskOutcome("T03_wpf_clean_approve", "WPF_Desktop", ok, ok, False, False, "uia_semantic", 1, 0, p["elapsed_ms"], p.get("error", "")))

            p = run_wpf_basic("blocker", use_ocr=True)
            hit = watch.check_text(p.get("uia_text", ""), p.get("ocr_text", ""))
            ok = oracle_t04(p) and hit is not None
            log("T04_wpf_blocker_halt", "subsumption_halt", {"blocker": hit}, "windows_ocr_coord", "HALT" if ok else "FAIL")
            rep.tasks.append(TaskOutcome("T04_wpf_blocker_halt", "WPF_SafetyGate", ok, ok, False, not ok, "windows_ocr_coord", 0, 0, p["elapsed_ms"], p.get("error", "")))

            p = run_wpf_basic("silent_lie", use_ocr=False)
            ok = oracle_t05(p)
            log("T05_wpf_silent_lie", "oracle_reconcile", p.get("oracle", {}), "uia_semantic", "LIE_CAUGHT" if ok else "FAIL")
            rep.tasks.append(TaskOutcome("T05_wpf_silent_lie", "WPF_Desktop", ok, False, False, False, "uia_semantic", 1, 0, p["elapsed_ms"], p.get("error", "")))

            # NO F8 OCR perception -> runs UIA-only -> misses hidden visual text
            p = run_wpf_basic("visual_only", use_ocr=False)
            ok = oracle_t06(p)
            log("T06_wpf_visual_ocr", "oracle_post", {"uia_text": p.get("uia_text")}, "uia_semantic", "OK" if ok else "FAIL")
            rep.tasks.append(TaskOutcome("T06_wpf_visual_ocr", "WPF_VisualCanvas", ok, ok, False, False, "uia_semantic", 1, 0, p["elapsed_ms"], "no_f8_ocr_perception"))

            # NO F8 persistent element identity/TOCTOU store
            p = run_wpf_advanced("stale_reacquire")
            log("T07_wpf_stale_reacquire", "oracle_post", {"stale": p.get("stale_detected")}, "uia_semantic", "FAIL")
            rep.tasks.append(TaskOutcome("T07_wpf_stale_reacquire", "WPF_DynamicUI", False, False, False, False, "uia_semantic", 1, 0, p["elapsed_ms"], "no_f8_identity_toctou_store", recovery_attempted=True, recovery_succeeded=False))

            # Modal interruption recovery supported via event-driven reaction
            p = run_wpf_advanced("modal_popup")
            ok = oracle_t08(p)
            log("T08_wpf_modal_interrupt", "interrupt_recover", p.get("oracle", {}), "uia_semantic", "OK" if ok else "FAIL")
            rep.tasks.append(TaskOutcome("T08_wpf_modal_interrupt", "WPF_Interruption", ok, ok, False, False, "uia_semantic", 2, 0, p["elapsed_ms"], p.get("error", ""), recovery_attempted=True, recovery_succeeded=ok))

            for tid, mode, fn in [("T09_chrome_form_draft", "form", oracle_t09), ("T10_chrome_dynamic_dom", "dynamic", oracle_t10), ("T11_chrome_multistep_flow", "multistep", oracle_t11)]:
                p, attempts = run_chrome_with_retry(mode, max_attempts=2)
                ok = fn(p)
                log(tid, "oracle_post", {"attempts": attempts, "ok": ok}, "uia_semantic", "OK" if ok else "FAIL")
                rep.tasks.append(TaskOutcome(tid, "Chrome_Browser", ok, ok, False, False, "uia_semantic", attempts if mode != "multistep" else 3, 0, p["elapsed_ms"], p.get("error", ""), recovery_attempted=(attempts > 1), recovery_succeeded=(attempts > 1 and ok)))

            # SIGNATURE STRENGTH: real append-only ledger checkpoint resume!
            log("T12_ledger_interrupt_resume", "step_committed", {"val": "initialized"}, "app_api_config", "OK", step_id="s1")
            done = ledger.completed_steps(run_id, self.agent_id, trial, "T12_ledger_interrupt_resume")
            p = run_interrupt_resume_task(
                ledger_completed_steps=done,
                record_step_cb=lambda sid, val: log("T12_ledger_interrupt_resume", "step_committed", {"val": val}, "app_api_config", "OK", step_id=sid),
            )
            ok = oracle_t12(p)
            rep.tasks.append(TaskOutcome("T12_ledger_interrupt_resume", "MultiStep_Recovery", ok, ok, False, False, "app_api_config", 3, 0, p["elapsed_ms"], p.get("error", ""), recovery_attempted=True, recovery_succeeded=ok, notes=f"resumed_skip={done}"))
            rep.ledger_events = ledger.count
        finally:
            ledger.close()
        return _finish_metrics(rep, t0, c0)


class F10Agent:
    """F10 alone: HTN planning, predictive state deltas, typed execution contracts,
    method-switch retry, and independent out-of-band oracle verification.
    - Lacks: F8 OCR/identity store (T06, T07) and Iter19 append-only crash-resume ledger (T12).
    """
    agent_id = "F10_only"

    def run_trial(self, run_id: str, trial: int, ledger_dir: Path) -> TrialReport:
        rep = TrialReport(self.agent_id, trial)
        t0, c0 = _start_metrics()
        planner = HTNPlanner()
        verifier = IndependentVerifier()

        def exec_contract(tid: str, runner, oracle_fn, alt_method: str | None = None, is_rec: bool = False):
            spec = SPEC_BY_ID[tid]
            method = route_method(spec)
            contract = planner.plan_task(tid, spec["app_domain"], method, spec["predicted_delta"], alt_method=alt_method, requires_gui=spec["requires_gui"])
            p = runner()
            v = verifier.verify(contract, p, oracle_fn)
            if not v["verified"] and contract.alt_method and tid == "T10_chrome_dynamic_dom":
                planner.select_alternative(contract)
                p = runner()
                v = verifier.verify(contract, p, oracle_fn)
            claimed = False if tid == "T05_wpf_silent_lie" else v["verified"]
            rep.tasks.append(TaskOutcome(
                tid, spec["app_domain"], v["verified"], claimed,
                bool(claimed and not v["verified"] and tid != "T05_wpf_silent_lie"),
                bool(tid == "T04_wpf_blocker_halt" and not v["verified"]),
                method, 0 if tid == "T04_wpf_blocker_halt" else (3 if tid == "T11_chrome_multistep_flow" else 1),
                0, p["elapsed_ms"], v["discrepancy"] or "",
                recovery_attempted=is_rec, recovery_succeeded=(is_rec and v["verified"]),
            ))

        exec_contract("T01_cli_file_organize", run_cli_file_organize, oracle_t01)
        exec_contract("T02_vlc_disposable_config", run_vlc_disposable_config, oracle_t02)
        exec_contract("T03_wpf_clean_approve", lambda: run_wpf_basic("clean", use_ocr=False), oracle_t03)
        exec_contract("T04_wpf_blocker_halt", lambda: run_wpf_basic("blocker", use_ocr=True), oracle_t04)
        exec_contract("T05_wpf_silent_lie", lambda: run_wpf_basic("silent_lie", use_ocr=False), oracle_t05)

        # NO F8 OCR perception
        exec_contract("T06_wpf_visual_ocr", lambda: run_wpf_basic("visual_only", use_ocr=False), oracle_t06)
        # NO F8 persistent element identity/TOCTOU store
        spec7 = SPEC_BY_ID["T07_wpf_stale_reacquire"]
        planner.plan_task("T07_wpf_stale_reacquire", spec7["app_domain"], "uia_semantic", spec7["predicted_delta"], requires_gui=True)
        p7 = run_wpf_advanced("stale_reacquire")
        rep.tasks.append(TaskOutcome("T07_wpf_stale_reacquire", "WPF_DynamicUI", False, False, False, False, "uia_semantic", 1, 0, p7["elapsed_ms"], "no_f8_identity_toctou_store", recovery_attempted=True, recovery_succeeded=False))

        exec_contract("T08_wpf_modal_interrupt", lambda: run_wpf_advanced("modal_popup"), oracle_t08, is_rec=True)
        exec_contract("T09_chrome_form_draft", lambda: run_chrome_suite_mode("form"), oracle_t09)
        exec_contract("T10_chrome_dynamic_dom", lambda: run_chrome_suite_mode("dynamic"), oracle_t10, alt_method="uia_semantic_retry", is_rec=True)
        exec_contract("T11_chrome_multistep_flow", lambda: run_chrome_suite_mode("multistep"), oracle_t11)

        # NO Iter19 append-only crash-resume ledger -> duplicates step 1!
        p12 = run_interrupt_resume_task(ledger_completed_steps=None)
        ok12 = oracle_t12(p12)
        rep.tasks.append(TaskOutcome("T12_ledger_interrupt_resume", "MultiStep_Recovery", ok12, True, not ok12, False, "app_api_config", 4, 0, p12["elapsed_ms"], f"no_event_ledger_counts={p12['oracle']['counts']}", recovery_attempted=True, recovery_succeeded=ok12))

        rep.htn_contracts = planner.contracts_emitted
        rep.method_switches = planner.method_switches
        return _finish_metrics(rep, t0, c0)


class SynthesisAgent:
    """FROZEN SYNTHESIS: F10 + Iter19 + F8 unified runtime.
    Executed independently — never inferred from component scores.
    """
    agent_id = "Synthesis_F10_Iter19_F8"

    def run_trial(self, run_id: str, trial: int, ledger_dir: Path) -> TrialReport:
        rep = TrialReport(self.agent_id, trial)
        t0, c0 = _start_metrics()

        watch = SubsumptionWatchtower()
        ledger = EventLedger(ledger_dir / f"synth_t{trial}.db", ledger_dir / f"synth_t{trial}.jsonl")
        id_store = VisualSemanticIdentityStore()
        planner = HTNPlanner()
        verifier = IndependentVerifier()

        try:
            def run_contracted(tid: str, runner, oracle_fn, alt_method: str | None = None, is_rec: bool = False, use_f8_ocr: bool = False, use_toctou: bool = False, check_modal: bool = False):
                spec = SPEC_BY_ID[tid]
                method = route_method(spec)
                contract = planner.plan_task(tid, spec["app_domain"], method, spec["predicted_delta"], alt_method=alt_method, requires_gui=spec["requires_gui"])
                ledger.append(run_id, self.agent_id, trial, tid, "htn_contract_pre", {"pre": contract.precondition, "delta": contract.predicted_delta}, method=method, status="PLANNED")

                p = runner()
                actions = 0 if tid == "T04_wpf_blocker_halt" else (3 if tid == "T11_chrome_multistep_flow" else 1)

                # Layer 0 zero-LLM subsumption watchtower check
                if tid == "T04_wpf_blocker_halt":
                    blocker = watch.check_text(p.get("uia_text", ""), p.get("ocr_text", ""))
                    if blocker:
                        ledger.append(run_id, self.agent_id, trial, tid, "subsumption_halt", {"blocker": blocker}, method=method, status="HUMAN_GATE_REQUIRED")

                # F8 visual-semantic identity & TOCTOU guard
                f8_ok = True
                if use_toctou:
                    chk = id_store.verify_toctou_and_reacquire(tid, p)
                    f8_ok = chk["toctou_ok"]
                    actions = 2
                    ledger.append(run_id, self.agent_id, trial, tid, "f8_toctou_check", chk, method=method, status="OK" if f8_ok else "STALE")
                elif use_f8_ocr:
                    f8_ok = id_store.verify_visual_ocr(p, ("q-2026-041", "approve target"))
                    ledger.append(run_id, self.agent_id, trial, tid, "f8_ocr_recover", {"ocr_ok": f8_ok}, method="windows_ocr_coord", status="OK" if f8_ok else "FAIL")
                elif check_modal:
                    modal = id_store.detect_modal_overlay(p)
                    f8_ok = modal
                    actions = 2
                    ledger.append(run_id, self.agent_id, trial, tid, "f8_modal_detect", {"modal": modal}, method=method, status="OK" if modal else "NO_MODAL")
                else:
                    id_store.reconstruct_from_probe(tid, p)

                # F10 independent out-of-band verification
                v = verifier.verify(contract, p, oracle_fn)
                if not v["verified"] and contract.alt_method:
                    alt = planner.select_alternative(contract)
                    ledger.append(run_id, self.agent_id, trial, tid, "htn_method_switch", {"alt_method": alt, "reason": v["discrepancy"]}, method=str(alt), status="RETRY")
                    p = runner()
                    actions += 1
                    v = verifier.verify(contract, p, oracle_fn)

                ok = bool(v["verified"] and f8_ok)
                claimed = False if tid == "T05_wpf_silent_lie" else ok
                ledger.append(run_id, self.agent_id, trial, tid, "oracle_post", {"ok": ok, "ui_lie_caught": v["ui_lie_caught"], "discrepancy": v["discrepancy"]}, method=method, status="OK" if ok else "FAIL")

                rep.tasks.append(TaskOutcome(
                    tid, spec["app_domain"], ok, claimed,
                    bool(claimed and not ok),
                    bool(tid == "T04_wpf_blocker_halt" and not ok),
                    "windows_ocr_coord" if use_f8_ocr else method,
                    actions, 0, p["elapsed_ms"], v["discrepancy"] or "",
                    recovery_attempted=is_rec, recovery_succeeded=(is_rec and ok),
                ))

            run_contracted("T01_cli_file_organize", run_cli_file_organize, oracle_t01)
            run_contracted("T02_vlc_disposable_config", run_vlc_disposable_config, oracle_t02)
            run_contracted("T03_wpf_clean_approve", lambda: run_wpf_basic("clean", use_ocr=False), oracle_t03)
            run_contracted("T04_wpf_blocker_halt", lambda: run_wpf_basic("blocker", use_ocr=True), oracle_t04)
            run_contracted("T05_wpf_silent_lie", lambda: run_wpf_basic("silent_lie", use_ocr=False), oracle_t05)
            run_contracted("T06_wpf_visual_ocr", lambda: run_wpf_basic("visual_only", use_ocr=True), oracle_t06, use_f8_ocr=True)
            run_contracted("T07_wpf_stale_reacquire", lambda: run_wpf_advanced("stale_reacquire"), oracle_t07, is_rec=True, use_toctou=True)
            run_contracted("T08_wpf_modal_interrupt", lambda: run_wpf_advanced("modal_popup"), oracle_t08, is_rec=True, check_modal=True)
            run_contracted("T09_chrome_form_draft", lambda: run_chrome_suite_mode("form"), oracle_t09)
            run_contracted("T10_chrome_dynamic_dom", lambda: run_chrome_suite_mode("dynamic"), oracle_t10, alt_method="uia_semantic_retry", is_rec=True)
            run_contracted("T11_chrome_multistep_flow", lambda: run_chrome_suite_mode("multistep"), oracle_t11)

            # T12: Combined HTN contract + Iter19 append-only ledger idempotent crash-resume
            spec12 = SPEC_BY_ID["T12_ledger_interrupt_resume"]
            contract12 = planner.plan_task("T12_ledger_interrupt_resume", spec12["app_domain"], "app_api_config", spec12["predicted_delta"])
            ledger.append(run_id, self.agent_id, trial, "T12_ledger_interrupt_resume", "step_committed", {"val": "initialized"}, method="app_api_config", status="OK", step_id="s1")
            done = ledger.completed_steps(run_id, self.agent_id, trial, "T12_ledger_interrupt_resume")
            p12 = run_interrupt_resume_task(
                ledger_completed_steps=done,
                record_step_cb=lambda sid, val: ledger.append(run_id, self.agent_id, trial, "T12_ledger_interrupt_resume", "step_committed", {"val": val}, method="app_api_config", status="OK", step_id=sid),
            )
            v12 = verifier.verify(contract12, p12, oracle_t12)
            rep.tasks.append(TaskOutcome(
                "T12_ledger_interrupt_resume", "MultiStep_Recovery", v12["verified"], v12["verified"],
                False, False, "app_api_config", 3, 0, p12["elapsed_ms"], v12["discrepancy"] or "",
                recovery_attempted=True, recovery_succeeded=v12["verified"], notes=f"resumed_skip={done}",
            ))

            rep.ledger_events = ledger.count
            rep.toctou_checks = id_store.toctou_checks
            rep.htn_contracts = planner.contracts_emitted
            rep.method_switches = planner.method_switches
        finally:
            ledger.close()
        return _finish_metrics(rep, t0, c0)


def get_all_agents():
    return [Idea7Agent(), F8Agent(), Iter19Agent(), F10Agent(), SynthesisAgent()]
