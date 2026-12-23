from fastapi import APIRouter

from app.api import (
    channels,
    digest,
    insights,
    items,
    push,
    settings as settings_api,
    sources,
    stats,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(channels.router)
api_router.include_router(sources.router)
api_router.include_router(items.router)
api_router.include_router(digest.router)
api_router.include_router(push.router)
api_router.include_router(stats.router)
api_router.include_router(settings_api.router)
api_router.include_router(insights.router)
