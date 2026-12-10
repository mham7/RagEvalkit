import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def git_sha() -> str | None:
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=5)
        return out.stdout.strip() if out.returncode == 0 else None
    except OSError:
        return None


def save_run(directory: Path, run: dict) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    run = {"timestamp": now.isoformat(timespec="seconds"), "git_sha": git_sha(), **run}
    path = directory / f"{now.strftime('%Y%m%dT%H%M%S%fZ')}.json"
    path.write_text(json.dumps(run, indent=2), encoding="utf-8")
    return path


def load_runs(directory: Path) -> list[dict]:
    """Oldest first. Unreadable files are skipped so one bad file doesn't break the dashboard."""
    runs = []
    for path in sorted(directory.glob("*.json")):
        try:
            runs.append({"id": path.stem, **json.loads(path.read_text(encoding="utf-8"))})
        except (OSError, ValueError):
            continue
    return runs
