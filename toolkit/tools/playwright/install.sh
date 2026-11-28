#!/usr/bin/env bash
# (Re)create the shared Playwright setup on this host — idempotent.
#   1. image playwright-runtime:1.65.2 (jobs-assistant-applier + chmod 711 /root)
#   2. container playwright-server on ws://127.0.0.1:3001/
#   3. ~/.local/bin/playwright wrapper + ~/PLAYWRIGHT.md
#   (agent rules are managed by toolkit/install.sh)
set -euo pipefail
cd "$(dirname "$0")"
IMG=playwright-runtime:1.65.2

docker build -q -t "$IMG" . >/dev/null
docker rm -f playwright-server >/dev/null 2>&1 || true
docker run -d --name playwright-server --restart unless-stopped --network host \
  --memory 1g --shm-size 512m -u "$(id -u):$(id -g)" -e HOME=/tmp \
  -e PLAYWRIGHT_BROWSERS_PATH=/root/.cache/ms-playwright \
  --entrypoint python "$IMG" -m playwright run-server --host 127.0.0.1 --port 3001 >/dev/null

install -m 755 playwright "$HOME/.local/bin/playwright"
cp README.md "$HOME/PLAYWRIGHT.md"

# agent rules/pointers are managed by toolkit/install.sh
echo "playwright-server: $(docker inspect -f '{{.State.Status}}' playwright-server) on ws://127.0.0.1:3001/"
