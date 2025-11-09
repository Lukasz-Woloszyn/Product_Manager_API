from fastapi import FastAPI
from .database import engine, Base
from .api import endpoints

# Utworzenie tabel jeśli nie istnieją
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Product Management API",
    description="API do zarządzania produktami.",
    version="1.0.0"
)

# Dołączanie routerów z endpointami
app.include_router(endpoints.router)

app.include_router(endpoints.phrase_router)

@app.get("/")
def read_root():
    return {"message": "Product Management API. Więcej na /docs."}
