from typing import Protocol

import psycopg

from providers import ChatMessage


class ConversationStore(Protocol):
    def initialize(self) -> None: ...

    def get_recent(self, session_id: str, *, limit: int) -> list[ChatMessage]: ...

    def append_exchange(
        self,
        session_id: str,
        user_message: str,
        assistant_message: str,
    ) -> None: ...


class PostgresConversationStore:
    def __init__(self, database_url: str):
        self._database_url = database_url

    def _connect(self):
        return psycopg.connect(self._database_url)

    def initialize(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS messages (
                    id BIGSERIAL PRIMARY KEY,
                    session_id TEXT NOT NULL DEFAULT 'legacy',
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TIMESTAMPTZ DEFAULT NOW()
                )
                """
            )
            conn.execute(
                """
                ALTER TABLE messages
                ADD COLUMN IF NOT EXISTS session_id TEXT NOT NULL DEFAULT 'legacy'
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS messages_session_id_id_idx
                ON messages (session_id, id)
                """
            )
            conn.commit()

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
                VALUES (%s, %s, %s)
                """,
                (session_id, "user", user_message),
            )
            conn.execute(
                """
                INSERT INTO messages (session_id, role, content)
                VALUES (%s, %s, %s)
                """,
                (session_id, "assistant", assistant_message),
            )
            conn.commit()
