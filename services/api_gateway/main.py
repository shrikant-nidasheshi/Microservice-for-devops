import os
import httpx
from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="ShopSphere API Gateway", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500", "http://127.0.0.1:5500"],
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ROUTES = {
    "users": os.getenv("USER_SERVICE_URL", "http://localhost:8001"),
    "products": os.getenv("PRODUCT_SERVICE_URL", "http://localhost:8002"),
    "cart": os.getenv("CART_SERVICE_URL", "http://localhost:8003"),
    "orders": os.getenv("ORDER_SERVICE_URL", "http://localhost:8004"),
    "inventory": os.getenv("INVENTORY_SERVICE_URL", "http://localhost:8005"),
    "payments": os.getenv("PAYMENT_SERVICE_URL", "http://localhost:8006"),
}

@app.get("/health")
def health():
    return {"service": "api-gateway", "status": "ok"}

async def forward(service: str, path: str, request: Request):
    base = ROUTES[service]
    body = await request.body()
    url = f"{base}/{service}" + (f"/{path}" if path else "")
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            upstream = await client.request(
                request.method, url, params=request.query_params,
                content=body if body else None,
                headers={"content-type": request.headers.get("content-type", "application/json")}
            )
        return Response(content=upstream.content, status_code=upstream.status_code,
                        headers={"content-type": upstream.headers.get("content-type", "application/json")})
    except httpx.HTTPError as exc:
        raise HTTPException(502, f"{service} service is unavailable") from exc

@app.api_route("/{service}", methods=["GET","POST","PUT","DELETE"])
async def proxy_root(service: str, request: Request):
    if service not in ROUTES:
        raise HTTPException(404, "Unknown service")
    return await forward(service, "", request)

@app.api_route("/{service}/{path:path}", methods=["GET","POST","PUT","DELETE"])
async def proxy(service: str, path: str, request: Request):
    if service not in ROUTES:
        raise HTTPException(404, "Unknown service")
    return await forward(service, path, request)
