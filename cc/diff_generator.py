from __future__ import annotations
from pathlib import Path
from typing import Optional, Iterable
import difflib

def _ensure_text(s: Optional[str]) -> str:
    return "" if s is None else s

def generate_unified_diff(
    old_content: Optional[str],
    new_content: str,
    filename: str,
    context_lines: int = 3,
) -> str:
    """
    Generate a unified diff for a single file.
    - old_content can be None for new files (treated as empty).
    - filename is used to label `a/` and `b/` paths in the diff header.
    """
    old_text = _ensure_text(old_content).splitlines(keepends=True)
    new_text = _ensure_text(new_content).splitlines(keepends=True)
    a = f"a/{filename}"
    b = f"b/{filename}"
    diff_iter: Iterable[str] = difflib.unified_diff(
        old_text, new_text, fromfile=a, tofile=b, n=context_lines
    )
    return "".join(diff_iter)

def read_text_if_exists(path: Path) -> Optional[str]:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None