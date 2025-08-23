#!/usr/bin/env bash
set -euo pipefail

ROOT="$(pwd)"
CLI_MAIN=""
CLI_ALT=""

# 1) discover CLI targets
[[ -f cc_cli/main.py ]] && CLI_MAIN="cc_cli/main.py"
[[ -f cc_cli/__main__.py ]] && CLI_ALT="cc_cli/__main__.py"

if [[ -z "$CLI_MAIN$CLI_ALT" ]]; then
  echo "No cc_cli entrypoint found; scanning for *cli*.py…"
  CAND=$(grep -RIl --include='*.py' -E 'if __name__.*__main__' . | grep -i 'cli' | head -n 1 || true)
  if [[ -n "$CAND" ]]; then
    CLI_MAIN="$CAND"
  else
    echo "Could not locate a CLI entrypoint automatically."
  fi
fi

# 2) ensure __init__.py for top-level packages
ensure_init() {
  local d="$1"
  if [[ -d "$d" ]]; then
    [[ -f "$d/__init__.py" ]] || printf "# pkg init\n" > "$d/__init__.py"
  fi
}
for d in cc_cli services agents core src app codecompanion; do
  ensure_init "$d"
done

# 3) inject sys.path shim
inject_shim() {
  local file="$1"
  [[ -z "$file" ]] && return 0
  [[ -f "$file" ]] || return 0
  if grep -q "CC_SYS_PATH_SHIM" "$file"; then
    echo "Shim already present in $file"
    return 0
  fi
  cp "$file" "$file.bak"
  awk 'NR==1{print "import sys, pathlib  # CC_SYS_PATH_SHIM"; print "ROOT = pathlib.Path(__file__).resolve().parents[1]"; print "p=str(ROOT)"; print "sys.path.insert(0,p) if p not in sys.path else None"}1' "$file.bak" > "$file"
  echo "Injected sys.path shim into $file"
}

inject_shim "$CLI_MAIN"
inject_shim "$CLI_ALT"

# 4) optional: editable install if pyproject exists
if [[ -f pyproject.toml ]]; then
  echo "pyproject.toml found — attempting editable install…"
  python -m pip install -U pip setuptools wheel >/dev/null
  python -m pip install -e . || echo "Editable install failed (non-fatal)."
fi

echo "DONE"
