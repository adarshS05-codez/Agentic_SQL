from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.routes.auth_routes import router as auth_router
from src.routes.ingestion_routes import router as ingestion_router
from src.routes.monitoring_routes import router as monitoring_router
from src.routes.investigation_routes import router as investigation_router
from src.routes.alert_routes import router as alert_router
from src.routes.schema_routes import router as schema_router

app = FastAPI(title="Cereon API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(ingestion_router)
app.include_router(monitoring_router)
app.include_router(investigation_router)
app.include_router(alert_router)
app.include_router(schema_router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "cereon-api"}

