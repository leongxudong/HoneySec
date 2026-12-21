#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
if ! command -v docker >/dev/null; then
  echo "Install Docker Engine 28+ with Compose v2, then run this script again." >&2
  exit 1
fi
major="$(docker version --format '{{.Server.Version}}' | cut -d. -f1)"
if ! [[ "$major" =~ ^[0-9]+$ ]] || (( major < 28 )); then
  echo "Docker Engine 28+ is required for the documented loopback binding behavior." >&2
  exit 1
fi
docker compose version
docker compose up -d --build --wait --wait-timeout 180
docker compose run --rm --build --no-deps -T selftest
printf '\nHoneySec detected all three synthetic login attempts. Dashboard: http://127.0.0.1:8088\n'
printf 'Stop: docker compose down (events preserved).\n'
