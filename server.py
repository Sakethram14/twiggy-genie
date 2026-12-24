"""Vercel's entry point. Vercel looks for `app` here; everything else lives in backend/."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "backend"))

from app.main import app

__all__ = ["app"]
