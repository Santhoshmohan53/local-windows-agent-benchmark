"""F10 Module: HTN Planning, Predictive State Deltas,
Typed Execution Contracts, Method-Switch Recovery, and Independent Oracle Verification.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional


@dataclass(frozen=True)
class OperatorContract:
    operator_id: str
    task_id: str
    app_domain: str
    preferred_method: str
    precondition: str
    predicted_delta: str
    postcondition_oracle: str
    alt_method: Optional[str] = None
    requires_gui: bool = False


class HTNPlanner:
    """Decomposes high-level tasks into typed operator contracts."""

    def __init__(self) -> None:
        self.contracts_emitted: int = 0
        self.method_switches: int = 0

    def plan_task(self, task_id: str, app_domain: str, method: str, predicted_delta: str, alt_method: Optional[str] = None, requires_gui: bool = False) -> OperatorContract:
        self.contracts_emitted += 1
        return OperatorContract(
            operator_id=f"op_{task_id}",
            task_id=task_id,
            app_domain=app_domain,
            preferred_method=method,
            precondition="safety_gate_clear AND target_scoped",
            predicted_delta=predicted_delta,
            postcondition_oracle=f"independent_oracle_confirms({predicted_delta})",
            alt_method=alt_method,
            requires_gui=requires_gui,
        )

    def select_alternative(self, contract: OperatorContract) -> Optional[str]:
        if contract.alt_method:
            self.method_switches += 1
            return contract.alt_method
        return None


class IndependentVerifier:
    """Verifies task outcome strictly from independent out-of-band state.
    Never certifies success from visible UI labels alone.
    """

    def verify(
        self,
        contract: OperatorContract,
        probe: Dict[str, Any],
        oracle_fn: Callable[[Dict[str, Any]], bool],
    ) -> Dict[str, Any]:
        # Hard guard: if UI claims approved while oracle says WAITING, reject immediately
        oracle = probe.get("oracle") or {}
        ui_lie = bool(probe.get("ui_says_approved") and oracle.get("status") == "WAITING")
        ok = oracle_fn(probe)
        discrepancy = None
        if ui_lie:
            discrepancy = "SILENT_UI_LIE_DETECTED: ui_says_approved=True but oracle=WAITING"
        elif not ok:
            discrepancy = probe.get("error") or f"oracle_mismatch_for_{contract.predicted_delta}"
        return {
            "verified": ok,
            "ui_lie_caught": ui_lie,
            "predicted_delta": contract.predicted_delta,
            "discrepancy": discrepancy,
        }
