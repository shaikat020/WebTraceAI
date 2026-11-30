from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime
import sqlite3
from pathlib import Path
from typing import Any, Iterator, Optional
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from app.schemas.research import CollectionResponse, ResearchTaskResponse


def normalize_postgres_url(url: str) -> str:
    """Normalize PostgreSQL URLs (e.g. Render postgres://) and ensure SSL for external hosts."""
    cleaned = url.strip()
    if cleaned.startswith("postgres://"):
        cleaned = "postgresql://" + cleaned[len("postgres://") :]

    parsed = urlparse(cleaned)
    hostname = (parsed.hostname or "").lower()
    query_items = dict(parse_qsl(parsed.query, keep_blank_values=True))
    if "render.com" in hostname and "sslmode" not in query_items:
        query_items["sslmode"] = "require"
        parsed = parsed._replace(query=urlencode(query_items))
    return urlunparse(parsed)


class ResearchStorage:
    """Dual SQLite / PostgreSQL store for persisting users, collections, and research history."""

    def __init__(self, db_path: Optional[Path] = None, database_url: str = ""):
        self.db_path = db_path or Path("data/webtrace.db")
        self.database_url = database_url.strip()
        self._use_postgres = bool(self.database_url)
        self._pg_url = normalize_postgres_url(self.database_url) if self._use_postgres else ""

    def _connect(self) -> Any:
        if self._use_postgres:
            try:
                import psycopg
                from psycopg.rows import dict_row
            except ImportError as exc:
                raise RuntimeError(
                    "psycopg is required when DATABASE_URL is configured. Install psycopg[binary]."
                ) from exc
            return psycopg.connect(self._pg_url, row_factory=dict_row)

        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    @contextmanager
    def _connection(self) -> Iterator[Any]:
        conn = self._connect()
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _sql(self, query: str) -> str:
        return query.replace("?", "%s") if self._use_postgres else query

    def _exec(self, conn: Any, query: str, params: tuple = ()) -> Any:
        return conn.execute(self._sql(query), params)

    def _get_table_columns(self, conn: Any, table_name: str) -> set[str]:
        if self._use_postgres:
            rows = self._exec(
                conn,
                "SELECT column_name AS name FROM information_schema.columns "
                "WHERE table_schema = 'public' AND table_name = ?",
                (table_name,),
            ).fetchall()
        else:
            rows = conn.execute(f"PRAGMA table_info({table_name})").fetchall()
        return {row["name"] for row in rows}

    def init_db(self) -> None:
        with self._connection() as conn:
            user_cols = self._get_table_columns(conn, "users")
            if user_cols and "username" not in user_cols:
                self._exec(conn, "DROP TABLE users")

            self._exec(
                conn,
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """,
            )

            self._exec(
                conn,
                """
                CREATE TABLE IF NOT EXISTS collections (
                    collection_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                )
                """,
            )
            self._exec(
                conn,
                "CREATE INDEX IF NOT EXISTS idx_collections_user_created "
                "ON collections (user_id, created_at DESC)",
            )

            # Reset legacy unowned research_tasks table if user_id column is absent
            cols = self._get_table_columns(conn, "research_tasks")
            if cols and "user_id" not in cols:
                self._exec(conn, "DROP TABLE research_tasks")
                cols = set()

            self._exec(
                conn,
                """
                CREATE TABLE IF NOT EXISTS research_tasks (
                    task_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    collection_id TEXT NOT NULL DEFAULT '',
                    question TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """,
            )
            if cols and "collection_id" not in cols:
                self._exec(
                    conn,
                    "ALTER TABLE research_tasks ADD COLUMN collection_id TEXT NOT NULL DEFAULT ''",
                )
            self._exec(
                conn,
                "CREATE INDEX IF NOT EXISTS idx_research_tasks_user_created "
                "ON research_tasks (user_id, created_at DESC)",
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
        with self._connection() as conn:
            self._exec(
                conn,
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
        with self._connection() as conn:
            row = self._exec(
                conn,
                "SELECT user_id, name, email, username, password_hash, created_at FROM users WHERE email = ?",
                (email.strip().lower(),),
            ).fetchone()
        return dict(row) if row is not None else None

    def get_user_by_username(self, username: str) -> Optional[dict]:
        with self._connection() as conn:
            row = self._exec(
                conn,
                "SELECT user_id, name, email, username, password_hash, created_at FROM users WHERE username = ?",
                (username.strip().lower(),),
            ).fetchone()
        return dict(row) if row is not None else None

    def get_user_by_id(self, user_id: str) -> Optional[dict]:
        with self._connection() as conn:
            row = self._exec(
                conn,
                "SELECT user_id, name, email, username, password_hash, created_at FROM users WHERE user_id = ?",
                (user_id,),
            ).fetchone()
        return dict(row) if row is not None else None

    def save_task(self, task: ResearchTaskResponse) -> None:
        payload = task.model_dump_json()
        with self._connection() as conn:
            self._exec(
                conn,
                """
                INSERT INTO research_tasks (task_id, user_id, collection_id, question, status, created_at, updated_at, payload_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(task_id) DO UPDATE SET
                    collection_id = excluded.collection_id,
                    question = excluded.question,
                    status = excluded.status,
                    updated_at = excluded.updated_at,
                    payload_json = excluded.payload_json
                """,
                (
                    task.task_id,
                    task.user_id,
                    task.collection_id or "",
                    task.question,
                    task.status.value,
                    task.created_at.isoformat(),
                    task.updated_at.isoformat(),
                    payload,
                ),
            )

    def create_collection(
        self,
        collection_id: str,
        user_id: str,
        name: str,
        description: str,
        created_at: datetime,
    ) -> CollectionResponse:
        with self._connection() as conn:
            self._exec(
                conn,
                """
                INSERT INTO collections (collection_id, user_id, name, description, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (collection_id, user_id, name, description, created_at.isoformat()),
            )
        return CollectionResponse(
            collection_id=collection_id,
            user_id=user_id,
            name=name,
            description=description,
            created_at=created_at,
        )

    def list_collections(self, user_id: str) -> list[CollectionResponse]:
        with self._connection() as conn:
            rows = self._exec(
                conn,
                "SELECT collection_id, user_id, name, description, created_at FROM collections WHERE user_id = ? ORDER BY created_at DESC",
                (user_id,),
            ).fetchall()
        return [
            CollectionResponse(
                collection_id=row["collection_id"],
                user_id=row["user_id"],
                name=row["name"],
                description=row["description"],
                created_at=datetime.fromisoformat(row["created_at"]),
            )
            for row in rows
        ]

    def get_collection(self, collection_id: str, user_id: str) -> Optional[CollectionResponse]:
        with self._connection() as conn:
            row = self._exec(
                conn,
                "SELECT collection_id, user_id, name, description, created_at FROM collections WHERE collection_id = ? AND user_id = ?",
                (collection_id, user_id),
            ).fetchone()
        if row is None:
            return None
        return CollectionResponse(
            collection_id=row["collection_id"],
            user_id=row["user_id"],
            name=row["name"],
            description=row["description"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    def delete_collection(self, collection_id: str, user_id: str) -> bool:
        tasks = self.list_tasks(user_id=user_id, limit=200)
        for task in tasks:
            if task.collection_id == collection_id:
                task.collection_id = None
                self.save_task(task)
        with self._connection() as conn:
            cursor = self._exec(
                conn,
                "DELETE FROM collections WHERE collection_id = ? AND user_id = ?",
                (collection_id, user_id),
            )
            return cursor.rowcount > 0

    def get_task(self, task_id: str, user_id: str) -> Optional[ResearchTaskResponse]:
        with self._connection() as conn:
            row = self._exec(
                conn,
                "SELECT payload_json FROM research_tasks WHERE task_id = ? AND user_id = ?",
                (task_id, user_id),
            ).fetchone()
        if row is None:
            return None
        return ResearchTaskResponse.model_validate_json(row["payload_json"])

    def list_tasks(self, user_id: str, limit: int = 25) -> list[ResearchTaskResponse]:
        with self._connection() as conn:
            rows = self._exec(
                conn,
                "SELECT payload_json FROM research_tasks WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
                (user_id, limit),
            ).fetchall()
        return [ResearchTaskResponse.model_validate_json(row["payload_json"]) for row in rows]

    def delete_task(self, task_id: str, user_id: str) -> bool:
        with self._connection() as conn:
            cursor = self._exec(
                conn,
                "DELETE FROM research_tasks WHERE task_id = ? AND user_id = ?",
                (task_id, user_id),
            )
            return cursor.rowcount > 0
