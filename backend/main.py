import json
import logging
import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from . import activity, career
from .auth import router
from .config import cfg
from .db import engine

app = FastAPI(title="CareerPilot AI", version="1.0")
app.include_router(router)
hits = defaultdict(deque)
lock = Lock()


@app.middleware("http")
async def guard(request: Request, call_next):
    path = request.url.path
    length = request.headers.get("content-length", "0")
    if not length.isdigit() or len(length) > 10 or int(length) > 5500000:
        return JSONResponse({"detail": "Request too large"}, 413)
    if (
        request.method in ("POST", "PUT", "DELETE")
        and "transfer-encoding" in request.headers
    ):
        return JSONResponse({"detail": "Content-Length required"}, 411)
    if cfg.app_env != "test" and path != "/health":
        auth = path in ("/auth/login", "/auth/register")
        with lock:
            queue = hits[request.client.host, auth]
            start = time.monotonic()
            while queue and start - queue[0] > 60:
                queue.popleft()
            if len(queue) >= (20 if auth else 300):
                return JSONResponse({"detail": "Retry in a minute"}, 429)
            queue.append(start)
    try:
        response = await call_next(request)
    except Exception as exc:
        logging.error(json.dumps({"error": type(exc).__name__}))
        return JSONResponse(
            {"detail": "Operation failed. Check service availability."}, 500
        )
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    logging.info(
        json.dumps(
            {
                "route": getattr(request.scope.get("route"), "path", "unknown"),
                "status": response.status_code,
            }
        )
    )
    return response


@app.exception_handler(RequestValidationError)
async def invalid(_, exc):
    return JSONResponse(
        {"detail": "Invalid field: " + str(exc.errors()[0]["loc"][-1])}, 422
    )


@app.exception_handler(IntegrityError)
async def duplicate(*_):
    return JSONResponse({"detail": "Duplicate or conflicting record"}, 409)


@app.get("/health")
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT id FROM users LIMIT 1"))
    except SQLAlchemyError:
        return JSONResponse(
            {"detail": "Database unavailable or migrations required"}, 503
        )
    return {
        "status": "ready",
        "environment": cfg.app_env,
        "generation": cfg.llm_provider
        if cfg.llm_provider != "offline"
        and getattr(cfg, cfg.llm_provider + "_api_key").get_secret_value()
        and getattr(cfg, cfg.llm_provider + "_model")
        else "local",
        "database": engine.dialect.name,
    }


app.include_router(career.router)
app.include_router(activity.router)
