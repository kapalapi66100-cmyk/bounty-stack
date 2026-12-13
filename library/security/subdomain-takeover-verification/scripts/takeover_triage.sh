#!/usr/bin/env bash
# Deterministic first-pass triage for one takeover candidate.
# Usage: bash takeover_triage.sh www.example.com api.example.com
set -u

for host in "$@"; do
  echo "===== $host ====="
  echo '-- DNS --'
  dig +short "$host" CNAME
  dig +short "$host" A
  echo '-- HTTP fingerprint --'
  curl -sS --max-time 15 -D - -o /tmp/takeover_body \
    "https://$host/" | grep -iE '^(HTTP/|server:|location:)' || true
  grep -oiE '<title>[^<]+' /tmp/takeover_body | head -3
  echo '-- wildcard sanity --'
  dig +short "random-$RANDOM-$host" A | head -2
  echo
  break
done
