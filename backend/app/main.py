from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.config import settings
from app.database import async_session_factory, init_db
from app.seed import seed_initial_data
from app.services.digest import digest_service
from app.services.runtime_settings import runtime_settings_service
from app.services.scheduler import start_scheduler, stop_scheduler

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
logger = logging.getLogger("loom")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Loom backend (%s)...", settings.app_env)
    await init_db()
    async with async_session_factory() as db:
        await runtime_settings_service.load(db)
        await seed_initial_data(db)
        await digest_service.get_or_generate_today(db, force_refresh=False)
    start_scheduler()
    yield
    stop_scheduler()
    logger.info("Loom backend shut down cleanly.")


app = FastAPI(
    title="Loom（织讯）Intelligence API",
    description="Personal high-signal information aggregation, AI weave engine, and multi-channel push API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "loom-backend", "version": "0.1.0"}
