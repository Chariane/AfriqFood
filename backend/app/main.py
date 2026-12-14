import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.models import Base
from app.session import engine
from services.admin_services.routers.admin import router as admin_router
from services.app_setings_services.routers.app_setings import router as app_settings_router
from services.auth_services.routers.auth import router as auth_router
from services.categorie_services.routers.category import router as category_router
from services.livreur_services.routers.livreur import router as courier_router
from services.menu_services.routers.menu import router as menu_router
from services.order_services.routers.order import router as order_router
from services.paiement_services.routers.paiement import router as payment_router
from services.super_admin_services.routers.super_admin import router as super_admin_router
from services.user_services.routers.user import router as user_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # The Neon database is created empty; SQLAlchemy creates missing tables on startup.
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="AfriqFood API",
    description="API unifiée pour les commandes, les menus et les livraisons AfriqFood.",
    version="1.0.0",
    lifespan=lifespan,
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv("FRONTEND_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

static_directory = Path(__file__).resolve().parents[1] / "static"
static_directory.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_directory), name="static")

app.include_router(auth_router, prefix="/auth")
app.include_router(user_router, prefix="/users")
app.include_router(courier_router, prefix="/livreur")
app.include_router(admin_router, prefix="/admin")
app.include_router(super_admin_router, prefix="/super_admin")
app.include_router(app_settings_router, prefix="/app_setings")
app.include_router(category_router, prefix="/categories")
app.include_router(menu_router, prefix="/menu")
app.include_router(order_router, prefix="/order")
app.include_router(payment_router, prefix="/paiement")


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "service": "AfriqFood API"}
