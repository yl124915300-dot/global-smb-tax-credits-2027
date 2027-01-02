#!/usr/bin/env bash
set -euo pipefail
# One-click public npm publisher for civicpolicydesk-policy-thresholds-2027 (v12.1.0)
# Supports BOTH interactive `npm login` session AND `NPM_TOKEN` env var:
#   Option A (10s interactive): npm login && bash growth_engines/global-smb-tax-credits-2027/npm_package/publish_npm.sh
#   Option B (token):           NPM_TOKEN=npm_xxx bash growth_engines/global-smb-tax-credits-2027/npm_package/publish_npm.sh

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

NPM_BIN="${NPM_BIN:-$(command -v npm || echo /Users/yulei/.local/node-v24.20.0-darwin-arm64/bin/npm)}"

if [[ -n "${NPM_TOKEN:-}" ]]; then
  TMP_RC="$(mktemp)"
  trap 'rm -f "$TMP_RC"' EXIT
  printf "//registry.npmjs.org/:_authToken=%s\n" "$NPM_TOKEN" > "$TMP_RC"
  echo "🔍 Checking npm auth via NPM_TOKEN..."
  "$NPM_BIN" --userconfig "$TMP_RC" whoami
  echo "📦 Dry-run verification..."
  "$NPM_BIN" pack --dry-run
  echo "🚀 Publishing civicpolicydesk-policy-thresholds-2027@12.1.0 to npmjs.com..."
  "$NPM_BIN" --userconfig "$TMP_RC" publish --access public
else
  echo "🔍 Checking existing local npm login session..."
  if ! "$NPM_BIN" whoami >/dev/null 2>&1; then
    echo "❌ Not logged in to npm and NPM_TOKEN is unset."
    echo "👉 Run this 10-second command in your terminal:"
    echo "   npm login && bash growth_engines/global-smb-tax-credits-2027/npm_package/publish_npm.sh"
    exit 1
  fi
  echo "✅ Logged in as: $("$NPM_BIN" whoami)"
  echo "📦 Dry-run verification..."
  "$NPM_BIN" pack --dry-run
  echo "🚀 Publishing civicpolicydesk-policy-thresholds-2027@12.1.0 to npmjs.com..."
  "$NPM_BIN" publish --access public
fi

echo "✅ Verifying public registry HTTP 200..."
curl -fsSI "https://registry.npmjs.org/civicpolicydesk-policy-thresholds-2027" | head -n 5
