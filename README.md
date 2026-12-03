# ShopSphere – Microservices application only

This repository contains **application code only** for seven independently runnable Python/FastAPI microservices.
It intentionally does **not** contain Dockerfiles, Docker Compose, Kubernetes manifests, Helm charts, Terraform,
CI/CD, or cloud configuration. You will implement those yourself.

## Run from Docker Hub

The `dockerhub-compose.yaml` file runs the services using published Docker Hub images:

```bash
docker compose -f dockerhub-compose.yaml pull
docker compose -f dockerhub-compose.yaml up -d
```

Open the application at http://localhost:5500.

To stop and remove the containers:

```bash
docker compose -f dockerhub-compose.yaml down
```

## Services and local ports

| Service | Port | Responsibility |
|---|---:|---|
| API Gateway | 8000 | Single entry point; forwards requests |
| User Service | 8001 | Registration and user lookup |
| Product Service | 8002 | Product catalogue |
| Cart Service | 8003 | Shopping carts |
| Order Service | 8004 | Order creation and history |
| Inventory Service | 8005 | Stock levels and reservations |
| Payment Service | 8006 | Simulated payments |

Each service has its own SQLite database file under its own `data/` directory. SQLite is only a local-development
default so you can run the code without installing a database. Later, you can replace it with PostgreSQL,
MongoDB, or Redis and containerize those databases independently.

## Requirements

- Python 3.10+
- pip

## Run locally

Open a terminal in this folder, create a virtual environment, and install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Start each service in a separate terminal from the repository root:

```bash
uvicorn services.user_service.main:app --reload --port 8001
uvicorn services.product_service.main:app --reload --port 8002
uvicorn services.cart_service.main:app --reload --port 8003
uvicorn services.inventory_service.main:app --reload --port 8005
uvicorn services.payment_service.main:app --reload --port 8006
uvicorn services.order_service.main:app --reload --port 8004
uvicorn services.api_gateway.main:app --reload --port 8000
```

Start the five supporting services before the Order Service and API Gateway. The Order Service calls Inventory and
Payment over HTTP. The Cart Service calls Product Service when adding an item. The Gateway forwards client calls
to the services.

Open interactive API docs:
- Gateway: http://localhost:8000/docs
- User: http://localhost:8001/docs
- Product: http://localhost:8002/docs
- Cart: http://localhost:8003/docs
- Order: http://localhost:8004/docs
- Inventory: http://localhost:8005/docs
- Payment: http://localhost:8006/docs

## Quick test

With all seven services running:

```bash
# Add a user
curl -X POST http://localhost:8000/users \
  -H "Content-Type: application/json" \
  -d '{"name":"Asha","email":"asha@example.com","password":"demo123"}'

# List products
curl http://localhost:8000/products

# Add product 1 to cart for user 1
curl -X POST http://localhost:8000/cart/1/items \
  -H "Content-Type: application/json" \
  -d '{"product_id":1,"quantity":2}'

# Create an order from that cart
curl -X POST http://localhost:8000/orders \
  -H "Content-Type: application/json" \
  -d '{"user_id":1}'

# Check order history
curl http://localhost:8000/orders/user/1
```

The demo payment service always approves a payment unless the request amount is zero or negative. This is a
learning project, not a production payment integration. Passwords are stored as plain text in this starter
project; add proper password hashing and authentication before using real user data.

## Configuration

Service URLs can be overridden with environment variables:

- `USER_SERVICE_URL` (default `http://localhost:8001`)
- `PRODUCT_SERVICE_URL` (default `http://localhost:8002`)
- `CART_SERVICE_URL` (default `http://localhost:8003`)
- `ORDER_SERVICE_URL` (default `http://localhost:8004`)
- `INVENTORY_SERVICE_URL` (default `http://localhost:8005`)
- `PAYMENT_SERVICE_URL` (default `http://localhost:8006`)

Database paths can be overridden with `DB_PATH` when running a service.

## Suggested next step

Run it locally first, inspect each `/docs` page, and test the complete purchase flow. Then write your own Dockerfiles
and Kubernetes resources service by service.
