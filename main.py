import os

import psycopg
from anthropic import Anthropic
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field


app = FastAPI(title="Jarvis AI Assistant")

client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

DATABASE_URL = os.getenv("DATABASE_URL")


class ChatRequest(BaseModel):
    message: str
    history: list[dict] = Field(default_factory=list)


def get_connection():
    return psycopg.connect(DATABASE_URL)


@app.on_event("startup")
def startup():
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id BIGSERIAL PRIMARY KEY,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMPTZ DEFAULT NOW()
            )
            """
        )
        conn.commit()


@app.get("/")
def home():
    return FileResponse("index.html")


@app.post("/chat")
def chat(request: ChatRequest):

    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT role, content
            FROM messages
            ORDER BY id DESC
            LIMIT 20
            """
        ).fetchall()

    previous_messages = [
        {
            "role": row[0],
            "content": row[1]
        }
        for row in reversed(rows)
    ]

    messages = previous_messages + [
        {
            "role": "user",
            "content": request.message
        }
    ]

    response = client.messages.create(
        model=os.getenv(
            "CLAUDE_MODEL",
            "claude-haiku-4-5-20251001"
        ),
        max_tokens=500,
        system=(
            "You are Jarvis, David's personal AI assistant. "
            "Be concise, useful, organized, and proactive. "
            "Use information from previous conversations when relevant."
        ),
        messages=messages,
    )

    reply = response.content[0].text

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO messages (role, content)
            VALUES (%s, %s)
            """,
            ("user", request.message)
        )

        conn.execute(
            """
            INSERT INTO messages (role, content)
            VALUES (%s, %s)
            """,
            ("assistant", reply)
        )

        conn.commit()

    return {
        "reply": reply
    }
