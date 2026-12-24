import os
import time
from collections import defaultdict, deque
from typing import Deque

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, ConfigDict

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()
ALLOWED_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.getenv(
        "ALLOWED_ORIGINS",
        "https://uverenigotov.github.io",
    ).split(",")
    if origin.strip()
]

app = FastAPI(title="Vibe Coding Telegram Form API", docs_url=None, redoc_url=None)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_headers=["Content-Type"],
)

class ContactRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    name: str = Field(min_length=2, max_length=80)
    topic: str = Field(min_length=2, max_length=120)
    message: str = Field(min_length=5, max_length=2000)
    website: str = Field(default="", max_length=200)  # honeypot

_hits: dict[str, Deque[float]] = defaultdict(deque)
WINDOW_SECONDS = 600
MAX_REQUESTS = 4

def client_key(request: Request) -> str:
    # Render supplies X-Forwarded-For. The first address is used only for
    # a best-effort abuse limit; the honeypot and server-side validation
    # remain active if a proxy changes this header.
    forwarded = request.headers.get("x-forwarded-for", "")
    return forwarded.split(",")[0].strip() or (request.client.host if request.client else "unknown")

@app.get("/health")
async def health():
    return {"ok": True, "service": "vibe-telegram-form"}

@app.post("/api/contact")
async def submit_contact(payload: ContactRequest, request: Request):
    if payload.website.strip():
        # Silently accept automated honeypot submissions without forwarding.
        return {"ok": True}

    now = time.monotonic()
    key = client_key(request)
    hits = _hits[key]
    while hits and now - hits[0] > WINDOW_SECONDS:
        hits.popleft()
    if len(hits) >= MAX_REQUESTS:
        raise HTTPException(status_code=429, detail="Слишком много попыток. Попробуйте позже.")
    hits.append(now)

    if not BOT_TOKEN or not CHAT_ID:
        raise HTTPException(status_code=503, detail="Сервис временно не настроен.")

    # Plain text: user input is never interpreted as HTML/Markdown.
    text = (
        "Новая заявка с сайта Vibe Coding\n\n"
        f"Имя: {payload.name.strip()}\n"
        f"Тема: {payload.topic.strip()}\n"
        f"Сообщение: {payload.message.strip()}"
    )
    telegram_url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                telegram_url,
                json={"chat_id": CHAT_ID, "text": text},
            )
            response.raise_for_status()
            result = response.json()
            if not result.get("ok"):
                raise RuntimeError("Telegram rejected the message")
    except Exception:
        # Do not expose the bot token, Telegram response, or internal error.
        raise HTTPException(status_code=502, detail="Не удалось отправить заявку. Попробуйте ещё раз.")

    return {"ok": True, "message": "Заявка отправлена."}
