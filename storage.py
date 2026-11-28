from hashlib import sha256
from pathlib import Path
from typing import Protocol

import psycopg

from providers import ChatMessage


class ConversationStore(Protocol):
    def initialize(self) -> None: ...

    def healthcheck(self) -> bool: ...

    def delete_older_than(self, *, days: int) -> int: ...

    def get_recent(self, session_id: str, *, limit: int) -> list[ChatMessage]: ...

    def append_exchange(
        self,
        session_id: str,
        user_message: str,
        assistant_message: str,
    ) -> None: ...


class PostgresConversationStore:
    def __init__(
        self,
        database_url: str,
        *,
        connect_timeout_seconds: int = 5,
        statement_timeout_ms: int = 5_000,
        migrations_dir: Path | None = None,
    ):
        self._database_url = database_url
        self._connect_timeout_seconds = connect_timeout_seconds
        self._statement_timeout_ms = statement_timeout_ms
        self._migrations_dir = migrations_dir or Path(__file__).with_name("migrations")

    def _connect(self):
        return psycopg.connect(
            self._database_url,
            connect_timeout=self._connect_timeout_seconds,
            options=f"-c statement_timeout={self._statement_timeout_ms}",
        )

    def initialize(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version TEXT PRIMARY KEY,
                    checksum TEXT NOT NULL,
                    applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
                """
            )

            for migration in sorted(self._migrations_dir.glob("*.sql")):
                sql = migration.read_text(encoding="utf-8")
                checksum = sha256(sql.encode("utf-8")).hexdigest()
                applied = conn.execute(
                    "SELECT checksum FROM schema_migrations WHERE version = %s",
                    (migration.name,),
                ).fetchone()
                if applied is not None:
                    if applied[0] != checksum:
                        raise RuntimeError(
                            f"Applied migration {migration.name} has changed"
                        )
                    continue

                conn.execute(sql, prepare=False)
                conn.execute(
                    """
                    INSERT INTO schema_migrations (version, checksum)
                    VALUES (%s, %s)
                    """,
                    (migration.name, checksum),
                )
            conn.commit()

    def healthcheck(self) -> bool:
        with self._connect() as conn:
            value = conn.execute("SELECT 1").fetchone()
        return value == (1,)

    def delete_older_than(self, *, days: int) -> int:
        with self._connect() as conn:
            cursor = conn.execute(
                """
                DELETE FROM messages
                WHERE created_at < NOW() - (%s * INTERVAL '1 day')
                """,
                (days,),
            )
            deleted = cursor.rowcount
            conn.commit()
        return deleted

    def get_recent(self, session_id: str, *, limit: int) -> list[ChatMessage]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT role, content
                FROM messages
                WHERE session_id = %s
                ORDER BY id DESC
                LIMIT %s
                """,
                (session_id, limit),
            ).fetchall()

        return [
            {"role": role, "content": content}
            for role, content in reversed(rows)
        ]

    def append_exchange(
        self,
        session_id: str,
        user_message: str,
        assistant_message: str,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO messages (session_id, role, content)
                VALUES (%s, %s, %s), (%s, %s, %s)
                """,
                (
                    session_id,
                    "user",
                    user_message,
                    session_id,
                    "assistant",
                    assistant_message,
                ),
            )
            conn.commit()
