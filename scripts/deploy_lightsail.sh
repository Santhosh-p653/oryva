#!/usr/bin/env bash
# Deploys the Oryva GHCR images to an AWS Lightsail instance using short-lived SSH credentials
# from `aws lightsail get-instance-access-details` (no long-lived SSH key secret needed).
# Never prints AWS keys, SARVAM_API_KEY, or SSH private keys.
#
# Required env vars:
#   AWS_REGION               e.g. ap-south-1
#   LIGHTSAIL_INSTANCE_NAME  name of your Lightsail instance
#   ORYVA_IMAGE_REPO         lowercase owner/repo on GHCR (e.g. santhosh-p653/oryva)
#   ORYVA_IMAGE_TAG          tag to deploy (e.g. v5 or latest)
#   ORYVA_PUBLIC_URL         public origin URL users visit (e.g. https://oryva.example.com)
# Optional env vars:
#   ORYVA_PORT               host port mapped to frontend container (default: 3000)
#   ORYVA_COOKIE_SECURE      "true" for HTTPS, "false" for plain HTTP (default: true)
#
# Usage:
#   scripts/deploy_lightsail.sh --dry-run
#   scripts/deploy_lightsail.sh
set -euo pipefail

DRY_RUN="false"
if [ "${1:-}" = "--dry-run" ]; then
  DRY_RUN="true"
fi

: "${AWS_REGION:?Set AWS_REGION (for example ap-south-1)}"
: "${LIGHTSAIL_INSTANCE_NAME:?Set LIGHTSAIL_INSTANCE_NAME}"
: "${ORYVA_IMAGE_REPO:?Set ORYVA_IMAGE_REPO (lowercase owner/repo)}"
: "${ORYVA_IMAGE_TAG:?Set ORYVA_IMAGE_TAG (for example v5)}"
: "${ORYVA_PUBLIC_URL:?Set ORYVA_PUBLIC_URL (for example https://oryva.example.com)}"

ORYVA_PORT="${ORYVA_PORT:-3000}"
ORYVA_COOKIE_SECURE="${ORYVA_COOKIE_SECURE:-true}"
ORYVA_IMAGE_REPO="$(echo "$ORYVA_IMAGE_REPO" | tr '[:upper:]' '[:lower:]')"
# Normalize v-prefixed semver tag if caller passes v1.2.3 vs metadata tag 1.2.3
REMOTE_DIR="oryva"

echo "=== Oryva AWS Lightsail Deployment ==="
echo "Region:        ${AWS_REGION}"
echo "Instance:      ${LIGHTSAIL_INSTANCE_NAME}"
echo "Image repo:    ghcr.io/${ORYVA_IMAGE_REPO}"
echo "Image tag:     ${ORYVA_IMAGE_TAG}"
echo "Public URL:    ${ORYVA_PUBLIC_URL}"
echo "Port:          ${ORYVA_PORT}"
echo "Cookie secure: ${ORYVA_COOKIE_SECURE}"

if [ "$DRY_RUN" = "true" ]; then
  echo "Dry run: validated deployment variables. Zero AWS or SSH calls made."
  exit 0
fi

command -v aws >/dev/null || { echo "aws CLI is required."; exit 1; }
command -v jq >/dev/null || { echo "jq is required."; exit 1; }
command -v ssh >/dev/null || { echo "ssh is required."; exit 1; }
command -v scp >/dev/null || { echo "scp is required."; exit 1; }

TMP_SSH="$(mktemp -d)"
trap 'rm -rf "$TMP_SSH"' EXIT
chmod 700 "$TMP_SSH"

echo "Requesting ephemeral SSH access details from AWS Lightsail..."
ACCESS_JSON="$(aws lightsail get-instance-access-details \
  --region "$AWS_REGION" \
  --instance-name "$LIGHTSAIL_INSTANCE_NAME" \
  --protocol ssh \
  --output json)"

SSH_USER="$(echo "$ACCESS_JSON" | jq -r '.accessDetails.username')"
SSH_HOST="$(echo "$ACCESS_JSON" | jq -r '.accessDetails.ipAddress')"
echo "$ACCESS_JSON" | jq -r '.accessDetails.privateKey' > "$TMP_SSH/key"
echo "$ACCESS_JSON" | jq -r '.accessDetails.certKey' > "$TMP_SSH/key-cert.pub"
chmod 600 "$TMP_SSH/key" "$TMP_SSH/key-cert.pub"

SSH_OPTS=(-i "$TMP_SSH/key" -o "CertificateFile=$TMP_SSH/key-cert.pub" -o "StrictHostKeyChecking=accept-new" -o "ConnectTimeout=20")

echo "Preparing remote directory ~/${REMOTE_DIR} on ${SSH_USER}@${SSH_HOST}..."
ssh "${SSH_OPTS[@]}" "${SSH_USER}@${SSH_HOST}" "mkdir -p ~/${REMOTE_DIR}"
scp "${SSH_OPTS[@]}" deploy/docker-compose.yml "${SSH_USER}@${SSH_HOST}:~/${REMOTE_DIR}/docker-compose.yml"

echo "Updating remote image tag and restarting containers..."
ssh "${SSH_OPTS[@]}" "${SSH_USER}@${SSH_HOST}" bash -s -- \
  "$REMOTE_DIR" "$ORYVA_IMAGE_REPO" "$ORYVA_IMAGE_TAG" "$ORYVA_PUBLIC_URL" "$ORYVA_COOKIE_SECURE" "$ORYVA_PORT" <<'REMOTE_SCRIPT'
set -euo pipefail
REMOTE_DIR="$1"
IMAGE_REPO="$2"
IMAGE_TAG="$3"
PUBLIC_URL="$4"
COOKIE_SECURE="$5"
PORT="$6"

cd "$HOME/$REMOTE_DIR"
touch .env
chmod 600 .env

upsert() {
  local key="$1"
  local val="$2"
  if grep -q "^${key}=" .env; then
    sed -i "s|^${key}=.*|${key}=${val}|" .env
  else
    echo "${key}=${val}" >> .env
  fi
}

upsert ORYVA_IMAGE_REPO "$IMAGE_REPO"
upsert ORYVA_IMAGE_TAG "$IMAGE_TAG"
upsert ORYVA_PUBLIC_URL "$PUBLIC_URL"
upsert ORYVA_COOKIE_SECURE "$COOKIE_SECURE"
upsert ORYVA_PORT "$PORT"

# Preserve existing SARVAM_API_KEY / Samvaad IDs already placed in ~/oryva/.env on the server.
docker compose pull
docker compose up -d --remove-orphans

echo "Waiting for Oryva frontend health check on port ${PORT}..."
for i in $(seq 1 30); do
  if curl -sf "http://127.0.0.1:${PORT}/" >/dev/null; then
    echo "Oryva is live on port ${PORT} (tag ${IMAGE_TAG})."
    exit 0
  fi
  sleep 2
done
echo "ERROR: Oryva did not respond on port ${PORT} in time."
docker compose ps
exit 1
REMOTE_SCRIPT
