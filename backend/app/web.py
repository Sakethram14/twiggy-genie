"""Serving the built web app, and the security headers every response carries."""

from fastapi.responses import FileResponse
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.config import get_settings

HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    # The page may only run and talk to our own code, and nobody may put it in a frame.
    "Content-Security-Policy": (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:; "
        "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    ),
    "Permissions-Policy": "geolocation=(self), microphone=(self), camera=()",
}
# FastAPI's own API pages load their scripts from a CDN, so the strict policy would leave them blank.
API_PAGES = ("/docs", "/redoc")


class SecurityHeadersMiddleware:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"].startswith(API_PAGES):
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for name, value in HEADERS.items():
                    headers.setdefault(name, value)
            await send(message)

        await self.app(scope, receive, send_with_headers)


def serve(path: str) -> FileResponse | None:
    """A built file, or index.html for the app's own addresses such as /orders, so they survive a reload."""
    root = get_settings().frontend_dist.resolve()
    file = (root / path).resolve()
    if path and file.is_file() and file.is_relative_to(root):
        # Vite puts a hash of the content in every name under assets/, so those files never change.
        forever = "public, max-age=31536000, immutable"
        return FileResponse(file, headers={"Cache-Control": forever if path.startswith("assets/") else "no-cache"})
    if path.startswith("assets/") or not (root / "index.html").is_file():
        return None  # an old tab asking for a replaced script must get a 404, not HTML
    return FileResponse(root / "index.html", headers={"Cache-Control": "no-cache"})
