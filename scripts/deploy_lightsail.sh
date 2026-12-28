#!/usr/bin/env bash
# Creates (if missing) and deploys Oryva GHCR images to an AWS Lightsail instance using ONLY
# AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY (no pre-existing instance name, SSH key, or URL required).
# Never prints AWS keys, SARVAM_API_KEY, or SSH private keys.
#
# Required env vars:
#   AWS_REGION               e.g. ap-south-1
#   ORYVA_IMAGE_REPO         lowercase owner/repo on GHCR (e.g. santhosh-p653/oryva)
#   ORYVA_IMAGE_TAG          tag to deploy (e.g. sha-40c9763 or 5.0.0)
# Optional env vars:
#   LIGHTSAIL_INSTANCE_NAME  default: oryva-prod
#   LIGHTSAIL_BUNDLE_ID      default: micro_3_0 (1 GB RAM, 2 vCPU; 2 GB swap added on boot)
#   LIGHTSAIL_BLUEPRINT_ID   default: ubuntu_24_04 (auto-fallback to latest active Ubuntu blueprint)
#   ORYVA_PUBLIC_URL         auto-derived as http://<public-ip>:<port> when unset
#   ORYVA_PORT               host port mapped to frontend container (default: 3000)
#   ORYVA_COOKIE_SECURE      auto: true for https://, false for http://
#   GITHUB_STEP_SUMMARY      when set, writes the live URL summary for GitHub Actions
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
: "${ORYVA_IMAGE_REPO:?Set ORYVA_IMAGE_REPO (lowercase owner/repo)}"
: "${ORYVA_IMAGE_TAG:?Set ORYVA_IMAGE_TAG (for example sha-40c9763)}"

LIGHTSAIL_INSTANCE_NAME="${LIGHTSAIL_INSTANCE_NAME:-oryva-prod}"
LIGHTSAIL_BUNDLE_ID="${LIGHTSAIL_BUNDLE_ID:-micro_3_0}"
LIGHTSAIL_BLUEPRINT_ID="${LIGHTSAIL_BLUEPRINT_ID:-ubuntu_24_04}"
ORYVA_PORT="${ORYVA_PORT:-3000}"
ORYVA_IMAGE_REPO="$(echo "$ORYVA_IMAGE_REPO" | tr '[:upper:]' '[:lower:]')"
REMOTE_DIR="oryva"

echo "=== Oryva AWS Lightsail Auto-Provision & Deploy ==="
echo "Region:    ${AWS_REGION}"
echo "Instance:  ${LIGHTSAIL_INSTANCE_NAME}"
echo "Bundle:    ${LIGHTSAIL_BUNDLE_ID}"
echo "Image:     ghcr.io/${ORYVA_IMAGE_REPO}/*:${ORYVA_IMAGE_TAG}"
echo "Port:      ${ORYVA_PORT}"

if [ "$DRY_RUN" = "true" ]; then
  echo "Dry run: validated deployment settings. Zero AWS or SSH calls made."
  exit 0
fi

command -v aws >/dev/null || { echo "aws CLI is required."; exit 1; }
command -v jq >/dev/null || { echo "jq is required."; exit 1; }
command -v ssh >/dev/null || { echo "ssh is required."; exit 1; }
command -v scp >/dev/null || { echo "scp is required."; exit 1; }

