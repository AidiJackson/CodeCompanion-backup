import subprocess
import os
import hashlib
from security.path_validator import PathValidator


def run_cmd(cmd: str):
    """Execute command safely without shell injection vulnerability"""
    import shlex
    if isinstance(cmd, str):
        # Parse command string safely
        cmd_list = shlex.split(cmd)
    else:
        cmd_list = cmd
    p = subprocess.run(cmd_list, shell=False, text=True, capture_output=True)
    return {"code": p.returncode, "stdout": p.stdout, "stderr": p.stderr}


def apply_patch(patch_text: str):
    # Try apply unified diff with path validation
    validator = PathValidator()
    tmp = ".cc/.tmp.patch"
    
    # Validate the temporary patch file path
    is_valid, safe_path, error = validator.validate_path(tmp, 'write')
    if not is_valid:
        return {"code": -1, "stdout": "", "stderr": f"Path validation failed: {error.message}"}
    
    os.makedirs(".cc", exist_ok=True)
    with open(safe_path, "w", encoding="utf-8") as f:
        f.write(patch_text)
    r = run_cmd(f"git apply -p0 {tmp}")  # first try
    if r["code"] != 0:
        r = run_cmd(f"git apply -p0 -3 {tmp}")  # fallback with 3-way
    return r


def file_hash(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()[:8]


def load_repo_map(root="."):
    out = run_cmd("git ls-files")
    files = out["stdout"].splitlines() if out["code"] == 0 else []
    return files
