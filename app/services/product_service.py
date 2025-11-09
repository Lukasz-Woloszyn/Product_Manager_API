from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from typing import List
import re
from .. import schemas, models
from ..repositories.product_repository import ProductRepository

PRICE_CONSTRAINTS = {
    "Elektronika": {"min": 50, "max": 50000},
    "Książki": {"min": 5, "max": 500},
    "Odzież": {"min": 10, "max": 5000},
    "Pojazdy": {"min": 5000, "max": 1500000},
}
NAME_REGEX = re.compile(r"^[a-zA-Z0-9 ]+$")  # litery małe, duże i spacje


class ProductService:
    def __init__(self, repository: ProductRepository = ProductRepository()):
        self.repo = repository

    # Prywatne metody walidacyjne

    def _validate_domain_rules(self, db: Session, product_data: schemas.ProductBase, existing_product_id: int = None):
        """Funkcja walidująca wszystkie reguły biznesowe"""
        errors = []

        # Walidacja nazwy (długość, znaki, unikalność, zabronione frazy)
        name_error = self._validate_name(db, product_data.name, existing_product_id)
        if name_error:
            errors.append({"loc": ["body", "name"], "msg": name_error})

        # Walidacja ceny
        price_error = self._validate_price(product_data.price, product_data.category)
        if price_error:
            errors.append({"loc": ["body", "price"], "msg": price_error})

        # Walidacja ilości
        if product_data.quantity < 0:
            errors.append({"loc": ["body", "quantity"], "msg": "Ilość produktów nie może być ujemna."})

        if errors:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=errors
            )

    def _validate_name(self, db: Session, name: str, existing_product_id: int = None) -> str | None:
        """Waliduje nazwę produktu"""
        if not (3 <= len(name) <= 20):
            return "Nazwa musi mieć od 3 do 20 znaków."
        if not NAME_REGEX.match(name):
            return "Nazwa może składać się tylko z liter, cyfr i spacji."

        # Sprawdzenie unikalności
        existing_product = self.repo.get_by_name(db, name)
        if existing_product and existing_product.id != existing_product_id:
            return "Produkt o tej nazwie już istnieje."

        # Sprawdzenie zabronionych fraz
        forbidden_phrases = self.repo.get_forbidden_phrases(db)
        if any(phrase.lower() in name.lower() for phrase in forbidden_phrases):
            return "Nazwa zawiera zabronioną frazę."

        return None

    @staticmethod
    def _validate_price(price: float, category: str) -> str | None:
        """Waliduje reguły ceny na podstawie kategorii"""
        constraints = PRICE_CONSTRAINTS.get(category)
        if not constraints:
            # Nieznane kategorie są dozwolone - brak walidacji ceny
            return f"Nieznana kategoria: {category}."

        if not (constraints["min"] <= price <= constraints["max"]):
            return f"Cena dla kategorii '{category}' musi być pomiędzy {constraints['min']} a {constraints['max']} PLN."

        return None

    def _track_changes(self, db: Session, db_product, update_data: schemas.ProductUpdate):
        """Porównuje stan poprzedni z obecnym, zapisuje historię"""
        changes_detected = False
        for field, new_value in update_data.model_dump().items():
            old_value = getattr(db_product, field)
            if old_value != new_value:
                self.repo.create_history_entry(
                    db=db,
                    product_id=db_product.id,
                    field=field,
                    old_val=old_value,
                    new_val=new_value
                )
                changes_detected = True
        return changes_detected

    # --- Publiczne metody serwisu ---

    def get_product(self, db: Session, product_id: int):
        db_product = self.repo.get_by_id(db, product_id)
        if db_product is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Produkt nieznaleziony")
        return db_product

    def get_products(self, db: Session, skip: int, limit: int):
        return self.repo.get_all(db, skip=skip, limit=limit)

    def create_product(self, db: Session, product_data: schemas.ProductCreate):
        self._validate_domain_rules(db, product_data)
        db_product = self.repo.create(db, product_data)
        db.commit()
        db.refresh(db_product)

        # Zapisanie historii
        self.repo.create_history_entry(db, db_product.id, "product", "None", "Created")
        self.repo.create_history_entry(db, db_product.id, "price", "None", str(db_product.price))
        self.repo.create_history_entry(db, db_product.id, "quantity", "None", str(db_product.quantity))

        db.commit()

        return db_product

    def update_product(self, db: Session, product_id: int, update_data: schemas.ProductUpdate):
        db_product = self.get_product(db, product_id)
        self._validate_domain_rules(db, update_data, existing_product_id=product_id)
        self._track_changes(db, db_product, update_data)
        updated_product = self.repo.update(db, db_product, update_data)
        db.commit()
        db.refresh(updated_product)

        return updated_product

    def delete_product(self, db: Session, product_id: int):
        db_product = self.get_product(db, product_id)
        self.repo.create_history_entry(db, db_product.id, "product", "Active", "Deleted")
        self.repo.delete(db, db_product)
        db.commit()
        return {"ok": True}


    def get_all_forbidden_phrases(self, db: Session) -> List[models.ForbiddenPhrase]:
        return self.repo.get_all_phrases(db)

    def add_forbidden_phrase(self, db: Session, phrase_data: schemas.ForbiddenPhraseCreate) -> models.ForbiddenPhrase:
        db_phrase = self.repo.create_phrase(db, phrase_data)
        db.commit()
        db.refresh(db_phrase)
        return db_phrase

    def remove_forbidden_phrase(self, db: Session, phrase_id: int):
        db_phrase = self.repo.get_phrase_by_id(db, phrase_id)
        if db_phrase is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Forbidden phrase not found"
            )
        self.repo.delete_phrase(db, db_phrase)
        db.commit()

        return {"ok": True}