# 1. Create the Lightsail instance on first deploy if it does not exist yet.
if ! aws lightsail get-instance --region "$AWS_REGION" --instance-name "$LIGHTSAIL_INSTANCE_NAME" >/dev/null 2>&1; then
  echo "Instance '${LIGHTSAIL_INSTANCE_NAME}' not found — provisioning automatically..."
  AZ="$(aws lightsail get-regions --region "$AWS_REGION" --include-availability-zones --output json \
    | jq -r --arg r "$AWS_REGION" '.regions[] | select(.name==$r) | .availabilityZones[0].zoneName')"
  if [ -z "$AZ" ] || [ "$AZ" = "null" ]; then
    AZ="${AWS_REGION}a"
  fi

  # Verify blueprint exists; otherwise fall back to the newest active Ubuntu OS blueprint.
  if ! aws lightsail get-blueprints --region "$AWS_REGION" --output json \
      | jq -e --arg b "$LIGHTSAIL_BLUEPRINT_ID" '.blueprints[] | select(.blueprintId==$b and .isActive==true)' >/dev/null; then
    LIGHTSAIL_BLUEPRINT_ID="$(aws lightsail get-blueprints --region "$AWS_REGION" --output json \
      | jq -r '[.blueprints[] | select(.isActive==true and .type=="os" and (.blueprintId | startswith("ubuntu_")))] | sort_by(.blueprintId) | last | .blueprintId')"
  fi

  USER_DATA='#!/usr/bin/env bash
set -euxo pipefail
# Add 2 GB swap so Docker Compose builds/pulls stay smooth on 1 GB instances.
if [ ! -f /swapfile ]; then
  fallocate -l 2G /swapfile || dd if=/dev/zero of=/swapfile bs=1M count=2048
  chmod 600 /swapfile
  mkswap /swapfile
  swapon /swapfile
  echo "/swapfile none swap sw 0 0" >> /etc/fstab
fi
if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com | sh
  usermod -aG docker ubuntu || true
fi
'
  # Pick the requested bundle if valid, otherwise query active Linux bundles (>=1 GB RAM, lowest price),
  # falling back across standard Lightsail bundle IDs if lightsail:GetBundles is not permitted.
  CANDIDATE_BUNDLES=()
  if BUNDLES_JSON="$(aws lightsail get-bundles --region "$AWS_REGION" --output json 2>/dev/null)"; then
    if echo "$BUNDLES_JSON" | jq -e --arg b "$LIGHTSAIL_BUNDLE_ID" \
      '.bundles[] | select(.bundleId==$b and .isActive==true)' >/dev/null; then
      CANDIDATE_BUNDLES+=("$LIGHTSAIL_BUNDLE_ID")
    else
      PICKED="$(echo "$BUNDLES_JSON" | jq -r \
        '[.bundles[] | select(.isActive==true and (.supportedPlatforms | index("LINUX_UNIX")) and ((.bundleId | contains("ipv6")) | not) and .ramSizeInGb >= 1)] | sort_by(.price) | first | .bundleId // ""')"
      [ -n "$PICKED" ] && CANDIDATE_BUNDLES+=("$PICKED")
    fi
  fi
  for b in "$LIGHTSAIL_BUNDLE_ID" micro_3_1 micro_2_0 micro_2_1 small_3_0 small_3_1 small_2_0 small_2_1 nano_3_1 nano_2_0; do
    CANDIDATE_BUNDLES+=("$b")
  done

  CREATED="false"
  for try_bundle in "${CANDIDATE_BUNDLES[@]}"; do
    if aws lightsail create-instances \
      --region "$AWS_REGION" \
      --instance-names "$LIGHTSAIL_INSTANCE_NAME" \
      --availability-zone "$AZ" \
      --blueprint-id "$LIGHTSAIL_BLUEPRINT_ID" \
      --bundle-id "$try_bundle" \
      --user-data "$USER_DATA" \
      --output json >/tmp/create-instance.json 2>/tmp/create-instance.err; then
      LIGHTSAIL_BUNDLE_ID="$try_bundle"
      CREATED="true"
      break
    fi
    if grep -q "does not exist in this region" /tmp/create-instance.err; then
      echo "Bundle '${try_bundle}' not available in ${AWS_REGION}, trying next..."
      continue
    fi
    cat /tmp/create-instance.err >&2
    exit 1
  done
  rm -f /tmp/create-instance.json /tmp/create-instance.err
  if [ "$CREATED" != "true" ]; then
    echo "ERROR: Could not find an available Lightsail bundle in ${AWS_REGION}."
    exit 1
  fi
  echo "Created Lightsail instance '${LIGHTSAIL_INSTANCE_NAME}' (${LIGHTSAIL_BLUEPRINT_ID}, ${LIGHTSAIL_BUNDLE_ID}, ${AZ})."
