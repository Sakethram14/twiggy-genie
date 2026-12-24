"""Serving the built web app, and the security headers every response carries."""

import hashlib
import mimetypes
from pathlib import Path

from fastapi.responses import FileResponse, Response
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


def serve(path: str) -> Response | None:
    """A built file, or index.html for the app's own addresses such as /orders, so they survive a reload."""
    root = get_settings().frontend_dist.resolve()
    file = (root / path).resolve()
    if path.startswith("assets/"):
        # Vite puts a hash of the content in every name here, so these files never change. An old tab asking for a
        # replaced script must get a 404, not HTML.
        found = file.is_file() and file.is_relative_to(root / "assets")
        return FileResponse(file, headers={"Cache-Control": "public, max-age=31536000, immutable"}) if found else None
    if not (path and file.is_file() and file.is_relative_to(root)):
        file = root / "index.html"
    return _always_checked(file) if file.is_file() else None


def _always_checked(file: Path) -> Response:
    """The browser asks each time whether its copy is current. FileResponse would answer from the file's date and size,
    which can stay the same across deployments, and returning visitors would keep the old app. So we compare content."""
    content = file.read_bytes()
    tag = hashlib.sha256(content).hexdigest()[:32]
    media_type = mimetypes.guess_type(file.name)[0]
    return Response(content, media_type=media_type, headers={"Cache-Control": "no-cache", "ETag": f'"{tag}"'})
