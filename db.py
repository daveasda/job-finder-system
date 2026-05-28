import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models import Base


DEFAULT_SUPABASE_URL = (
    "postgresql://postgres:Brownieicecream%4079401"
    "@db.aiukcvwwniopvtoblmtt.supabase.co:5432/postgres"
)

# Supabase Postgres requires SSL. You can override DATABASE_URL in your env.
database_url = os.getenv("DATABASE_URL", DEFAULT_SUPABASE_URL)
if "sslmode=" not in database_url:
    separator = "&" if "?" in database_url else "?"
    database_url = f"{database_url}{separator}sslmode=require"

engine = create_engine(database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
