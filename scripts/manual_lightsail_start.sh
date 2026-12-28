#!/usr/bin/env bash
# Temporary one-shot helper for first manual Lightsail boot (delete after deploy).
# Reads SARVAM_API_KEY from ~/oryva/.env without printing it, adds 2 GB swap,
# installs Docker, configures ~/oryva/deploy/.env, and starts Oryva on port 3000.
set -euo pipefail

PUBLIC_IP="$(curl -s https://checkip.amazonaws.com || echo '43.205.196.236')"

# 1. Add 2 GB swap (smooth on 1 GB RAM)
if [ ! -f /swapfile ]; then
  sudo fallocate -l 2G /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile
  sudo swapon /swapfile
  echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
fi

# 2. Install Docker + Compose plugin
if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com | sudo sh
fi

# 3. Write ~/oryva/deploy/.env (never prints key value)
cd ~/oryva/deploy
SARVAM_LINE="$(grep '^SARVAM_API_KEY=' ~/oryva/.env 2>/dev/null || echo 'SARVAM_API_KEY=')"
cat > .env <<EOF
ORYVA_IMAGE_REPO=santhosh-p653/oryva
ORYVA_IMAGE_TAG=latest
ORYVA_PUBLIC_URL=http://${PUBLIC_IP}:3000
ORYVA_COOKIE_SECURE=false
ORYVA_PORT=3000
${SARVAM_LINE}
EOF
chmod 600 .env

# 4. Pull pre-built GHCR images and start Oryva
sudo docker compose pull
sudo docker compose up -d
sudo docker compose ps

echo "Waiting for Oryva on port 3000..."
for i in $(seq 1 30); do
  if curl -sf http://127.0.0.1:3000/ >/dev/null; then
    echo "LIVE: http://${PUBLIC_IP}:3000"
    exit 0
  fi
  sleep 2
done
echo "ERROR: Oryva did not respond on port 3000 yet. Check: sudo docker compose logs"
exit 1
