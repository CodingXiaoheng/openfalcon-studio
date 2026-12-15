from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import init_db
from .routers import (
    auth_router,
    debug_router,
    device_router,
    fs_router,
    saved_devices_router,
    stats_router,
    wish_router,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="OpenFalcon Studio API",
    description="LAN Dictionary Pen Debugger & Gemini Neon Wish-to-MiniApp Backend",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(saved_devices_router.router)
app.include_router(device_router.router)
app.include_router(debug_router.router)
app.include_router(fs_router.router)
app.include_router(wish_router.router)
app.include_router(stats_router.router)


@app.get("/api/health")
def health():
    return {
        "ok": True,
        "service": "openfalcon-studio",
        "gemini_model": settings.gemini_model,
        "gemini_configured": bool(
            settings.gemini_api_key and not settings.gemini_api_key.startswith("replace-")
        ),
        "build_pool_ready": (settings.build_pool_dir / "node_modules").exists(),
        "lan_default_port": settings.lan_default_port,
    }
