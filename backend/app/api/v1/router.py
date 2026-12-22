from fastapi import APIRouter

from app.api.v1.health import router as health_router
from app.api.v1.feed import router as feed_router
from app.api.v1.visual_search import router as visual_search_router
from app.api.v1.discovery import router as discovery_router
from app.api.v1.internet_bookmarks import router as internet_bookmarks_router
from app.api.v1.collections import router as collections_router

api_router = APIRouter()

api_router.include_router(health_router)
api_router.include_router(feed_router)
api_router.include_router(visual_search_router)
api_router.include_router(discovery_router)
api_router.include_router(internet_bookmarks_router)
api_router.include_router(collections_router)