#!/usr/bin/env bash
# One-time installer to make a global 'codecompanion' (and 'cc') command.
set -euo pipefail
TARGET="${HOME}/.local/bin"
mkdir -p "$TARGET"

if [[ -f "ccx" ]]; then
  cp -f "ccx" "${TARGET}/codecompanion"
else
  echo "❌ Could not find ./ccx next to this installer."
  echo "Run this script from a repo where ccx exists."
  exit 1
fi
chmod +x "${TARGET}/codecompanion"
ln -sf "${TARGET}/codecompanion" "${TARGET}/cc"

echo "✅ Installed:"
echo "  ${TARGET}/codecompanion"
echo "  ${TARGET}/cc  (alias)"
echo
echo "If needed, add to PATH:"
echo "  export PATH=\"${HOME}/.local/bin:\$PATH\""
echo
echo "Use in any project:"
echo "  cd /path/to/project"
echo "  codecompanion run ProjectManager -q \"Hello\""
echo "  codecompanion debate -q \"Should we …\""
echo "  codecompanion apply -f /tmp/patch.diff"
