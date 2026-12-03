from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from services.common.db import connect, row, rows

app = FastAPI(title="Inventory Service", version="1.0.0")
db = connect("inventory_db")
db.execute("""CREATE TABLE IF NOT EXISTS stock (
    product_id INTEGER PRIMARY KEY, quantity INTEGER NOT NULL CHECK(quantity >= 0)
)""")
db.commit()
if db.execute("SELECT COUNT(*) AS count FROM stock").fetchone()["count"] == 0:
    db.executemany("INSERT INTO stock(product_id,quantity) VALUES(%s,%s)", [(1, 50), (2, 25), (3, 40)])
    db.commit()

class StockUpdate(BaseModel):
    quantity: int = Field(ge=0)

class Reservation(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)

@app.get("/health")
def health():
    return {"service": "inventory-service", "status": "ok"}

@app.get("/inventory")
def all_stock():
    return rows(db.execute("SELECT * FROM stock ORDER BY product_id"))

@app.get("/inventory/{product_id}")
def get_stock(product_id: int):
    result = row(db.execute("SELECT * FROM stock WHERE product_id=%s", (product_id,)))
    if not result:
        raise HTTPException(404, "Stock record not found")
    return result

@app.put("/inventory/{product_id}")
def update_stock(product_id: int, payload: StockUpdate):
    db.execute("INSERT INTO stock(product_id,quantity) VALUES(%s,%s) ON CONFLICT(product_id) DO UPDATE SET quantity=excluded.quantity",
               (product_id, payload.quantity))
    db.commit()
    return get_stock(product_id)

@app.post("/inventory/reserve")
def reserve_stock(payload: Reservation):
    cur = db.execute("UPDATE stock SET quantity=quantity-%s WHERE product_id=%s AND quantity>=%s",
                     (payload.quantity, payload.product_id, payload.quantity))
    db.commit()
    if cur.rowcount == 0:
        raise HTTPException(409, "Product missing or insufficient stock")
    return {"product_id": payload.product_id, "reserved": payload.quantity}
