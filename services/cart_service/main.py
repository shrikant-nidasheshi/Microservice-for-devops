import os
import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from services.common.db import connect, row, rows

app = FastAPI(title="Cart Service", version="1.0.0")
db = connect("cart_db")
db.execute("""CREATE TABLE IF NOT EXISTS cart_items (
    id SERIAL PRIMARY KEY, user_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL, product_name TEXT NOT NULL,
    unit_price DOUBLE PRECISION NOT NULL, quantity INTEGER NOT NULL,
    UNIQUE(user_id, product_id)
)""")
db.commit()
PRODUCT_URL = os.getenv("PRODUCT_SERVICE_URL", "http://localhost:8002")

class CartItemCreate(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)

@app.get("/health")
def health():
    return {"service": "cart-service", "status": "ok"}

@app.get("/cart/{user_id}")
def get_cart(user_id: int):
    items = rows(db.execute("SELECT * FROM cart_items WHERE user_id=%s ORDER BY id", (user_id,)))
    return {"user_id": user_id, "items": items,
            "total": round(sum(x["unit_price"] * x["quantity"] for x in items), 2)}

@app.post("/cart/{user_id}/items")
def add_item(user_id: int, payload: CartItemCreate):
    try:
        response = httpx.get(f"{PRODUCT_URL}/products/{payload.product_id}", timeout=5)
        response.raise_for_status()
        product = response.json()
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404:
            raise HTTPException(404, "Product not found") from exc
        raise HTTPException(502, "Product Service returned an error") from exc
    except httpx.HTTPError as exc:
        raise HTTPException(502, "Product Service is unavailable") from exc
    existing = row(db.execute("SELECT * FROM cart_items WHERE user_id=%s AND product_id=%s",
                              (user_id, payload.product_id)))
    if existing:
        db.execute("UPDATE cart_items SET quantity=quantity+%s WHERE id=%s",
                   (payload.quantity, existing["id"]))
    else:
        db.execute("INSERT INTO cart_items(user_id,product_id,product_name,unit_price,quantity) VALUES(%s,%s,%s,%s,%s)",
                   (user_id, product["id"], product["name"], product["price"], payload.quantity))
    db.commit()
    return get_cart(user_id)

@app.delete("/cart/{user_id}/items/{product_id}")
def remove_item(user_id: int, product_id: int):
    db.execute("DELETE FROM cart_items WHERE user_id=%s AND product_id=%s", (user_id, product_id))
    db.commit()
    return get_cart(user_id)

@app.delete("/cart/{user_id}")
def clear_cart(user_id: int):
    db.execute("DELETE FROM cart_items WHERE user_id=%s", (user_id,))
    db.commit()
    return get_cart(user_id)
