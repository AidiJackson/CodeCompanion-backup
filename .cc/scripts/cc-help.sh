#!/usr/bin/env bash
set -euo pipefail
cat <<'TXT'
Commands you can run in the Shell:
  cchelp          → show this help
  ccstatus        → quick status snapshot
  ccrollback TAG  → reset to a saved rollback tag (see tags below)
  ./cc check      → verify API keys/models
  ./cc ping       → quick latency check
  ./cc run <obj>  → run CodeCompanion objective
Rollback tags (if git allowed): cc_rp_*
TXT