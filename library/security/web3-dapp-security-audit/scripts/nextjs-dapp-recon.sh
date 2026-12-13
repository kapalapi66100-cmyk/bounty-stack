#!/usr/bin/env bash
# Next.js dApp recon — extract API routes, secrets, and contracts from JS bundles
# Usage: ./nextjs-dapp-recon.sh https://target.com
# Output: prints all findings, saves combined JS to /tmp/target_all_js.txt

set -e
TARGET="${1:?Usage: $0 https://target.com}"
DOMAIN=$(echo "$TARGET" | sed -E 's|https?://||; s|/.*||')
TMP="/tmp/${DOMAIN}_recon"

mkdir -p "$TMP"

echo "=== [1] Fetching JS chunk list ==="
CHUNKS=$(curl -sk "$TARGET" | grep -oP '/_next/static/chunks/[^"]+\.js' | sort -u)
COUNT=$(echo "$CHUNKS" | wc -l)
echo "Found $COUNT chunks"

echo ""
echo "=== [2] Downloading all chunks ==="
> "$TMP/all_js.txt"
for chunk in $CHUNKS; do
  content=$(curl -sk "${TARGET}${chunk}" 2>/dev/null)
  echo "$content" >> "$TMP/all_js.txt"
  echo "  ${chunk} → $(echo "$content" | wc -c) bytes"
done
TOTAL=$(wc -c < "$TMP/all_js.txt")
echo "Combined: $TOTAL bytes → $TMP/all_js.txt"

echo ""
echo "=== [3] API Routes (baseUrl+ pattern) ==="
grep -oP '(?:this\.baseUrl\+?|baseUrl\+?)"(api/[^"]+)"' "$TMP/all_js.txt" | grep -oP '"api/[^"]+"' | tr -d '"' | sort -u | tee "$TMP/api_routes.txt"

echo ""
echo "=== [4] API Routes (concat pattern — dynamic IDs) ==="
grep -oP 'baseUrl\+?"(api/[^"]+)"\.concat' "$TMP/all_js.txt" | grep -oP '"api/[^"]+"' | tr -d '"' | sort -u | tee -a "$TMP/api_routes.txt"
sort -u "$TMP/api_routes.txt" -o "$TMP/api_routes.txt"

echo ""
echo "=== [5] Secrets ==="
grep -oiP '(api[_-]?key|secret|token|password|private[_-]?key|auth[_-]?token|jwt|bearer)\s*[:=]\s*["\x27][^"\x27]{6,}["\x27]' "$TMP/all_js.txt" | sort -u | head -20

echo ""
echo "=== [6] Contract Addresses (0x{40}) ==="
grep -oP '0x[a-fA-F0-9]{40}' "$TMP/all_js.txt" | sort -u

echo ""
echo "=== [7] RPC URLs ==="
grep -oP 'https?://[^\s"`]+rpc[^\s"`]*' "$TMP/all_js.txt" | sort -u

echo ""
echo "=== [8] Internal URLs ==="
grep -oP 'https?://[a-zA-Z0-9._/-]+' "$TMP/all_js.txt" | grep -iE "$(echo $DOMAIN | sed 's/\./\\./g')|backend|realtime|api|internal|localhost" | sort -u

echo ""
echo "=== [9] Admin/Internal Patterns ==="
grep -oiP '(admin|internal|debug|secret|private|staff|backend)[^\s"`]{0,60}' "$TMP/all_js.txt" | sort -u | head -20

echo ""
echo "=== [10] Auth Header Construction ==="
grep -oP '.{0,80}[Aa]uthorization.{0,80}' "$TMP/all_js.txt" | head -5

echo ""
echo "=== [11] Privy App ID ==="
grep -oiP 'appId[^"]*"([^"]+)"' "$TMP/all_js.txt" | head -5
grep -oiP 'cmr[a-z0-9]{20,}' "$TMP/all_js.txt" | sort -u | head -5

echo ""
echo "=== [12] WalletConnect Project IDs ==="
grep -oiP '[a-f0-9]{32}' "$TMP/all_js.txt" | sort -u | head -10

echo ""
echo "=== DONE ==="
echo "Combined JS: $TMP/all_js.txt"
echo "API routes:  $TMP/api_routes.txt ($(wc -l < "$TMP/api_routes.txt") routes)"
echo ""
echo "Next: mass-probe each route with:"
echo "  while read route; do"
echo "    code=\$(curl -sk -o /dev/null -w '%{http_code}' \"https://api.$DOMAIN/\$route\" -H 'Origin: https://$DOMAIN')"
echo "    [ \"\$code\" != '404' ] && echo \"\$route → \$code\""
echo "  done < $TMP/api_routes.txt"
