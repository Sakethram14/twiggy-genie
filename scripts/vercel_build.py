"""Build step on Vercel: build the web app, then migrate and seed the database.

Runs once per deployment. Both database steps are safe to repeat.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*command: str, cwd: str) -> None:
    print("$", " ".join(command), flush=True)
    subprocess.run(command, cwd=ROOT / cwd, check=True)


run("npm", "ci", "--include=dev", "--no-audit", "--no-fund", cwd="frontend")
run("npm", "run", "build", cwd="frontend")
shutil.rmtree(ROOT / "frontend" / "node_modules")  # 100 MB the running app does not need

if os.environ.get("DATABASE_URL"):
    run(sys.executable, "-m", "alembic", "upgrade", "head", cwd="backend")
    run(sys.executable, "-m", "app.seed", cwd="backend")
else:
    # The very first deployment happens before a database is attached to the project.
    print("DATABASE_URL is not set: skipping migration and seeding. Attach a database and redeploy.")
