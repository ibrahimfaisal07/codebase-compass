import os
from pathlib import Path

# When running pytest directly on Windows/macOS (outside Docker and CI),
# .env uses Docker's "@db:" hostname, which isn't resolvable on the host.
# Swap "@db:" -> "@localhost:" automatically so `python -m pytest` just works.
if "DATABASE_URL" not in os.environ and not Path("/.dockerenv").exists():
    env_file = Path(".env")
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if line.startswith("DATABASE_URL="):
                url = line.split("=", 1)[1].strip()
                if "@db:" in url:
                    os.environ["DATABASE_URL"] = url.replace("@db:", "@localhost:", 1)
                break
