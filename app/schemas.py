from pydantic import BaseModel, ConfigDict

class ProductListResponse(BaseModel):
    """Model produktu na liście"""
    id: int
    name: str
    price: float

    model_config = ConfigDict(from_attributes=True)

class ProductResponse(BaseModel):
    """Szczegółowy model produktu"""
    id: int
    name: str
    price: float
    quantity: int
    category: str

    model_config = ConfigDict(from_attributes=True)

class ProductBase(BaseModel):
    """Podstawowe pola produktu"""
    name: str
    price: float
    quantity: int
    category: str

class ProductCreate(ProductBase):
    pass

class ProductUpdate(ProductBase):
    pass


class ForbiddenPhraseBase(BaseModel):
    phrase: str

class ForbiddenPhraseCreate(ForbiddenPhraseBase):
    pass

class ForbiddenPhraseResponse(ForbiddenPhraseBase):
    id: int
    model_config = ConfigDict(from_attributes=True)
