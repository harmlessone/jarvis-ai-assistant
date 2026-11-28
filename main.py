from contextlib import asynccontextmanager
import logging
import os

import psycopg
from anthropic import Anthropic
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator


logger = logging.getLogger(__name__)

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-haiku-4-5-20251001")
DATABASE_URL = os.getenv("DATABASE_URL")


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4_000)
    session_id: str = Field(
        min_length=16,
        max_length=128,
        pattern=r"^[A-Za-z0-9_-]+$",
    )

    @field_validator("message")
    @classmethod
    def normalize_message(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("message must contain non-whitespace characters")
        return value


class ChatResponse(BaseModel):
    reply: str


class HealthResponse(BaseModel):
    status: str
    database_configured: bool
    model_configured: bool


def get_connection():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not configured")
    return psycopg.connect(DATABASE_URL)


def get_model_client() -> Anthropic:
    if not ANTHROPIC_API_KEY:
        raise RuntimeError("ANTHROPIC_API_KEY is not configured")
    return Anthropic(api_key=ANTHROPIC_API_KEY)


def initialize_database() -> None:
    with get_connection() as conn:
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


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if not DATABASE_URL:
        logger.warning("DATABASE_URL is not configured; chat is unavailable")
    else:
        try:
            initialize_database()
        except Exception:
            logger.exception("Database initialization failed; chat may be unavailable")

    yield


app = FastAPI(
    title="Jarvis AI Assistant",
    version="0.2.0",
    lifespan=lifespan,
)


@app.get("/")
def home():
    return FileResponse("index.html")


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    database_configured = bool(DATABASE_URL)
    model_configured = bool(ANTHROPIC_API_KEY)
    status = "ok" if database_configured and model_configured else "degraded"
    return HealthResponse(
        status=status,
        database_configured=database_configured,
        model_configured=model_configured,
    )


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    try:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT role, content
                FROM messages
                WHERE session_id = %s
                ORDER BY id DESC
                LIMIT 20
                """,
                (request.session_id,),
            ).fetchall()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Unable to load conversation history")
        raise HTTPException(
            status_code=503,
            detail="Conversation storage is unavailable",
        ) from exc

    messages = [
        {"role": role, "content": content}
        for role, content in reversed(rows)
    ]
    messages.append({"role": "user", "content": request.message})

    try:
        response = get_model_client().messages.create(
            model=CLAUDE_MODEL,
            max_tokens=500,
            system=(
                "You are Jarvis, David's personal AI assistant. "
                "Be concise, useful, organized, and proactive. "
                "Use information from this session when relevant."
            ),
            messages=messages,
        )
        reply = response.content[0].text
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Model request failed")
        raise HTTPException(
            status_code=502,
            detail="The model provider is temporarily unavailable",
        ) from exc

    try:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO messages (session_id, role, content)
                VALUES (%s, %s, %s)
                """,
                (request.session_id, "user", request.message),
            )
            conn.execute(
                """
                INSERT INTO messages (session_id, role, content)
                VALUES (%s, %s, %s)
                """,
                (request.session_id, "assistant", reply),
            )
            conn.commit()
    except Exception as exc:
        logger.exception("Unable to store conversation")
        raise HTTPException(
            status_code=503,
            detail="The response was generated but could not be stored",
        ) from exc

    return ChatResponse(reply=reply)
