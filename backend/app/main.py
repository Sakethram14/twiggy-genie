"""Application entry point: REST API, MCP server, Genie and the web UI in one process."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from sqlalchemy import func, select
from starlette.exceptions import HTTPException
from starlette.routing import Route

from app.api import accounts, chat, commerce
from app.config import get_settings
from app.db import transaction
from app.errors import DomainError
from app.mcp_server import mcp, mcp_app
from app.models import Dish
from app.observability import RequestLogMiddleware, configure_logging, log
from app.web import SecurityHeadersMiddleware, serve

configure_logging()
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    async with mcp.session_manager.run():
        yield


app = FastAPI(title="Twiggy Commerce API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o for o in settings.origins if "*" not in o],
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Mcp-Session-Id", "WWW-Authenticate", "X-Request-Id"],
)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestLogMiddleware)


def error_response(code: str, message: str, status: int, details: Any = None) -> JSONResponse:
    headers = {"WWW-Authenticate": "Bearer"} if status == 401 else None
    body = {"error": {"code": code, "message": message, "details": details or {}}}
    return JSONResponse(body, status_code=status, headers=headers)


@app.exception_handler(DomainError)
def on_domain_error(_: Request, error: DomainError) -> JSONResponse:
    return error_response(error.code, error.message, error.status, error.details)


@app.exception_handler(RequestValidationError)
def on_invalid_request(_: Request, error: RequestValidationError) -> JSONResponse:
    # Field names and reasons only. Echoing the input back could repeat a password.
    fields = [{"field": ".".join(map(str, e["loc"])), "problem": e["msg"]} for e in error.errors()]
    return error_response("INVALID_INPUT", "Some fields are missing or invalid.", 422, {"fields": fields})


@app.exception_handler(HTTPException)
def on_http_error(_: Request, error: HTTPException) -> JSONResponse:
    """The framework's own refusals, such as a wrong method, in the same shape as ours."""
    return error_response(str(error.detail).upper().replace(" ", "_"), str(error.detail), error.status_code)


@app.exception_handler(Exception)
def on_crash(_: Request, error: Exception) -> JSONResponse:
    log.error("unhandled_error", exc_info=error)
    return error_response("INTERNAL_ERROR", "Something went wrong on our side.", 500)


@app.get("/healthz", tags=["ops"])
def health() -> dict[str, str]:
    """The process is up. Does not touch the database."""
    return {"status": "ok"}


@app.get("/readyz", tags=["ops"])
def ready() -> Response:
    """The database is reachable and seeded."""
    try:
        with transaction() as db:
            dishes = db.scalar(select(func.count()).select_from(Dish))
    except Exception:
        log.exception("not_ready")
        return JSONResponse({"status": "database unavailable"}, status_code=503)
    if not dishes:
        return JSONResponse({"status": "not seeded"}, status_code=503)
    return JSONResponse({"status": "ready", "dishes": dishes, "genie": "llm" if settings.llm_enabled else "rules"})


app.include_router(accounts.router)
app.include_router(commerce.router)
app.include_router(chat.router)
# A Route (not a Mount) keeps the path exactly /mcp, with no redirect to /mcp/.
app.router.routes.append(Route("/mcp", endpoint=mcp_app))


@app.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)
def web_app(path: str) -> Response:
    if path.startswith(("api/", "mcp")):
        return error_response("NOT_FOUND", "No such endpoint.", 404)
    return serve(path) or error_response("NOT_FOUND", "There is no such page.", 404)
