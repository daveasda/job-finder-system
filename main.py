from fastapi import FastAPI
from sqlalchemy import text

from db import SessionLocal, init_db


app = FastAPI()


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/")
def hello_world():
    return {"message": "Hello World"}


@app.get("/health/db")
def db_health():
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        return {"database": "connected"}
    finally:
        db.close()
