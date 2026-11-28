import pytest

from storage import PostgresConversationStore


class Result:
    def __init__(self, *, one=None, many=None, rowcount=0):
        self._one = one
        self._many = many or []
        self.rowcount = rowcount

    def fetchone(self):
        return self._one

    def fetchall(self):
        return self._many


class Connection:
    def __init__(self):
        self.calls = []
        self.applied_checksum = None
        self.commits = 0

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def execute(self, sql, params=None, **kwargs):
        normalized = " ".join(sql.split())
        self.calls.append((normalized, params, kwargs))
        if normalized == "SELECT 1":
            return Result(one=(1,))
        if "SELECT checksum FROM schema_migrations" in normalized:
            one = (self.applied_checksum,) if self.applied_checksum else None
            return Result(one=one)
        if normalized.startswith("SELECT role, content"):
            return Result(
                many=[("assistant", "latest"), ("user", "earlier")]
            )
        if normalized.startswith("DELETE FROM messages"):
            return Result(rowcount=3)
        return Result()

    def commit(self):
        self.commits += 1


def build_store(tmp_path, connection):
    store = PostgresConversationStore("postgresql://unused", migrations_dir=tmp_path)
    store._connect = lambda: connection
    return store


def test_initialize_applies_and_records_new_migration(tmp_path):
    migration = tmp_path / "001_test.sql"
    migration.write_text("CREATE TABLE test (id INT);", encoding="utf-8")
    connection = Connection()

    build_store(tmp_path, connection).initialize()

    assert any(call[0] == "CREATE TABLE test (id INT);" for call in connection.calls)
    assert any("INSERT INTO schema_migrations" in call[0] for call in connection.calls)
    assert connection.commits == 1


def test_initialize_rejects_changed_applied_migration(tmp_path):
    migration = tmp_path / "001_test.sql"
    migration.write_text("CREATE TABLE test (id INT);", encoding="utf-8")
    connection = Connection()
    connection.applied_checksum = "different"

    with pytest.raises(RuntimeError, match="has changed"):
        build_store(tmp_path, connection).initialize()


def test_health_retention_history_and_atomic_append(tmp_path):
    connection = Connection()
    store = build_store(tmp_path, connection)

    assert store.healthcheck() is True
    assert store.delete_older_than(days=30) == 3
    assert store.get_recent("session-aaaaaaaa", limit=2) == [
        {"role": "user", "content": "earlier"},
        {"role": "assistant", "content": "latest"},
    ]

    store.append_exchange("session-aaaaaaaa", "Hello", "Reply")
    insert = next(
        call for call in connection.calls if call[0].startswith("INSERT INTO messages")
    )
    assert insert[1] == (
        "session-aaaaaaaa",
        "user",
        "Hello",
        "session-aaaaaaaa",
        "assistant",
        "Reply",
    )