fi

# 2. Wait until the instance reaches 'running' state and read its public IPv4 address.
PUBLIC_IP=""
for i in $(seq 1 60); do
  INFO="$(aws lightsail get-instance --region "$AWS_REGION" --instance-name "$LIGHTSAIL_INSTANCE_NAME" --output json)"
  STATE="$(echo "$INFO" | jq -r '.instance.state.name')"
  BUNDLE="$(echo "$INFO" | jq -r '.instance.bundleId // ""')"
  IP_TYPE="$(echo "$INFO" | jq -r '.instance.ipAddressType // ""')"
  PUBLIC_IP="$(echo "$INFO" | jq -r '.instance.publicIpAddress // ""')"
  if [ "$STATE" = "running" ] && [ -z "$PUBLIC_IP" ] && { [ "$IP_TYPE" = "ipv6" ] || [[ "$BUNDLE" == *ipv6* ]]; }; then
    echo "ERROR: Instance '${LIGHTSAIL_INSTANCE_NAME}' in ${AWS_REGION} is IPv6-only (bundle=${BUNDLE}, ipAddressType=${IP_TYPE}) and has no public IPv4."
    echo "Delete it in https://lightsail.aws.amazon.com/ls/webapp/${AWS_REGION}/instances and re-run to auto-create a dual-stack IPv4 instance."
    exit 1
  fi
  if [ "$STATE" = "running" ] && [ -n "$PUBLIC_IP" ]; then
    echo "Instance is running at ${PUBLIC_IP} (bundle=${BUNDLE}, ipAddressType=${IP_TYPE})."
    break
  fi
  echo "Waiting for instance state (current=${STATE}, bundle=${BUNDLE})..."
  sleep 5
done
if [ -z "$PUBLIC_IP" ]; then
  echo "ERROR: Timed out waiting for Lightsail instance '${LIGHTSAIL_INSTANCE_NAME}' public IP."
  exit 1
fi

# 3. Ensure required public firewall ports are open (SSH 22, HTTP 80, HTTPS 443, and ORYVA_PORT).
for port in 22 80 443 "$ORYVA_PORT"; do
  aws lightsail open-instance-public-ports \
    --region "$AWS_REGION" \
    --instance-name "$LIGHTSAIL_INSTANCE_NAME" \
    --port-info "fromPort=${port},toPort=${port},protocol=TCP" \
    >/dev/null 2>&1 || true
done

# Auto-derive public URL and cookie security flag when no custom domain was provided.
if [ -z "${ORYVA_PUBLIC_URL:-}" ]; then
  ORYVA_PUBLIC_URL="http://${PUBLIC_IP}:${ORYVA_PORT}"
