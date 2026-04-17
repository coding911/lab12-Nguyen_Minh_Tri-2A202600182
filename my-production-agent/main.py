from __future__ import annotations
import logging
import os
import time
from collections import deque
from typing import Deque, Dict, Optional

from fastapi import FastAPI, Header, HTTPException, Request
from pydantic import BaseModel
from starlette.status import HTTP_401_UNAUTHORIZED, HTTP_429_TOO_MANY_REQUESTS

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("production-agent")


class Settings:
    def __init__(self) -> None:
        self.host = os.getenv("HOST", "0.0.0.0")
        self.port = int(os.getenv("PORT", "8000"))
        self.agent_api_key = os.getenv("AGENT_API_KEY")
        self.rate_limit_requests = int(os.getenv("RATE_LIMIT_REQUESTS", "20"))
        self.rate_limit_window = int(os.getenv("RATE_LIMIT_WINDOW", "60"))
        self.environment = os.getenv("ENVIRONMENT", "production")

        if not self.agent_api_key:
            raise RuntimeError(
                "AGENT_API_KEY is required. Set it in environment variables."
            )


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    question: str
    answer: str
    model: str = "mock-agent-v1"
    request_id: str


settings = Settings()
request_log: Dict[str, Deque[float]] = {}
start_time = time.time()

app = FastAPI(title="Production AI Agent", version="1.0.0")


def get_authorization_token(authorization: Optional[str]) -> str:
    if not authorization:
        raise HTTPException(
            status_code=HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization header. Use Bearer API_KEY.",
        )

    token = authorization.removeprefix("Bearer ").strip()
    if token != settings.agent_api_key:
        raise HTTPException(
            status_code=HTTP_401_UNAUTHORIZED,
            detail="Invalid API key.",
        )

    return token


def enforce_rate_limit(client_id: str) -> None:
    now = time.time()
    window = settings.rate_limit_window
    recent = request_log.setdefault(client_id, deque())

    while recent and now - recent[0] > window:
        recent.popleft()

    if len(recent) >= settings.rate_limit_requests:
        raise HTTPException(
            status_code=HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Try again later.",
        )

    recent.append(now)


def mock_agent_answer(question: str) -> str:
    normalized = question.strip().lower()
    if "docker" in normalized:
        return (
            "Docker packages applications and dependencies into containers so they can run "
            "consistently across environments."
        )
    if "railway" in normalized:
        return (
            "Railway is a developer-friendly deployment platform that can host web apps, "
            "databases, and services with automatic builds and environment variable support."
        )
    return (
        "Đây là agent bản production mock. Tôi chưa kết nối với LLM thực sự, "
        "nhưng tôi vẫn trả lời theo logic mẫu của hệ thống."
    )


@app.on_event("startup")
async def startup_event() -> None:
    logger.info("Agent starting in %s mode", settings.environment)


@app.on_event("shutdown")
async def shutdown_event() -> None:
    logger.info("Agent is shutting down gracefully")


@app.get("/", tags=["status"])
async def root() -> dict[str, str]:
    return {"service": "production-ai-agent", "status": "ready"}


@app.get("/health", tags=["status"])
async def health() -> dict[str, str | float]:
    uptime = time.time() - start_time
    return {
        "status": "ok",
        "uptime_seconds": round(uptime, 2),
        "environment": settings.environment,
    }


@app.post("/ask", response_model=AskResponse, tags=["agent"])
async def ask(
    request: Request,
    payload: AskRequest,
    authorization: Optional[str] = Header(None, alias="Authorization"),
) -> AskResponse:
    client_ip = request.client.host if request.client else "unknown"
    get_authorization_token(authorization)
    enforce_rate_limit(client_ip)

    answer = mock_agent_answer(payload.question)
    request_id = f"req-{int(time.time() * 1000)}"

    logger.info(
        "ask request_id=%s client=%s question=%s",
        request_id,
        client_ip,
        payload.question,
    )

    return AskResponse(
        question=payload.question,
        answer=answer,
        request_id=request_id,
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
