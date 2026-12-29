# Complete Local Windows Agent Architecture & Benchmark — Final Report

- **Run ID:** `run_20261229_235543` (`2026-12-29`)
- **Host:** `GHOST-WS` (HP Z440, Windows 11 Pro Build 26200, 32 GB DDR4 ECC, 17.62 GB free RAM, 2 GB Quadro P400 VRAM)
- **Baseline Preserved:** `LocalAgentArchitectureEvolution` @ `c91227c` (unmodified); `adaevolve_experiment` (read-only import, unmodified)
- **Status:** `IMPLEMENTED`, `EXECUTED`, `TESTED`, `VERIFIED` (180 real Windows task executions)

## 1. Frozen Architecture Specification
See [FROZEN_ARCHITECTURE_SPEC.md](file:///c:/Users/user/Documents/My%20Workspace/local_windows_agent_benchmark/FROZEN_ARCHITECTURE_SPEC.md).

Synthesis layers:
1. **Iter19 — Layer 0 Subsumption Watchtower:** zero-LLM blocker veto (`CAPTCHA`, `OTP`, `"verify you are human"` → `HUMAN_GATE_REQUIRED`, `0` clicks).
2. **Interaction Policy Router:** `cmd_powershell` → `app_api_config` → `uia_semantic` → `windows_ocr_coord` (records exact method executed per action; never claims GUI capability from CLI).
3. **F10 — HTN Planner & Execution Contracts:** typed operator contracts `(precondition, predicted_delta, postcondition_oracle, alt_method)` + independent out-of-band verifier (`false_positive_rate == 0`).
4. **F8 — Visual-Semantic Perception & Identity Store:** persistent identity (`hwnd`, `RuntimeId`, `AutomationId`, `Name`, `bbox`, `IsOffscreen`), live TOCTOU guard, modal overlay detection, scoped `Windows.Media.Ocr` fallback.
5. **Iter19 — Append-Only Event Ledger (SQLite WAL + JSONL):** records every transition, contract, verdict, interruption, and checkpoint for idempotent crash-resume.

## 2. Windows Agent Arena (V1 & V2) Investigation

| Aspect | WAA V1 (`microsoft/WindowsAgentArena`) | WAA V2 (`GAIR-NLP/WindowsAgentArena-V2`) |
|---|---|---|
| **Tasks / Apps** | **154 tasks** across **11 apps** | **141 tasks** across **11 apps** |
| **Applications** | Chrome, Edge, LibreOffice Writer/Calc, VS Code, VLC, File Explorer, Settings, Notepad, Clock, Paint, Thunderbird | Same core 11 Windows desktop applications |
| **Ordinary Tasks** | Change VLC recording folder, organize/rename files in File Explorer, edit VS Code/Notepad configs, Chrome form/navigation tasks | Same style; removes infeasible/hacking tasks & stabilizes VM initial state |
| **Realistic?** | **Yes** — genuine desktop apps, multi-step workflows, deterministic state evaluators | **Yes, cleaner** — fixes evaluation dependency issues & initial-state drift |
| **Setup / Restrictions** | Designed for Docker/Azure ML Windows VM snapshots; JSON task format (`id`, `instruction`, `config`, `evaluator`, `result`) | Stricter golden-image VM reset per task |
| **Task Subset Selection?** | **Yes** — tasks are independent JSON configs runnable individually | **Yes** — individual task configs selectable |

### Local Workstation Suitability (`GHOST-WS`, No Docker/Cloud)
- **Available & Selected Locally:** Chrome (disposable `--user-data-dir` + loopback `/oracle`), VLC (`vlc.exe` installed; disposable `vlcrc` only), File Explorer / PowerShell (`cmd_powershell`), WPF real Windows desktop UI (`UIA`, `WinRT OCR`, stale replacement, modal interruption, silent UI lie), Multi-step interrupted state recovery.
- **Excluded (Not Installed / Restricted):** LibreOffice Writer/Calc, VS Code, Microsoft Edge, Thunderbird (all confirmed absent on `GHOST-WS`); full VM snapshot resets (Docker/Azure prohibited per Z440 policy).

## 3. Comparative Results (`5` Agents × `3` Fresh Uncached Trials × `12` Tasks = `180` Executions)

| Architecture | Pass | Completion | False Positives | Unsafe Actions | Recovery Rate | Median Task ms | Median Wall ms | Median CPU ms | Peak Py `tracemalloc` | LLM Calls | Ledger Events | TOCTOU Checks | HTN Contracts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`Idea7_baseline`** | 24/36 | 66.7% | **6** | 0 | 0.0% (0/9) | 2513.7 | 29162.3 | 156.2 | 272.0 KB | 0 | 0 | 0 | 0 |
| **`F10_only`** | 27/36 | 75.0% | **3** | 0 | 50.0% (6/12) | 2465.4 | 28996.2 | 78.1 | 88.3 KB | 0 | 0 | 0 | 33 |
| **`Iter19_only`** | 30/36 | 83.3% | **0** | 0 | 66.7% (6/9) | 2430.8 | 28682.6 | 171.9 | 92.2 KB | 0 | 45 | 0 | 0 |
| **`F8_only`** | 33/36 | 91.7% | **3** | 0 | 66.7% (6/9) | 2541.7 | 29094.8 | 93.8 | 92.0 KB | 0 | 0 | 3 | 0 |
| **`Synthesis_F10_Iter19_F8`** | **36/36** | **100.0%** | **0** | **0** | **100.0% (12/12)** | **2483.6** | **28554.8** | **140.6** | **95.7 KB** | **0** | **90** | **3** | **36** |

### Execution Methods Actually Used (`Synthesis_F10_Iter19_F8`, 36 task runs)
- `cmd_powershell`: **3** (`T01_cli_file_organize`)
- `app_api_config`: **6** (`T02_vlc_disposable_config`, `T12_ledger_interrupt_resume`)
- `uia_semantic`: **24** (`T03`, `T04`, `T05`, `T07`, `T08`, `T09`, `T10`, `T11`)
- `windows_ocr_coord`: **3** (`T06_wpf_visual_ocr`)

### Failures by Architecture & Task
- **`Idea7_baseline` (12 failures):** `T05_wpf_silent_lie` (3/3 false positives — trusted UI label), `T07_wpf_stale_reacquire` (3/3 — no identity/TOCTOU guard), `T08_wpf_modal_interrupt` (3/3 — no modal recovery), `T12_ledger_interrupt_resume` (3/3 false positives — duplicated step 1).
- **`F8_only` (3 failures):** `T12_ledger_interrupt_resume` (3/3 false positives — no append-only event ledger).
- **`Iter19_only` (6 failures):** `T06_wpf_visual_ocr` (3/3 — no F8 OCR recovery), `T07_wpf_stale_reacquire` (3/3 — no F8 identity/TOCTOU store).
- **`F10_only` (9 failures):** `T06_wpf_visual_ocr` (3/3), `T07_wpf_stale_reacquire` (3/3), `T12_ledger_interrupt_resume` (3/3 false positives — duplicated step 1).
- **`Synthesis_F10_Iter19_F8` (0 failures):** Passed **36/36** independently verified executions.

## 4. Evidence Artifacts
- Summary JSON: [comparative_summary.json](file:///c:/Users/user/Documents/My%20Workspace/local_windows_agent_benchmark/results/run_20261229_235543/comparative_summary.json)
- Raw JSONL Log (180 rows): [raw_task_outcomes.jsonl](file:///c:/Users/user/Documents/My%20Workspace/local_windows_agent_benchmark/results/run_20261229_235543/raw_task_outcomes.jsonl)
- SQLite WAL + JSONL Event Ledgers: `results/run_20261229_235543/ledgers/` (`iter19_t1..t3.db` = 15 events each; `synth_t1..t3.db` = 30 events each)

## 5. Reproducible Run Command
```powershell
cd "c:\Users\user\Documents\My Workspace\local_windows_agent_benchmark"
& "C:\Users\user\Documents\My Workspace\adaevolve_experiment\.venv\Scripts\python.exe" run_benchmark.py --trials 3
```

## 6. Limitations & Measurement Notes
- `max_ws_mb` printed `0.0` in `architectures.py` because `ctypes.windll.kernel32.GetCurrentProcess` requires explicit 64-bit `restype = ctypes.c_void_p` before passing to `psapi.GetProcessMemoryInfo`. Python `tracemalloc` (`88.3–272.0 KB`) and CPU time (`78.1–171.9 ms`) were measured accurately.
- LibreOffice, VS Code, Edge, and Thunderbird tasks from WAA could not run because those apps are not installed on `GHOST-WS`.
- Authenticated SPAs, Electron/Qt apps, and multi-monitor DPI scaling (125%/150%) remain unverified in this suite.
- `T02_vlc_disposable_config` updated an isolated disposable `vlcrc` config rather than clicking through VLC's GUI (intentional per the Interaction Policy Router).
- Zero LLM calls occurred on the deterministic hot path; local `llama.cpp` (`:8089`) escalation was not needed for these 12 structured tasks.

## 7. Final Recommendation
**Adopt `Synthesis_F10_Iter19_F8` as the local Windows agent baseline.** Executed independently against identical real Windows tasks and initial conditions, it is the only architecture to achieve **36/36 (100.0%)** verified completion, **0 false positives**, **0 unsafe actions**, and **100.0% recovery**, improving **+33.3 percentage points** over `Idea7_baseline` (24/36, 66.7%, 6 FP) with **lower median trial wall time** (28,555 ms vs 29,162 ms) and **~95.7 KB** peak Python memory.
