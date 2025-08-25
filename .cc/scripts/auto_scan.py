#!/usr/bin/env python3
"""
CodeCompanion Auto-Scan
 - Creates/refreshes a lightweight project snapshot
 - Writes:
     .cc/plan/scan.json   (file tree + fingerprints + stack hints)
     .cc/plan/current.json (augmented with detected info if missing)
 - Pure local, no network; safe to run anytime.
"""

from __future__ import annotations
import os
import json
import time
import hashlib
from pathlib import Path
from typing import Dict, Any, List, Tuple
import subprocess

ROOT = Path(__file__).resolve().parents[2]  # repo root
PLAN_DIR = ROOT / ".cc" / "plan"
SCAN_PATH = PLAN_DIR / "scan.json"
CURRENT_PATH = PLAN_DIR / "current.json"

EXCLUDE_DIRS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".cc",
    "dist",
    "build",
    ".pytest_cache",
    ".mypy_cache",
    ".next",
    ".nuxt",
    ".cache",
}
EXCLUDE_FILES = {".DS_Store"}


def _hash_file(p: Path, max_bytes: int = 256 * 1024) -> str:
    try:
        h = hashlib.sha256()
        with p.open("rb") as f:
            h.update(f.read(max_bytes))
        return h.hexdigest()
    except Exception:
        return ""


def _detect_stack(files: List[str]) -> Dict[str, Any]:
    lower = [f.lower() for f in files]
    py = any(f.endswith(".py") for f in lower)
    req = any("requirements.txt" in f for f in lower)
    fastapi = any("fastapi" in f for f in lower)
    streamlit = any("streamlit" in f for f in lower)
    flask = any("flask" in f for f in lower)
    package_json = any(f.endswith("package.json") for f in lower)
    templates = any("/templates/" in f or f.startswith("templates/") for f in lower)
    static = any("/static/" in f or f.startswith("static/") for f in lower)
    db_sqlite = any(f.endswith(".db") or f.endswith(".sqlite") for f in lower)
    tailwind = any("tailwind.config" in f for f in lower)

    hints = []
    if fastapi:
        hints.append("fastapi")
    if flask:
        hints.append("flask")
    if streamlit:
        hints.append("streamlit")
    if package_json:
        hints.append("node")
    if templates:
        hints.append("templates")
    if static:
        hints.append("static")
    if tailwind:
        hints.append("tailwind")
    if db_sqlite:
        hints.append("sqlite")
    if py and req:
        hints.append("python")

    return {
        "python": py,
        "requirements_txt": req,
        "fastapi": fastapi,
        "flask": flask,
        "streamlit": streamlit,
        "node": package_json,
        "templates": templates,
        "static": static,
        "tailwind": tailwind,
        "sqlite": db_sqlite,
        "hints": hints,
    }


def _walk(max_files: int = 4000) -> Tuple[List[Dict[str, Any]], List[str]]:
    files_meta: List[Dict[str, Any]] = []
    seen_paths: List[str] = []
    count = 0
    for dirpath, dirnames, filenames in os.walk(ROOT):
        rel_dir = os.path.relpath(dirpath, ROOT)
        # prune excluded dirs
        dirnames[:] = [d for d in dirnames if d not in EXCLUDE_DIRS]
        for name in filenames:
            if name in EXCLUDE_FILES:
                continue
            p = Path(dirpath) / name
            rel = os.path.relpath(p, ROOT)
            seen_paths.append(rel)
            count += 1
            if count > max_files:
                continue
            try:
                st = p.stat()
            except Exception:
                continue
            files_meta.append(
                {
                    "path": rel.replace("\\", "/"),
                    "size": st.st_size,
                    "mtime": int(st.st_mtime),
                    "sha256_256k": _hash_file(p),
                }
            )
    return files_meta, seen_paths


def _repo_commit_time() -> int:
    try:
        res = subprocess.run(
            ["git", "log", "-1", "--format=%ct"], capture_output=True, text=True
        )
        if res.returncode == 0 and res.stdout.strip().isdigit():
            return int(res.stdout.strip())
    except Exception:
        pass
    return 0


def ensure_dirs():
    PLAN_DIR.mkdir(parents=True, exist_ok=True)


def write_json(p: Path, data: Any):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2), encoding="utf-8")


def load_json(p: Path) -> Any:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def run_scan() -> Dict[str, Any]:
    ensure_dirs()
    files_meta, flat = _walk()
    stack = _detect_stack(flat)
    scan = {
        "scanned_at": int(time.time()),
        "repo_last_commit": _repo_commit_time(),
        "file_count": len(flat),
        "files": files_meta,
        "stack": stack,
        "entrypoints": [
            p for p in flat if p.endswith("app.py") or p.endswith("main.py")
        ][:8],
        "templates": [p for p in flat if p.startswith("templates/")][:100],
        "static": [p for p in flat if p.startswith("static/")][:100],
        "package_manifests": [
            p
            for p in flat
            if p in ("requirements.txt", "pyproject.toml", "package.json")
        ],
    }
    write_json(SCAN_PATH, scan)
    # Initialize/augment current.json
    current = load_json(CURRENT_PATH) or {
        "project": "Unknown",
        "version": "1.0",
        "milestone": "Unassigned",
        "scope": {"in": [], "out": []},
        "acceptance_criteria": [],
        "owners": {"pm": "ProjectManager"},
    }
    # Merge detected hints (non-destructive)
    current.setdefault("detected", {})
    current["detected"].update(
        {
            "stack": scan["stack"],
            "entrypoints": scan["entrypoints"],
            "has_templates": scan["stack"]["templates"],
            "has_static": scan["stack"]["static"],
        }
    )
    write_json(CURRENT_PATH, current)
    return scan


if __name__ == "__main__":
    out = run_scan()
    print(
        json.dumps(
            {"ok": True, "scanned_at": out["scanned_at"], "files": out["file_count"]},
            indent=2,
        )
    )
