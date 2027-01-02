#!/usr/bin/env bash
set -euo pipefail
# One-click public npm publisher for civicpolicydesk-policy-thresholds-2027 (v12.1.0)
# Usage:
#   export NPM_TOKEN="npm_xxxxxxxxxxxxxxxxxxxx"
#   bash npm_package/publish_npm.sh

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [[ -z "${NPM_TOKEN:-}" ]]; then
  echo "❌ Missing environment variable: NPM_TOKEN"
  echo "Create a Granular Access Token (Read & Write for packages) at https://www.npmjs.com/settings/~/tokens"
  echo "Then run: NPM_TOKEN=npm_xxx bash npm_package/publish_npm.sh"
  exit 1
fi

TMP_RC="$(mktemp)"
trap 'rm -f "$TMP_RC"' EXIT
printf "//registry.npmjs.org/:_authToken=%s
" "$NPM_TOKEN" > "$TMP_RC"

echo "🔍 Checking npm auth..."
npm --userconfig "$TMP_RC" whoami

echo "📦 Dry-run verification..."
npm pack --dry-run

echo "🚀 Publishing civicpolicydesk-policy-thresholds-2027@12.1.0 to npmjs.com..."
npm --userconfig "$TMP_RC" publish --access public

echo "✅ Verifying public registry HTTP 200..."
curl -fsSI "https://registry.npmjs.org/civicpolicydesk-policy-thresholds-2027" | head -n 5
