from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.config.settings import get_settings
from src.routes.auth_routes import router as auth_router
from src.routes.ingestion_routes import router as ingestion_router
from src.routes.monitoring_routes import router as monitoring_router
from src.routes.investigation_routes import router as investigation_router
from src.routes.schema_routes import router as schema_router

settings = get_settings()

app = FastAPI(title="Cereon API", version="1.0.0")

allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
if settings.CORS_ORIGINS:
    allowed_origins.extend(
        o.strip().rstrip("/") for o in settings.CORS_ORIGINS.split(",") if o.strip()
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(ingestion_router)
app.include_router(monitoring_router)
app.include_router(investigation_router)
app.include_router(schema_router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "cereon-api"}

