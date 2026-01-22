#!/bin/bash

# Load env vars safely
set -a
[ -f .env ] && source .env
set +a

HTPASSWD_FILE="./frontend/secrets/.htpasswd"

if [ -z "$FRONTEND_USER" ] || [ -z "$FRONTEND_PASSWORD" ]; then
    echo "Error: FRONTEND_USER or FRONTEND_PASSWORD not set in .env"
    exit 1
fi

mkdir -p ./frontend/secrets

echo "Generating ${HTPASSWD_FILE}..."
htpasswd -c -b "${HTPASSWD_FILE}" "${FRONTEND_USER}" "${FRONTEND_PASSWORD}"

# Get current directory
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Restarting services in $PROJECT_DIR..."
cd "$PROJECT_DIR" || exit

docker compose down -v
# Assuming systemd files are set up to point to the correct scripts
sudo systemctl stop dog_checkin_scanner.service
sudo systemctl stop dog_checkin_alerter.service

docker compose up --build -d

sudo systemctl restart dog_checkin_scanner.service
sudo systemctl restart dog_checkin_alerter.service

echo "Done."