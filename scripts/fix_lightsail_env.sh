#!/usr/bin/env bash
# Temporary one-shot helper to copy Sarvam config from ~/oryva/.env into ~/oryva/deploy/.env,
# pull the latest GHCR images, restart Oryva, and verify /health (ai_configured).
# Never prints any secret or API key. Delete this file after running.
set -euo pipefail

REPO_DIR="$HOME/oryva"
SRC_ENV="$REPO_DIR/.env"
DEPLOY_DIR="$REPO_DIR/deploy"
DST_ENV="$DEPLOY_DIR/.env"

if [ ! -f "$SRC_ENV" ]; then
  echo "ERROR: $SRC_ENV not found."
  exit 1
fi
if [ ! -f "$DST_ENV" ]; then
  echo "ERROR: $DST_ENV not found."
  exit 1
fi

echo "1. Updating repo..."
cd "$REPO_DIR"
git pull origin master

echo "2. Backing up deploy/.env and syncing Sarvam settings (values hidden)..."
cp "$DST_ENV" "$DST_ENV.bak"
chmod 600 "$DST_ENV.bak" "$DST_ENV"

upsert_from_src() {
  local key="$1"
  local line
  line="$(grep -E "^${key}=" "$SRC_ENV" | tail -n 1 || true)"
  [ -z "$line" ] && return 0
  if grep -qE "^${key}=" "$DST_ENV"; then
    # Delete existing entry (may be blank) and append the line from repo .env.
    grep -vE "^${key}=" "$DST_ENV" > "$DST_ENV.tmp"
    mv "$DST_ENV.tmp" "$DST_ENV"
  fi
  printf '%s\n' "$line" >> "$DST_ENV"
  echo "   synced: ${key}"
}

for k in SARVAM_API_KEY SARVAM_ORG_ID SARVAM_WORKSPACE_ID SARVAM_APP_ID ORYVA_AI_DAILY_BUDGET_INR; do
  upsert_from_src "$k"
done
chmod 600 "$DST_ENV"

echo "3. Pulling latest images and restarting containers..."
cd "$DEPLOY_DIR"
sudo docker compose pull
sudo docker compose up -d --remove-orphans

echo "4. Checking backend /health..."
sleep 4
sudo docker compose exec -T backend python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/health').read().decode())"

echo "5. Done. If ai_configured is true, Listen and Go deeper (outline & analogy) are now enabled."
echo "   Reminder: remove AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY from ~/oryva/.env when convenient."
