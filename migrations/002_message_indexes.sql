CREATE INDEX IF NOT EXISTS messages_session_id_id_idx
ON messages (session_id, id);

CREATE INDEX IF NOT EXISTS messages_created_at_idx
ON messages (created_at);
