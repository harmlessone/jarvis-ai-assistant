import os

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel
from anthropic import Anthropic

app = FastAPI(title="Jarvis AI Assistant")

client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

class ChatRequest(BaseModel):
    message: str
    history: list[dict] = []

@app.get("/")
def home():
    return FileResponse("index.html")

@app.post("/chat")
def chat(request: ChatRequest):
    response = client.messages.create(
        model=os.getenv("CLAUDE_MODEL", "claude-haiku-4-5-20251001"),
        max_tokens=500,
        system=(
            "You are Jarvis, David's personal AI assistant. "
            "Be concise, useful, organized, and proactive."
        ),
        messages=[
            {
                "role": "user",
                "content": request.message,
            }
        ],
    )

    return {
        "reply": response.content[0].text
    }
