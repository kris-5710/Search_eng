from fastapi import APIRouter, HTTPException, Query, status

from app.schemas.discovery import InternetDiscoveryResponse
from app.services.discovery import DiscoveryService


router = APIRouter()


@router.get(
    "/discovery/search",
    response_model=InternetDiscoveryResponse,
)
def search_internet_discovery(
    q: str = Query(..., min_length=1, max_length=200),
    limit: int = Query(default=20, ge=1, le=50),
    providers: str = Query(
        default="commons,wikipedia,wikidata",
        max_length=100,
    ),
):
    selected = [
        provider.strip().lower()
        for provider in providers.split(",")
        if provider.strip()
    ]
    if not selected:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one discovery provider is required.",
        )

    try:
        items = DiscoveryService().search(
            query=q.strip(),
            limit=limit,
            providers=selected,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    return {
        "items": items,
        "total": len(items),
    }
