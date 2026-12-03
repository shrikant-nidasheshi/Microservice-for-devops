#!/bin/bash
set -e

if [ -f ".venv/bin/activate" ]; then
    source .venv/bin/activate
fi

if ! command -v uvicorn >/dev/null 2>&1; then
    echo "Error: uvicorn not found. Activate your virtualenv and run: pip install -r requirements.txt"
    exit 1
fi

cleanup() {
    echo "Stopping all microservices..."
    kill $(jobs -p) 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "Starting all microservices..."

uvicorn services.user_service.main:app --reload --port 8001 &
uvicorn services.product_service.main:app --reload --port 8002 &
uvicorn services.cart_service.main:app --reload --port 8003 &
uvicorn services.inventory_service.main:app --reload --port 8005 &
uvicorn services.payment_service.main:app --reload --port 8006 &
sleep 1
uvicorn services.order_service.main:app --reload --port 8004 &
uvicorn services.api_gateway.main:app --reload --port 8000 &

echo "All microservices started!"

wait
