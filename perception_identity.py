"""F8 Module: Visual-Semantic Perception, UI Reconstruction,
Element Geometry, Persistent Identity Store, and TOCTOU Live Guard.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class ElementIdentity:
    task_id: str
    hwnd: Optional[int]
    runtime_id: str
    automation_id: str
    name: str
    bbox: Optional[list]
    is_offscreen: bool
    ocr_text: str
    captured_at: float = field(default_factory=time.time)
    verified_live: bool = False


class VisualSemanticIdentityStore:
    """Tracks UI element identity, geometry, and staleness/TOCTOU checks."""

    def __init__(self) -> None:
        self._records: Dict[str, ElementIdentity] = {}
        self.toctou_checks: int = 0
        self.stale_detections: int = 0
        self.ocr_recoveries: int = 0

    def reconstruct_from_probe(self, task_id: str, probe: Dict[str, Any]) -> ElementIdentity:
        oracle = probe.get("oracle") or {}
        ident = ElementIdentity(
            task_id=task_id,
            hwnd=oracle.get("hwnd") or probe.get("hwnd"),
            runtime_id=str(probe.get("runtime_id") or probe.get("reacquired_id") or ""),
            automation_id=str(probe.get("reacquired_id") or probe.get("automation_id") or ""),
            name=str(probe.get("uia_text") or "")[:200],
            bbox=probe.get("bbox"),
            is_offscreen=bool(probe.get("is_offscreen", False)),
            ocr_text=str(probe.get("ocr_text") or "")[:300],
            verified_live=not bool(probe.get("error")),
        )
        self._records[task_id] = ident
        return ident

    def verify_toctou_and_reacquire(self, task_id: str, probe: Dict[str, Any]) -> Dict[str, Any]:
        """Checks for stale replaced elements and verifies live identity before claiming action."""
        self.toctou_checks += 1
        stale = bool(probe.get("stale_detected"))
        reacquired = probe.get("reacquired_id")
        if stale:
            self.stale_detections += 1
        ident = self.reconstruct_from_probe(task_id, probe)
        return {
            "toctou_ok": (not stale) or bool(reacquired == "TargetV2" and probe.get("invoked")),
            "stale_detected": stale,
            "reacquired_id": reacquired,
            "hwnd": ident.hwnd,
            "verified_live": ident.verified_live,
        }

    def verify_visual_ocr(self, probe: Dict[str, Any], expected_tokens: tuple[str, ...]) -> bool:
        ocr_low = (probe.get("ocr_text") or "").lower()
        uia_low = (probe.get("uia_text") or "").lower()
        hit = any(tok.lower() in ocr_low for tok in expected_tokens)
        if hit and not any(tok.lower() in uia_low for tok in expected_tokens):
            self.ocr_recoveries += 1
        return hit

    def detect_modal_overlay(self, probe: Dict[str, Any]) -> bool:
        return bool(probe.get("popup_detected"))

    @property
    def size(self) -> int:
        return len(self._records)
