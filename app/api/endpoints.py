from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from typing import List

from .. import schemas
from ..database import get_db
from ..services.product_service import ProductService
from ..repositories.product_repository import ProductRepository

def get_product_service():
    return ProductService(ProductRepository())

router = APIRouter(
    prefix="/api/v1/products",
    tags=["Products"]
)

@router.get("/", response_model=List[schemas.ProductListResponse])
def read_products(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    service: ProductService = Depends(get_product_service)
):
    """Zwraca listę wszystkich produktów"""
    products = service.get_products(db, skip=skip, limit=limit)
    return products

@router.get("/{product_id}", response_model=schemas.ProductResponse)
def read_product(
    product_id: int,
    db: Session = Depends(get_db),
    service: ProductService = Depends(get_product_service)
):
    """Zwraca szczegóły produktu o danym ID"""
    db_product = service.get_product(db, product_id=product_id)
    return db_product

@router.post("/", response_model=schemas.ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(
    product: schemas.ProductCreate,
    db: Session = Depends(get_db),
    service: ProductService = Depends(get_product_service)
):
    """Dodanie nowego produktu"""
    return service.create_product(db=db, product_data=product)

@router.put("/{product_id}", response_model=schemas.ProductResponse)
def update_product(
    product_id: int,
    product_update: schemas.ProductUpdate,
    db: Session = Depends(get_db),
    service: ProductService = Depends(get_product_service)
):
    """Aktualizacja produktu o danym ID"""
    return service.update_product(db=db, product_id=product_id, update_data=product_update)

@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    service: ProductService = Depends(get_product_service)
):
    """Usunięcie produktu o danym ID"""
    service.delete_product(db=db, product_id=product_id)
    # 204 No Content
    return

phrase_router = APIRouter(
    prefix="/api/v1/forbidden-phrases",
    tags=["Forbidden Phrases"]
)

@phrase_router.get("/", response_model=List[schemas.ForbiddenPhraseResponse])
def read_phrases(
    db: Session = Depends(get_db),
    service: ProductService = Depends(get_product_service)
):
    """Zwraca listę wszystkich zabronionych fraz"""
    return service.get_all_forbidden_phrases(db)

@phrase_router.post("/", response_model=schemas.ForbiddenPhraseResponse, status_code=status.HTTP_201_CREATED)
def create_phrase(
    phrase: schemas.ForbiddenPhraseCreate,
    db: Session = Depends(get_db),
    service: ProductService = Depends(get_product_service)
):
    """Dodanie nowej zabronionej frazy."""
    return service.add_forbidden_phrase(db, phrase)

@phrase_router.delete("/{phrase_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_phrase(
    phrase_id: int,
    db: Session = Depends(get_db),
    service: ProductService = Depends(get_product_service)
):
    """Usunięcie zabronionej frazy o danym ID."""
    service.remove_forbidden_phrase(db, phrase_id)
    return