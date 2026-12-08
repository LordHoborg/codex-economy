"""Deterministic local workspace suggestions. Never upload or auto-select files."""
import os
from pathlib import Path
import re
import shutil
import subprocess

import workspace

def suggest(root, task, limit=30):
    root = Path(root).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Select an existing project directory.")
    if not 1 <= limit <= 100:
        raise ValueError("Suggestion limit must be 1–100.")
    words = set(w.lower() for w in re.findall(r"[\w.-]{3,}", task)[:80])
    words -= {"the", "and", "for", "this", "that", "with", "fix", "please", "file", "code", "project"}
    git = shutil.which("git")
    names = []
    if git:
        try:
            proc = subprocess.run([git, "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                                  capture_output=True, timeout=8)
            if proc.returncode == 0 and len(proc.stdout) <= 4_000_000:
                names = proc.stdout.decode("utf-8", errors="replace").split("\0")
        except (OSError, subprocess.TimeoutExpired):
            pass
    if not names:
        count = 0
        for directory, dirs, files in os.walk(root, followlinks=False):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d.lower() not in workspace.DENIED
                       and not (Path(directory) / d).is_symlink() and d not in ("dist", "build", "vendor")]
            for name in files:
                count += 1
                if count > 10000:
                    break
                names.append((Path(directory) / name).relative_to(root).as_posix())
            if count > 10000:
                break
    scored = []
    for name in sorted(set(names))[:20000]:
        if not name:
            continue
        try:
            path = workspace.safe_path(root, name)
            if not path.is_file() or path.stat().st_size > workspace.MAX_FILE or path.stat().st_nlink != 1:
                continue
        except (ValueError, OSError):
            continue
        lower = name.lower()
        base = path.stem.lower()
        score = sum(6 if w == base else 3 if w in lower else 0 for w in words)
        # Inspect a small prefix locally only for task words; do not retain the contents.
        if words and score < 6:
            try:
                with path.open("rb") as f:
                    sample = f.read(2048).decode("utf-8", errors="ignore").lower()
                score += min(4, sum(1 for w in words if w in sample))
            except OSError:
                continue
        if lower.endswith(("readme.md", "pyproject.toml", "package.json")):
            score += 1
        scored.append({"path": name, "score": score, "bytes": path.stat().st_size})
    return sorted(scored, key=lambda x: (-x["score"], x["path"]))[:limit]
