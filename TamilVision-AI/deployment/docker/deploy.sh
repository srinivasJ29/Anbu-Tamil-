#!/usr/bin/env bash
# ==============================================================================
# TamilVision AI - Linux / Cloud VM Automated Container Deployment Script
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
COMPOSE_FILE="${SCRIPT_DIR}/docker-compose.yml"
ENV_FILE="${SCRIPT_DIR}/.env.docker"
MODEL_DIR="${MODEL_DATA_DIR:-/data/tamilvision}"

echo "=================================================================="
echo "TamilVision AI - Production Container Deployment Orchestrator"
echo "=================================================================="

if ! command -v docker &> /dev/null; then
    echo "[Error] Docker is not installed or not in system PATH."
    exit 1
fi

ACTION="${1:-up}"

case "$ACTION" in
    down)
        echo "Tearing down containers..."
        docker compose -f "${COMPOSE_FILE}" --env-file "${ENV_FILE}" down
        echo "Teardown complete."
        exit 0
        ;;
    status)
        docker compose -f "${COMPOSE_FILE}" ps
        exit 0
        ;;
    logs)
        docker compose -f "${COMPOSE_FILE}" logs -f "${2:-backend}"
        exit 0
        ;;
    up|build)
        BUILD_FLAG=""
        if [ "$ACTION" = "build" ]; then
            BUILD_FLAG="--build"
        fi
        echo "Starting TamilVision AI stack..."
        docker compose -f "${COMPOSE_FILE}" --env-file "${ENV_FILE}" up -d ${BUILD_FLAG}
        ;;
    *)
        echo "Usage: $0 {up|down|build|status|logs}"
        exit 1
        ;;
esac

echo "Waiting for services to become healthy..."
sleep 10

MAX_TRIES=15
COUNT=0
HEALTHY=0

while [ $COUNT -lt $MAX_TRIES ]; do
    if curl -s -f http://localhost:8000/api/v1/health > /dev/null 2>&1; then
        HEALTHY=1
        break
    fi
    COUNT=$((COUNT + 1))
    echo "Waiting for backend startup... ($COUNT/$MAX_TRIES)"
    sleep 3
done

if [ $HEALTHY -eq 1 ]; then
    echo ""
    echo "[SUCCESS] TamilVision AI is online!"
    echo "   Frontend Web UI: http://localhost:80 (or http://localhost:5174)"
    echo "   FastAPI Swagger: http://localhost:8000/docs"
    echo "   Health Endpoint: http://localhost:8000/api/v1/health"
else
    echo "[Warning] Backend took longer to start. Check logs via: $0 logs"
fi
