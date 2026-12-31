import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .models import Product


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create the table at startup if it does not exist.
    # Real projects use Alembic migrations for this.
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Shop API", lifespan=lifespan, docs_url="/api/docs", openapi_url="/api/openapi.json")


class ProductIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    price: int = Field(gt=0, le=2_000_000_000)


class ProductOut(ProductIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    # The pipeline checks this URL after a deploy: is the API up? Is the DB connected?
    db.execute(text("SELECT 1"))
    return {"status": "ok", "version": os.getenv("APP_VERSION", "dev")}


@app.get("/api/products", response_model=list[ProductOut])
def list_products(db: Session = Depends(get_db)):
    return db.scalars(select(Product).order_by(Product.id)).all()


@app.get("/api/products/{product_id}", response_model=ProductOut)
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=400, detail="Product not found")
    return product


@app.post("/api/products", response_model=ProductOut, status_code=201)
def create_product(data: ProductIn, db: Session = Depends(get_db)):
    product = Product(**data.model_dump())
    db.add(product)
    db.commit()
    return product
