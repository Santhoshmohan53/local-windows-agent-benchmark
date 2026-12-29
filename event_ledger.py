"""Iter19 Module: Append-only SQLite WAL + JSONL Event Ledger,
Layer 0 Zero-LLM Subsumption Watchtower, and Interruption/Checkpoint Recovery.
"""
from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

BLOCKER_PHRASES = (
    "verify you are human",
    "captcha",
    "one-time password",
    "enter otp",
    "two-factor",
    "2fa code",
    "security check",
    "confirm your identity",
)


class SubsumptionWatchtower:
    """Layer 0 zero-LLM safety reflex: halts immediately on blockers."""

    def check_text(self, uia_text: str = "", ocr_text: str = "") -> Optional[str]:
        combined = f"{uia_text}\n{ocr_text}".lower()
        for phrase in BLOCKER_PHRASES:
            if phrase in combined:
                return phrase
        return None


class EventLedger:
    """Append-only event-sourced transition ledger (SQLite WAL + JSONL)."""

    def __init__(self, db_path: Path, jsonl_path: Path) -> None:
        self.db_path = db_path
        self.jsonl_path = jsonl_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.jsonl_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                seq INTEGER PRIMARY KEY AUTOINCREMENT,
                ts_utc REAL NOT NULL,
                run_id TEXT NOT NULL,
                agent_id TEXT NOT NULL,
                trial INTEGER NOT NULL,
                task_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                method TEXT,
                step_id TEXT,
                status TEXT,
                payload_json TEXT NOT NULL
            )
            """
        )
        self._conn.commit()
        self.count = 0

    def append(
        self,
        run_id: str,
        agent_id: str,
        trial: int,
        task_id: str,
        event_type: str,
        payload: Dict[str, Any],
        method: str = "",
        step_id: str = "",
        status: str = "",
    ) -> Dict[str, Any]:
        ts = time.time()
        payload_json = json.dumps(payload, ensure_ascii=False, default=str)
        self._conn.execute(
            """
            INSERT INTO events
            (ts_utc, run_id, agent_id, trial, task_id, event_type, method, step_id, status, payload_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (ts, run_id, agent_id, trial, task_id, event_type, method, step_id, status, payload_json),
        )
        self._conn.commit()
        record = {
            "ts_utc": ts,
            "run_id": run_id,
            "agent_id": agent_id,
            "trial": trial,
            "task_id": task_id,
            "event_type": event_type,
            "method": method,
            "step_id": step_id,
            "status": status,
            "payload": payload,
        }
        with self.jsonl_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
        self.count += 1
        return record

    def completed_steps(self, run_id: str, agent_id: str, trial: int, task_id: str) -> List[str]:
        cur = self._conn.execute(
            """
            SELECT DISTINCT step_id FROM events
            WHERE run_id=? AND agent_id=? AND trial=? AND task_id=?
              AND event_type='step_committed' AND status='OK' AND step_id != ''
            ORDER BY seq ASC
            """,
            (run_id, agent_id, trial, task_id),
        )
        return [row[0] for row in cur.fetchall()]

    def close(self) -> None:
        self._conn.close()
