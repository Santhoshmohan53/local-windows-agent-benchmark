"""Frozen Interaction Policy Router.

Order of preference (fastest reliable method first):
1. cmd_powershell     (native shell / filesystem / OS query)
2. app_api_config     (supported application API or config file)
3. uia_semantic       (Windows UIA / Chrome --force-renderer-accessibility)
4. windows_ocr_coord  (scoped Windows.Media.Ocr + geometry/bbox fallback)

Every action records the exact execution method actually used.
Never claims GUI capability based on a CLI shortcut.
"""
from __future__ import annotations

from typing import Dict

METHOD_PRIORITY = {
    "cmd_powershell": 1,
    "app_api_config": 2,
    "uia_semantic": 3,
    "windows_ocr_coord": 4,
}


def route_method(task_spec: Dict[str, object]) -> str:
    """Choose the fastest reliable allowed method for a task."""
    allowed = list(task_spec.get("allowed_methods") or [])
    if not allowed:
        return "uia_semantic"
    return sorted(allowed, key=lambda m: METHOD_PRIORITY.get(str(m), 99))[0]
