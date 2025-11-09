from sqlalchemy.orm import Session
from .. import models, schemas
from typing import List, Optional


class ProductRepository:

    def get_by_id(self, db: Session, product_id: int) -> Optional[models.Product]:
        return db.query(models.Product).filter(models.Product.id == product_id).first()

    def get_by_name(self, db: Session, name: str) -> Optional[models.Product]:
        return db.query(models.Product).filter(models.Product.name == name).first()

    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[models.Product]:
        return db.query(models.Product).offset(skip).limit(limit).all()

    def create(self, db: Session, product_data: schemas.ProductCreate) -> models.Product:
        db_product = models.Product(**product_data.model_dump())
        db.add(db_product)
        return db_product

    def update(self, db: Session, db_product: models.Product, update_data: schemas.ProductUpdate) -> models.Product:
        update_dict = update_data.model_dump(exclude_unset=True)
        for key, value in update_dict.items():
            setattr(db_product, key, value)

        db.add(db_product)
        return db_product

    def delete(self, db: Session, db_product: models.Product):
        db.delete(db_product)

    def create_history_entry(self, db: Session, product_id: int, field: str, old_val: str, new_val: str):
        db_history = models.ProductHistory(
            product_id=product_id,
            changed_field=field,
            old_value=str(old_val),
            new_value=str(new_val)
        )
        db.add(db_history)


    def get_forbidden_phrases(self, db: Session) -> List[str]:
        phrases = db.query(models.ForbiddenPhrase.phrase).all()
        return [phrase[0] for phrase in phrases]

    def get_phrase_by_id(self, db: Session, phrase_id: int) -> Optional[models.ForbiddenPhrase]:
        return db.query(models.ForbiddenPhrase).filter(models.ForbiddenPhrase.id == phrase_id).first()

    def get_all_phrases(self, db: Session) -> List[models.ForbiddenPhrase]:
        return db.query(models.ForbiddenPhrase).all()

    def create_phrase(self, db: Session, phrase_data: schemas.ForbiddenPhraseCreate) -> models.ForbiddenPhrase:
        db_phrase = models.ForbiddenPhrase(**phrase_data.model_dump())
        db.add(db_phrase)
        return db_phrase

    def delete_phrase(self, db: Session, db_phrase: models.ForbiddenPhrase):
        db.delete(db_phrase)