fi
if [ -z "${ORYVA_COOKIE_SECURE:-}" ]; then
  if [[ "$ORYVA_PUBLIC_URL" == https://* ]]; then
    ORYVA_COOKIE_SECURE="true"
  else
    ORYVA_COOKIE_SECURE="false"
  fi
fi
echo "Resolved Public URL: ${ORYVA_PUBLIC_URL} (ORYVA_COOKIE_SECURE=${ORYVA_COOKIE_SECURE})"

# 4. Connect with ephemeral SSH credentials from Lightsail (no stored SSH key needed).
TMP_SSH="$(mktemp -d)"
trap 'rm -rf "$TMP_SSH"' EXIT
chmod 700 "$TMP_SSH"

SSH_USER=""
SSH_HOST=""
for attempt in $(seq 1 12); do
  if ACCESS_JSON="$(aws lightsail get-instance-access-details \
    --region "$AWS_REGION" \
    --instance-name "$LIGHTSAIL_INSTANCE_NAME" \
    --protocol ssh \
    --output json 2>/dev/null)"; then
    SSH_USER="$(echo "$ACCESS_JSON" | jq -r '.accessDetails.username')"
    SSH_HOST="$(echo "$ACCESS_JSON" | jq -r '.accessDetails.ipAddress')"
    echo "$ACCESS_JSON" | jq -r '.accessDetails.privateKey' > "$TMP_SSH/key"
    echo "$ACCESS_JSON" | jq -r '.accessDetails.certKey' > "$TMP_SSH/key-cert.pub"
    chmod 600 "$TMP_SSH/key" "$TMP_SSH/key-cert.pub"
    break
  fi
  echo "Waiting for SSH access details (attempt ${attempt}/12)..."
  sleep 10
done
if [ -z "$SSH_USER" ] || [ -z "$SSH_HOST" ]; then
  echo "ERROR: Could not obtain SSH access details from AWS Lightsail."
  exit 1
fi

SSH_OPTS=(-i "$TMP_SSH/key" -o "CertificateFile=$TMP_SSH/key-cert.pub" -o "StrictHostKeyChecking=accept-new" -o "ConnectTimeout=20")

# Wait for sshd to accept connections after fresh provisioning.
for attempt in $(seq 1 18); do
  if ssh "${SSH_OPTS[@]}" "${SSH_USER}@${SSH_HOST}" "echo ready" >/dev/null 2>&1; then
    break
  fi
  echo "Waiting for SSH daemon on ${SSH_HOST} (attempt ${attempt}/18)..."
  sleep 10
done

# 5. Copy compose file, ensure Docker is installed, pull GHCR images, and start Oryva.
ssh "${SSH_OPTS[@]}" "${SSH_USER}@${SSH_HOST}" "mkdir -p ~/${REMOTE_DIR}"
scp "${SSH_OPTS[@]}" deploy/docker-compose.yml "${SSH_USER}@${SSH_HOST}:~/${REMOTE_DIR}/docker-compose.yml"

ssh "${SSH_OPTS[@]}" "${SSH_USER}@${SSH_HOST}" bash -s -- \
  "$REMOTE_DIR" "$ORYVA_IMAGE_REPO" "$ORYVA_IMAGE_TAG" "$ORYVA_PUBLIC_URL" "$ORYVA_COOKIE_SECURE" "$ORYVA_PORT" <<'REMOTE_SCRIPT'
set -euo pipefail
REMOTE_DIR="$1"
IMAGE_REPO="$2"
IMAGE_TAG="$3"
PUBLIC_URL="$4"
COOKIE_SECURE="$5"
PORT="$6"

# Wait briefly if cloud-init is still installing Docker on first boot.
for i in $(seq 1 30); do
  if command -v docker >/dev/null 2>&1 && sudo docker info >/dev/null 2>&1; then
    break
  fi
  echo "Waiting for Docker daemon (attempt ${i}/30)..."
  sleep 5
done
if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com | sudo sh
fi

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
sudo docker compose pull
sudo docker compose up -d --remove-orphans

echo "Waiting for Oryva frontend health check on port ${PORT}..."
for i in $(seq 1 30); do
  if curl -sf "http://127.0.0.1:${PORT}/" >/dev/null; then
    echo "Oryva is live on ${PUBLIC_URL} (tag ${IMAGE_TAG})."
    exit 0
  fi
  sleep 2
done
echo "ERROR: Oryva did not respond on port ${PORT} in time."
sudo docker compose ps
exit 1
REMOTE_SCRIPT

echo "=== Live URL: ${ORYVA_PUBLIC_URL} ==="
if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
  {
    echo "### Oryva Live Deployment (AWS Lightsail)"
    echo "- **URL:** ${ORYVA_PUBLIC_URL}"
    echo "- **Instance:** \`${LIGHTSAIL_INSTANCE_NAME}\` (\`${AWS_REGION}\`)"
    echo "- **Image tag:** \`${ORYVA_IMAGE_TAG}\`"
  } >> "$GITHUB_STEP_SUMMARY"
fi
