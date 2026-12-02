#!/usr/bin/env bash
# Builds RC4-SECURITY-PATCH-DOSSIER.pdf from the HTML source with headless Chrome.
# Offline, no AWS. Requires google-chrome (or chromium) on PATH.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$HERE/RC4-SECURITY-PATCH-DOSSIER.html"
OUT="$HERE/../RC4-SECURITY-PATCH-DOSSIER.pdf"
BIN="${CHROME_BIN:-$(command -v google-chrome || command -v chromium || true)}"
[ -n "$BIN" ] || { echo "no Chrome/Chromium found" >&2; exit 1; }
"$BIN" --headless --no-sandbox --disable-gpu --no-pdf-header-footer \
  --print-to-pdf="$OUT" "file://$SRC" >/dev/null 2>&1
echo "wrote $OUT"
