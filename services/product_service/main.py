from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from services.common.db import connect, row, rows

app = FastAPI(title="Product Service", version="1.0.0")
db = connect("product_db")
db.execute("""CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY, name TEXT NOT NULL,
    description TEXT NOT NULL, price DOUBLE PRECISION NOT NULL
)""")
db.commit()
if db.execute("SELECT COUNT(*) AS count FROM products").fetchone()["count"] == 0:
    db.executemany("INSERT INTO products(name,description,price) VALUES(%s,%s,%s)", [
        ("Wireless Mouse", "Ergonomic wireless mouse", 599.0),
        ("Mechanical Keyboard", "Compact mechanical keyboard", 2499.0),
        ("USB-C Hub", "7-in-1 USB-C hub", 1799.0),
    ])
    db.commit()

class ProductCreate(BaseModel):
    name: str
    description: str = ""
    price: float

@app.get("/health")
def health():
    return {"service": "product-service", "status": "ok"}

@app.get("/products")
def list_products():
    return rows(db.execute("SELECT * FROM products ORDER BY id"))

@app.post("/products", status_code=201)
def create_product(payload: ProductCreate):
    if payload.price <= 0:
        raise HTTPException(400, "Price must be greater than zero")
    cur = db.execute("INSERT INTO products(name,description,price) VALUES(%s,%s,%s) RETURNING id",
                     (payload.name, payload.description, payload.price))
    product_id = cur.fetchone()["id"]
    db.commit()
    return row(db.execute("SELECT * FROM products WHERE id=%s", (product_id,)))

@app.get("/products/{product_id}")
def get_product(product_id: int):
    result = row(db.execute("SELECT * FROM products WHERE id=%s", (product_id,)))
    if not result:
        raise HTTPException(404, "Product not found")
    return result
