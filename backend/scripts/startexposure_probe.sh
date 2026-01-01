#!/usr/bin/env bash
set -euo pipefail
BASE="http://seestar.local:32323/api/v1/camera/0/startexposure"

# Ensure connected (form encoded)
curl -s -X PUT "http://seestar.local:32323/api/v1/camera/0/connected" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "Connected=true" --data-urlencode "ClientID=0" --data-urlencode "ClientTransactionID=0" >/dev/null

run() {
  desc="$1"; shift
  echo
  echo "=== $desc ==="
  curl -s -w "\nHTTP_STATUS:%{http_code}\n" "$@" | sed -n '1,200p'
}

# tests
run "form Light=1 Duration=1.0 ClientID=0" \
  -X POST "$BASE" -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "Light=1" --data-urlencode "Duration=1.0" --data-urlencode "ClientID=0" --data-urlencode "ClientTransactionID=0"

run "form Light=true Duration=1.0" \
  -X POST "$BASE" -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "Light=true" --data-urlencode "Duration=1.0" --data-urlencode "ClientID=0" --data-urlencode "ClientTransactionID=0"

run "form Light=True Duration=1.0" \
  -X POST "$BASE" -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "Light=True" --data-urlencode "Duration=1.0" --data-urlencode "ClientID=0" --data-urlencode "ClientTransactionID=0"

run "form Light=1 Duration=1 ClientID=123/456" \
  -X POST "$BASE" -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "Light=1" --data-urlencode "Duration=1" --data-urlencode "ClientID=123" --data-urlencode "ClientTransactionID=456"

run "PUT form Light=1 Duration=1" \
  -X PUT "$BASE" -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "Light=1" --data-urlencode "Duration=1" --data-urlencode "ClientID=0" --data-urlencode "ClientTransactionID=0"

run "json {Light:1,Duration:1}" \
  -X POST "$BASE" -H "Content-Type: application/json" -d '{"Light":1,"Duration":1,"ClientID":0,"ClientTransactionID":0}'

run "json lowercase keys" \
  -X POST "$BASE" -H "Content-Type: application/json" -d '{"light":1,"duration":1,"ClientID":0,"ClientTransactionID":0}'

run "multipart form" \
  -X POST "$BASE" -F 'Light=1' -F 'Duration=1' -F 'ClientID=0' -F 'ClientTransactionID=0'

run "form ExposureTime field" \
  -X POST "$BASE" -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "ExposureTime=1.0" --data-urlencode "Light=1" --data-urlencode "ClientID=0" --data-urlencode "ClientTransactionID=0"

run "form DurationSec" \
  -X POST "$BASE" -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "DurationSec=1.0" --data-urlencode "Light=1" --data-urlencode "ClientID=0" --data-urlencode "ClientTransactionID=0"

run "form LightFrame true" \
  -X POST "$BASE" -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "LightFrame=true" --data-urlencode "Duration=1" --data-urlencode "ClientID=0" --data-urlencode "ClientTransactionID=0"

run "form IsLight true" \
  -X POST "$BASE" -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "IsLight=true" --data-urlencode "Duration=1" --data-urlencode "ClientID=0" --data-urlencode "ClientTransactionID=0"

run "form Shutter True" \
  -X POST "$BASE" -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "Shutter=True" --data-urlencode "Duration=1" --data-urlencode "ClientID=0" --data-urlencode "ClientTransactionID=0"

run "form FrameType=Light" \
  -X POST "$BASE" -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "FrameType=Light" --data-urlencode "Duration=1" --data-urlencode "ClientID=0" --data-urlencode "ClientTransactionID=0"

run "form extra fields BinX/BinY" \
  -X POST "$BASE" -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "Light=1" --data-urlencode "Duration=1" --data-urlencode "BinX=1" --data-urlencode "BinY=1" --data-urlencode "ClientID=0" --data-urlencode "ClientTransactionID=0"

run "form Duration 0.1" \
  -X POST "$BASE" -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "Light=1" --data-urlencode "Duration=0.1" --data-urlencode "ClientID=0" --data-urlencode "ClientTransactionID=0"

run "form include ExposureTime and Duration" \
  -X POST "$BASE" -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "Light=1" --data-urlencode "Duration=1" --data-urlencode "ExposureTime=1" --data-urlencode "ClientID=0" --data-urlencode "ClientTransactionID=0"

echo
echo "Probe script finished"
