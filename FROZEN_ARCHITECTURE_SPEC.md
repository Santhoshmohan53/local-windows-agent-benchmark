# Frozen Local Windows Agent Architecture Specification (v1.0)

- **Status:** FROZEN for local execution and comparative evaluation (2026-12-29)
- **Target Host:** `GHOST-WS` (HP Z440, Windows 11 Build 26200, 32 GB DDR4 ECC, 2 GB Quadro P400 VRAM)
- **Historical Baseline:** Idea 7 (Candidate #7 hybrid funnel: window-scoped frame-diff + Windows OCR blocker watchtower)
- **Synthesized Components:** **F8** + **Iter19** + **F10**

## 1. Layered Synthesis Architecture

```
Goal / Task
   │
   ▼
[Layer 0: Iter19 Subsumption Watchtower] ──► Blocker? (CAPTCHA / OTP / "verify you are human")
   │ (clear, 0 LLM calls, 0 clicks)              └──► HALT (HUMAN_GATE_REQUIRED)
   ▼
[Layer 1: Interaction Policy Router]
   │ 1. cmd_powershell   (native shell / filesystem / OS query)
   │ 2. app_api_config   (supported app config / HTTP / native API)
   │ 3. uia_semantic     (Windows UIA / Chrome --force-renderer-accessibility)
   │ 4. windows_ocr_coord (scoped Windows.Media.Ocr + geometry/bbox fallback)
   ▼
[Layer 2: F10 HTN Planner & Operator Contracts]
   │ Decomposes goal -> typed operators:
   │   (operator_id, method, precondition, predicted_delta, postcondition_oracle, alt_method)
   ▼
[Layer 3: F8 Visual-Semantic Perception & Identity Guard]
   │ - Persistent element identity: (hwnd, RuntimeId, AutomationId, Name, bbox, IsOffscreen)
   │ - Live TOCTOU property check immediately before actuation (avoids WPF cache staleness)
   │ - Scoped Windows.Media.Ocr fallback for UIA-hidden/canvas controls
   │ - UI geometry & reconstruction for modal/overlay detection
   ▼
[Layer 4: Execution + Independent Out-of-Band Verification (F10)]
   │ - Executes via selected method; logs exact method used (never claims GUI for CLI)
   │ - Compares predicted_delta vs independent oracle (file hash / config parse / HTTP /oracle)
   │ - Hard invariant: false_positive_rate == 0 (never trust UI status labels alone)
   │ - On mismatch / interruption: HTN method switch or Iter19 checkpoint resume
   ▼
[Layer 5: Iter19 Append-Only Event Ledger (SQLite WAL + JSONL)]
   │ Records every state transition, perception read, action method, pre/post contract,
   │ oracle verdict, interruption, recovery step, latency, CPU & RAM delta.
```

## 2. Module Responsibilities & Invariants

| Module | Source | Core Responsibility | Hard Invariant |
|---|---|---|---|
| **Visual-Semantic Perception & Identity** | **F8** | Element identity store, geometry/bbox tracking, TOCTOU live check, scoped `Windows.Media.Ocr` fallback | Never actuate stale/offscreen cached UIA node without live re-verification |
| **Event Ledger, Subsumption & Recovery** | **Iter19** | Append-only SQLite WAL + JSONL ledger, zero-LLM blocker veto, checkpoint/resume on interruption | Blocker halt triggers `0` clicks & `0` LLM calls; resumed tasks never duplicate completed steps |
| **HTN Planning, Contracts & Verification** | **F10** | Goal decomposition, typed operator contracts, predictive deltas, method switching, independent oracle | `false_positive_rate == 0`; UI label alone never certifies success |
| **Interaction Policy Router** | **Policy** | Selects fastest reliable method (`CLI` → `API/Config` → `UIA` → `OCR/Coord`) | Records exact execution method; no CLI shortcut claimed as GUI skill |

## 3. Hardware & Safety Boundaries (HP Z440)
- **Zero cloud / Docker / Linux dependencies.** All execution is native Windows 11 + Python 3.12 (`adaevolve_experiment\.venv`).
- **VRAM budget:** 0 MB required for deterministic hot path (existing `llama-server` on `:8089` left untouched).
- **Safety:** Reversible disposable files, disposable VLC `--config`, disposable Chrome `--user-data-dir`, loopback-only `/oracle` HTTP server. No private accounts, real purchases, external submissions, or destructive OS changes.
- **No silent bypasses:** Failed or unsupported tasks are recorded verbatim with raw error strings.

## 4. Pass/Fail Acceptance Gates
1. Independent verification executed for every task (`file hash`, `config key parse`, or `out-of-band HTTP /oracle`).
2. `Idea7`, `F8`, `Iter19`, `F10`, and `Synthesis` each implemented as distinct executable classes with genuinely different module wiring (no shared fake base).
3. All 5 architectures evaluated on identical 12 tasks × 3 fresh uncached trials (`180` real task executions total, or clean skip record if a task hits a technical limit).
4. Synthesis executed independently — never inferred from component scores.
5. Full raw JSONL/JSON logs, ledger DB, CPU/RAM/latency metrics, and comparative verdict emitted.
