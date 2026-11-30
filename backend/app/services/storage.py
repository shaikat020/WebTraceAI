from __future__ import annotations

from contextlib import closing
from datetime import datetime
import sqlite3
from pathlib import Path
from typing import Optional

from app.schemas.research import ResearchTaskResponse


class ResearchStorage:
    """Lightweight SQLite store for persisting users and per-user research history."""

    def __init__(self, db_path: Path):
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self) -> None:
        with closing(self._connect()) as conn, conn:
            user_cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(users)").fetchall()
            }
            if user_cols and "username" not in user_cols:
                conn.execute("DROP TABLE users")

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

            # Reset legacy unowned research_tasks table if user_id column is absent
            cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(research_tasks)").fetchall()
            }
            if cols and "user_id" not in cols:
                conn.execute("DROP TABLE research_tasks")

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS research_tasks (
                    task_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    question TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_research_tasks_user_created "
                "ON research_tasks (user_id, created_at DESC)"
            )

    def create_user(
        self,
        user_id: str,
        name: str,
        email: str,
        username: str,
        password_hash: str,
        created_at: datetime,
    ) -> dict:
        with closing(self._connect()) as conn, conn:
            conn.execute(
                """
                INSERT INTO users (user_id, name, email, username, password_hash, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (user_id, name, email, username, password_hash, created_at.isoformat()),
            )
        return {
            "user_id": user_id,
            "name": name,
            "email": email,
            "username": username,
            "password_hash": password_hash,
            "created_at": created_at.isoformat(),
        }

    def get_user_by_email(self, email: str) -> Optional[dict]:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT user_id, name, email, username, password_hash, created_at FROM users WHERE email = ?",
                (email.strip().lower(),),
            ).fetchone()
        return dict(row) if row is not None else None

    def get_user_by_username(self, username: str) -> Optional[dict]:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT user_id, name, email, username, password_hash, created_at FROM users WHERE username = ?",
                (username.strip().lower(),),
            ).fetchone()
        return dict(row) if row is not None else None

    def get_user_by_id(self, user_id: str) -> Optional[dict]:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT user_id, name, email, username, password_hash, created_at FROM users WHERE user_id = ?",
                (user_id,),
            ).fetchone()
        return dict(row) if row is not None else None

    def save_task(self, task: ResearchTaskResponse) -> None:
        payload = task.model_dump_json()
        with closing(self._connect()) as conn, conn:
            conn.execute(
                """
                INSERT INTO research_tasks (task_id, user_id, question, status, created_at, updated_at, payload_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(task_id) DO UPDATE SET
                    question = excluded.question,
                    status = excluded.status,
                    updated_at = excluded.updated_at,
                    payload_json = excluded.payload_json
                """,
                (
                    task.task_id,
                    task.user_id,
                    task.question,
                    task.status.value,
                    task.created_at.isoformat(),
                    task.updated_at.isoformat(),
                    payload,
                ),
            )

    def get_task(self, task_id: str, user_id: str) -> Optional[ResearchTaskResponse]:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT payload_json FROM research_tasks WHERE task_id = ? AND user_id = ?",
                (task_id, user_id),
            ).fetchone()
        if row is None:
            return None
        return ResearchTaskResponse.model_validate_json(row["payload_json"])

    def list_tasks(self, user_id: str, limit: int = 25) -> list[ResearchTaskResponse]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT payload_json FROM research_tasks WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
                (user_id, limit),
            ).fetchall()
        return [ResearchTaskResponse.model_validate_json(row["payload_json"]) for row in rows]

    def delete_task(self, task_id: str, user_id: str) -> bool:
        with closing(self._connect()) as conn, conn:
            cursor = conn.execute(
                "DELETE FROM research_tasks WHERE task_id = ? AND user_id = ?",
                (task_id, user_id),
            )
            return cursor.rowcount > 0
