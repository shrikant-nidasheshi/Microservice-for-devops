import os
import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from services.common.db import connect, row, rows

app = FastAPI(title="Order Service", version="1.0.0")
db = connect("order_db")
db.execute("""CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY, user_id INTEGER NOT NULL,
    total DOUBLE PRECISION NOT NULL, status TEXT NOT NULL
)""")
db.execute("""CREATE TABLE IF NOT EXISTS order_items (
    id SERIAL PRIMARY KEY, order_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL, product_name TEXT NOT NULL,
    unit_price DOUBLE PRECISION NOT NULL, quantity INTEGER NOT NULL
)""")
db.commit()

CART_URL = os.getenv("CART_SERVICE_URL", "http://localhost:8003")
INVENTORY_URL = os.getenv("INVENTORY_SERVICE_URL", "http://localhost:8005")
PAYMENT_URL = os.getenv("PAYMENT_SERVICE_URL", "http://localhost:8006")

class OrderCreate(BaseModel):
    user_id: int

@app.get("/health")
def health():
    return {"service": "order-service", "status": "ok"}

@app.post("/orders", status_code=201)
def create_order(payload: OrderCreate):
    try:
        cart_response = httpx.get(f"{CART_URL}/cart/{payload.user_id}", timeout=5)
        cart_response.raise_for_status()
        cart = cart_response.json()
    except httpx.HTTPError as exc:
        raise HTTPException(502, "Cart Service is unavailable") from exc

    if not cart["items"]:
        raise HTTPException(400, "Cart is empty")

    total = round(cart["total"], 2)
    cur = db.execute("INSERT INTO orders(user_id,total,status) VALUES(%s,%s,%s) RETURNING id",
                     (payload.user_id, total, "PROCESSING"))
    order_id = cur.fetchone()["id"]
    db.commit()

    reserved = []
    try:
        for item in cart["items"]:
            r = httpx.post(f"{INVENTORY_URL}/inventory/reserve",
                           json={"product_id": item["product_id"], "quantity": item["quantity"]}, timeout=5)
            r.raise_for_status()
            reserved.append(item)
        payment = httpx.post(f"{PAYMENT_URL}/payments",
                             json={"order_id": order_id, "amount": total}, timeout=5)
        payment.raise_for_status()
        status = "CONFIRMED"
    except httpx.HTTPError as exc:
        # Compensate stock reservations if payment or a later reservation fails.
        for item in reserved:
            try:
                stock = httpx.get(f"{INVENTORY_URL}/inventory/{item['product_id']}", timeout=3).json()
                httpx.put(f"{INVENTORY_URL}/inventory/{item['product_id']}",
                          json={"quantity": stock["quantity"] + item["quantity"]}, timeout=3)
            except Exception:
                pass
        status = "FAILED"
        db.execute("UPDATE orders SET status=%s WHERE id=%s", (status, order_id))
        db.commit()
        raise HTTPException(409, "Order failed: inventory reservation or payment was unsuccessful") from exc

    db.executemany("INSERT INTO order_items(order_id,product_id,product_name,unit_price,quantity) VALUES(%s,%s,%s,%s,%s)",
                   [(order_id, x["product_id"], x["product_name"], x["unit_price"], x["quantity"])
                    for x in cart["items"]])
    db.execute("UPDATE orders SET status=%s WHERE id=%s", (status, order_id))
    db.commit()

    # Clear the user's cart after the order is confirmed.
    try:
        httpx.delete(f"{CART_URL}/cart/{payload.user_id}", timeout=5)
    except httpx.HTTPError:
        pass

    return get_order(order_id)

@app.get("/orders/{order_id}")
def get_order(order_id: int):
    order = row(db.execute("SELECT * FROM orders WHERE id=%s", (order_id,)))
    if not order:
        raise HTTPException(404, "Order not found")
    order["items"] = rows(db.execute("SELECT product_id,product_name,unit_price,quantity FROM order_items WHERE order_id=%s",
                                     (order_id,)))
    return order

@app.get("/orders/user/{user_id}")
def user_orders(user_id: int):
    orders = rows(db.execute("SELECT * FROM orders WHERE user_id=%s ORDER BY id DESC", (user_id,)))
    for order in orders:
        order["items"] = rows(db.execute("SELECT product_id,product_name,unit_price,quantity FROM order_items WHERE order_id=%s",
                                         (order["id"],)))
    return orders
