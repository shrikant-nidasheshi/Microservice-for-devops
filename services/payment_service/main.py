from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from services.common.db import connect, row, rows

app = FastAPI(title="Payment Service", version="1.0.0")
db = connect("payment_db")
db.execute("""CREATE TABLE IF NOT EXISTS payments (
    id SERIAL PRIMARY KEY, order_id INTEGER NOT NULL,
    amount DOUBLE PRECISION NOT NULL, status TEXT NOT NULL
)""")
db.commit()

class PaymentRequest(BaseModel):
    order_id: int
    amount: float = Field(gt=0)

@app.get("/health")
def health():
    return {"service": "payment-service", "status": "ok"}

@app.post("/payments", status_code=201)
def pay(payload: PaymentRequest):
    # Deliberately simulated; replace with a payment provider sandbox for real integration.
    cur = db.execute("INSERT INTO payments(order_id,amount,status) VALUES(%s,%s,%s) RETURNING id",
                     (payload.order_id, payload.amount, "APPROVED"))
    payment_id = cur.fetchone()["id"]
    db.commit()
    return row(db.execute("SELECT * FROM payments WHERE id=%s", (payment_id,)))

@app.get("/payments")
def list_payments():
    return rows(db.execute("SELECT * FROM payments ORDER BY id"))
