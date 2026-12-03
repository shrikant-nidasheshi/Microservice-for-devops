from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, EmailStr
from services.common.db import connect, row, rows

app = FastAPI(title="User Service", version="1.0.0")
db = connect("user_db")
db.execute("""CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY, name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL, password TEXT NOT NULL
)""")
db.commit()

class UserCreate(BaseModel):
    name: str
    email: str
    password: str

@app.get("/health")
def health():
    return {"service": "user-service", "status": "ok"}

@app.post("/users", status_code=201)
def create_user(payload: UserCreate):
    try:
        cur = db.execute("INSERT INTO users(name,email,password) VALUES(%s,%s,%s) RETURNING id",
                         (payload.name, payload.email, payload.password))
        user_id = cur.fetchone()["id"]
        db.commit()
        return {"id": user_id, "name": payload.name, "email": payload.email}
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email may already be registered") from exc

@app.get("/users")
def list_users():
    return rows(db.execute("SELECT id,name,email FROM users ORDER BY id"))

@app.get("/users/{user_id}")
def get_user(user_id: int):
    result = row(db.execute("SELECT id,name,email FROM users WHERE id=%s", (user_id,)))
    if not result:
        raise HTTPException(404, "User not found")
    return result
