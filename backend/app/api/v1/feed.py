from fastapi import APIRouter, Query

from app.schemas.item import DiscoveryFeedResponse
from app.services.item_service import get_discovery_items

router = APIRouter()


@router.get("/feed", response_model=DiscoveryFeedResponse)
def get_feed(
    query: str | None = None,
    category: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    items, total = get_discovery_items(
        query=query,
        category=category,
        limit=limit,
        offset=offset,
    )

    return {
        "items": items,
        "total": total,
    }