import os

from sqlalchemy import URL, create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Database details come from environment variables, not from code.
# So the same code works on your PC and on the VPS.
url = URL.create(
    "postgresql+psycopg",
    username=os.getenv("DB_USER", "shop"),
    password=os.getenv("DB_PASSWORD", ""),
    host=os.getenv("DB_HOST", "localhost"),
    database=os.getenv("DB_NAME", "shop"),
)

engine = create_engine(url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
