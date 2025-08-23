#!/usr/bin/env bash
set -euo pipefail
echo "— CC STATUS —"
if [ -f STATUS.md ]; then
  echo "[Summary from STATUS.md]"
  head -n 40 STATUS.md || true
  echo ""
fi
echo "[Health endpoint]"
(curl -sS --max-time 2 http://127.0.0.1:5050/health || echo "health: unreachable") | sed -e 's/^/  /'
echo ""
echo "[Processes]"
ps -eo pid,pcpu,pmem,comm --sort=-pcpu | head -n 8 | sed -e 's/^/  /'
echo ""
echo "[Ports]"
(command -v ss >/dev/null && ss -lntp) || (command -v lsof >/dev/null && lsof -i -P -n | head -n 15) || echo "No port tool available"
echo ""
echo "[Disk/Mem]"
(df -h . | sed -e 's/^/  /'; echo ""; free -m | sed -e 's/^/  /') 2>/dev/null || true