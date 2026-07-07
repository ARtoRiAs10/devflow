#!/usr/bin/env bash
# Checks health endpoints on localhost (for local dev) or a given ALB DNS name
# Usage: bash scripts/health-check.sh [ALB_DNS]

set -euo pipefail

BASE="${1:-localhost}"
USER_URL="http://${BASE}:8000/health"
PRODUCT_URL="http://${BASE}:8001/health"

check() {
    local name=$1 url=$2
    local status
    status=$(curl -sf -o /dev/null -w "%{http_code}" "$url" || echo "000")
    if [ "$status" == "200" ]; then
        echo "  ✓ $name is healthy ($url)"
    else
        echo "  ✗ $name is UNHEALTHY — HTTP $status ($url)"
        exit 1
    fi
}

echo "DevFlow health check — $(date)"
check "User Service"    "$USER_URL"
check "Product Service" "$PRODUCT_URL"
echo "All services healthy."
