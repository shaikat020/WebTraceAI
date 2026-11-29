from __future__ import annotations

from contextlib import closing
import json
import sqlite3
from pathlib import Path
from typing import Optional

from app.schemas.research import ResearchTaskResponse


class ResearchStorage:
    """Lightweight SQLite store for persisting research tasks and history."""

    def __init__(self, db_path: Path):
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self) -> None:
        with closing(self._connect()) as conn, conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS research_tasks (
                    task_id TEXT PRIMARY KEY,
                    question TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )

    def save_task(self, task: ResearchTaskResponse) -> None:
        payload = task.model_dump_json()
        with closing(self._connect()) as conn, conn:
            conn.execute(
                """
                INSERT INTO research_tasks (task_id, question, status, created_at, updated_at, payload_json)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(task_id) DO UPDATE SET
                    question = excluded.question,
                    status = excluded.status,
                    updated_at = excluded.updated_at,
                    payload_json = excluded.payload_json
                """,
                (
                    task.task_id,
                    task.question,
                    task.status.value,
                    task.created_at.isoformat(),
                    task.updated_at.isoformat(),
                    payload,
                ),
            )

    def get_task(self, task_id: str) -> Optional[ResearchTaskResponse]:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT payload_json FROM research_tasks WHERE task_id = ?",
                (task_id,),
            ).fetchone()
        if row is None:
            return None
        return ResearchTaskResponse.model_validate_json(row["payload_json"])

    def list_tasks(self, limit: int = 25) -> list[ResearchTaskResponse]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT payload_json FROM research_tasks ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [ResearchTaskResponse.model_validate_json(row["payload_json"]) for row in rows]

    def delete_task(self, task_id: str) -> bool:
        with closing(self._connect()) as conn, conn:
            cursor = conn.execute("DELETE FROM research_tasks WHERE task_id = ?", (task_id,))
            return cursor.rowcount > 0
