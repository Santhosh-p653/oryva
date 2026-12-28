#!/usr/bin/env bash
# Temporary one-shot helper to enable Caddy HTTPS for oryva.duckdns.org on Lightsail.
# Updates ORYVA_DOMAIN, ORYVA_PUBLIC_URL, and ORYVA_COOKIE_SECURE in ~/oryva/deploy/.env
# (preserving SARVAM_API_KEY and all other keys without printing them), pulls latest images,
# starts the HTTPS Caddy profile, and checks https://oryva.duckdns.org.
# Delete this file after running.
set -euo pipefail

DOMAIN="${ORYVA_DOMAIN:-oryva.duckdns.org}"
REPO_DIR="$HOME/oryva"
DEPLOY_DIR="$REPO_DIR/deploy"
ENV_FILE="$DEPLOY_DIR/.env"

if [ ! -f "$ENV_FILE" ]; then
  echo "ERROR: $ENV_FILE not found."
  exit 1
fi

echo "1. Pulling latest repository changes..."
cd "$REPO_DIR"
git pull origin master

echo "2. Updating deploy/.env for https://${DOMAIN} (secrets untouched & hidden)..."
cd "$DEPLOY_DIR"
cp "$ENV_FILE" "$ENV_FILE.bak"
chmod 600 "$ENV_FILE.bak" "$ENV_FILE"

upsert() {
  local key="$1"
  local val="$2"
  if grep -qE "^${key}=" "$ENV_FILE"; then
    grep -vE "^${key}=" "$ENV_FILE" > "$ENV_FILE.tmp"
    mv "$ENV_FILE.tmp" "$ENV_FILE"
  fi
  printf '%s=%s\n' "$key" "$val" >> "$ENV_FILE"
}

upsert ORYVA_DOMAIN "$DOMAIN"
upsert ORYVA_PUBLIC_URL "https://${DOMAIN}"
upsert ORYVA_COOKIE_SECURE "true"
chmod 600 "$ENV_FILE"

echo "3. Pulling latest GHCR images and starting Caddy HTTPS profile..."
sudo docker compose --profile https pull
sudo docker compose --profile https up -d --remove-orphans
sudo docker compose --profile https ps

echo "4. Waiting for Let's Encrypt certificate on https://${DOMAIN}..."
for i in $(seq 1 30); do
  if curl -sf "https://${DOMAIN}/" >/dev/null; then
    echo "LIVE HTTPS: https://${DOMAIN}"
    exit 0
  fi
  sleep 3
done
echo "WARNING: https://${DOMAIN} did not respond yet. Check:"
echo "  - TCP 80 and 443 open in AWS Lightsail Networking -> IPv4 Firewall"
echo "  - sudo docker compose --profile https logs caddy"
exit 1
