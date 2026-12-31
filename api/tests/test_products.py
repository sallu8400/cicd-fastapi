import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture
def client():
    # Each test gets a new, empty in-memory SQLite DB. Tests never touch the real Postgres.
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine)

    def fake_db():
        with TestSession() as db:
            yield db

    app.dependency_overrides[get_db] = fake_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_create_then_list(client):
    res = client.post("/api/products", json={"name": "Gold Ring", "price": 25000})
    assert res.status_code == 201
    assert client.get("/api/products").json() == [{"id": 1, "name": "Gold Ring", "price": 25000}]


def test_negative_price_rejected(client):
    assert client.post("/api/products", json={"name": "Bad", "price": -5}).status_code == 422


def test_unknown_product_404(client):
    assert client.get("/api/products/999").status_code == 404
