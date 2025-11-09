import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app.models import ForbiddenPhrase, ProductHistory

TEST_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="function")
def db_session():
    """Tworzy pustą bazę danych dla testów"""
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    yield db
    db.close()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    """Dostarczenie klienta API dla testów"""
    yield TestClient(app)


# Testy

def test_create_product_success(client):
    """Test utworzenia produktu (pomyślne)"""
    response = client.post(
        "/api/v1/products/",
        json={"name": "Laptop", "price": 3000, "quantity": 10, "category": "Elektronika"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Laptop"
    assert data["price"] == 3000
    assert data["id"] is not None


def test_create_product_invalid_price(client):
    """Test walidacji ceny (fail - zbyt niska)"""
    response = client.post(
        "/api/v1/products/",
        json={"name": "TaniLaptop", "price": 10, "quantity": 5, "category": "Elektronika"},
    )
    assert response.status_code == 422
    error_detail = response.json()["detail"][0]
    assert error_detail["loc"] == ["body", "price"]
    assert "musi być pomiędzy 50 a 50000" in error_detail["msg"]


def test_create_product_invalid_name(client):
    """Walidacja nazwy (fail - za krótka nazwa i błędne znaki)"""
    response = client.post(
        "/api/v1/products/",
        json={"name": "PC", "price": 100, "quantity": 5, "category": "Elektronika"},
    )
    assert response.status_code == 422
    assert "musi mieć od 3 do 20 znaków" in response.json()["detail"][0]["msg"]

    response = client.post(
        "/api/v1/products/",
        json={"name": "Super PC!!!!", "price": 100, "quantity": 5, "category": "Elektronika"},
    )
    assert response.status_code == 422
    assert "tylko z liter, cyfr i spacji" in response.json()["detail"][0]["msg"]


def test_create_product_name_unique(client):
    """Walidacja unikalności nazwy"""
    client.post(
        "/api/v1/products/",
        json={"name": "Monitor", "price": 500, "quantity": 10, "category": "Elektronika"},
    )

    response = client.post(
        "/api/v1/products/",
        json={"name": "Monitor", "price": 600, "quantity": 2, "category": "Elektronika"},
    )
    assert response.status_code == 422
    assert "Produkt o tej nazwie już istnieje" in response.json()["detail"][0]["msg"]


def test_get_product_list_and_details(client):
    """Pobieranie listy i szczegółów produktów"""
    p1 = client.post("/api/v1/products/",
                     json={"name": "Ksiazka1", "price": 30, "quantity": 100, "category": "Książki"}).json()
    p2 = client.post("/api/v1/products/",
                     json={"name": "Kurtka", "price": 200, "quantity": 50, "category": "Odzież"}).json()

    # Widok uproszczony
    response_list = client.get("/api/v1/products/")
    assert response_list.status_code == 200
    data_list = response_list.json()
    assert len(data_list) == 2
    assert data_list[0]["name"] == "Ksiazka1"
    assert "quantity" not in data_list[0]

    # Widok pełny
    response_detail = client.get(f"/api/v1/products/{p2['id']}")
    assert response_detail.status_code == 200
    data_detail = response_detail.json()
    assert data_detail["name"] == "Kurtka"
    assert data_detail["quantity"] == 50


def test_update_product_tracks_history(client, db_session):
    """Śledzenie historii zmian"""
    response_create = client.post(
        "/api/v1/products/",
        json={"name": "Mysz", "price": 100, "quantity": 10, "category": "Elektronika"},
    )
    product_id = response_create.json()["id"]

    response_update = client.put(
        f"/api/v1/products/{product_id}",
        json={"name": "Mysz", "price": 120.5, "quantity": 8, "category": "Elektronika"},
    )
    assert response_update.status_code == 200
    assert response_update.json()["price"] == 120.5

    history_entries = db_session.query(ProductHistory).filter_by(product_id=product_id).order_by(
        ProductHistory.id).all()

    changes = [h for h in history_entries if
               h.changed_field not in ["product", "price", "quantity"] or h.old_value != "None"]

    assert len(changes) == 2
    price_change = next(h for h in changes if h.changed_field == "price")
    assert price_change.old_value == "100.0"
    assert price_change.new_value == "120.5"
    qty_change = next(h for h in changes if h.changed_field == "quantity")
    assert qty_change.old_value == "10"
    assert qty_change.new_value == "8"


def test_delete_product(client):
    """Uswuwanie produktu"""
    # 1. Utwórz
    response_create = client.post(
        "/api/v1/products/",
        json={"name": "DoUsuniecia", "price": 10, "quantity": 1, "category": "Książki"},
    )
    product_id = response_create.json()["id"]

    response_delete = client.delete(f"/api/v1/products/{product_id}")
    assert response_delete.status_code == 204

    response_get = client.get(f"/api/v1/products/{product_id}")
    assert response_get.status_code == 404


def test_forbidden_phrase_workflow(client):
    """Pełny test zabronionych fraz"""

    response_get_all = client.get("/api/v1/forbidden-phrases/")
    assert response_get_all.status_code == 200
    assert response_get_all.json() == []

    response_create_phrase = client.post(
        "/api/v1/forbidden-phrases/",
        json={"phrase": "TestFraza"}
    )
    assert response_create_phrase.status_code == 201
    phrase_data = response_create_phrase.json()
    assert phrase_data["phrase"] == "TestFraza"
    phrase_id = phrase_data["id"]

    response_get_all_2 = client.get("/api/v1/forbidden-phrases/")
    assert len(response_get_all_2.json()) == 1
    assert response_get_all_2.json()[0]["phrase"] == "TestFraza"

    response_create_product = client.post(
        "/api/v1/products/",
        json={"name": "ProduktzTestFraza", "price": 100, "quantity": 10, "category": "Elektronika"}
    )
    assert response_create_product.status_code == 422
    assert "Nazwa zawiera zabronioną frazę" in response_create_product.json()["detail"][0]["msg"]

    response_delete_phrase = client.delete(f"/api/v1/forbidden-phrases/{phrase_id}")
    assert response_delete_phrase.status_code == 204

    response_get_all_3 = client.get("/api/v1/forbidden-phrases/")
    assert response_get_all_3.json() == []

    response_create_product_2 = client.post(
        "/api/v1/products/",
        json={"name": "ProduktzTestFraza", "price": 100, "quantity": 10, "category": "Elektronika"}
    )
    assert response_create_product_2.status_code == 201
    assert response_create_product_2.json()["name"] == "ProduktzTestFraza"
