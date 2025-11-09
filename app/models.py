from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime, UTC
from .database import Base

class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    price = Column(Float, nullable=False)
    quantity = Column(Integer, nullable=False)
    category = Column(String, nullable=False)
    history = relationship("ProductHistory", back_populates="product", cascade="all, delete-orphan")

class ForbiddenPhrase(Base):
    __tablename__ = "forbidden_phrases"

    id = Column(Integer, primary_key=True, index=True)
    phrase = Column(String, unique=True, index=True, nullable=False)

class ProductHistory(Base):
    __tablename__ = "product_history"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    changed_at = Column(DateTime, default=lambda: datetime.now(UTC))
    changed_field = Column(String, nullable=False)
    old_value = Column(String)
    new_value = Column(String)

    product = relationship("Product", back_populates="history")
