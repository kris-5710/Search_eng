from fastapi import APIRouter, HTTPException, Query, Response, status

from app.schemas.discovery import (
    InternetBookmarkListResponse,
    InternetBookmarkResponse,
    InternetDiscoveryResult,
)
from app.services.internet_bookmark_service import (
    InternetBookmarkConflict,
    InternetBookmarkNotFound,
    delete_internet_bookmark,
    get_internet_bookmark,
    list_internet_bookmarks,
    save_internet_bookmark,
)


router = APIRouter()


@router.get(
    "/bookmarks/internet",
    response_model=InternetBookmarkListResponse,
)
def get_internet_bookmarks(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    items, total = list_internet_bookmarks(
        limit=limit,
        offset=offset,
    )
    return {
        "items": items,
        "total": total,
    }


@router.post(
    "/bookmarks/internet",
    response_model=InternetBookmarkResponse,
)
def post_internet_bookmark(
    result: InternetDiscoveryResult,
    response: Response,
):
    try:
        bookmark, created = save_internet_bookmark(result)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    except InternetBookmarkConflict as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    if created:
        response.status_code = status.HTTP_201_CREATED
    return bookmark


@router.get(
    "/bookmarks/internet/{provider}/{provider_item_id}",
    response_model=InternetBookmarkResponse,
)
def get_internet_bookmark_route(
    provider: str,
    provider_item_id: str,
):
    try:
        return get_internet_bookmark(
            provider,
            provider_item_id,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    except InternetBookmarkNotFound as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error


@router.delete(
    "/bookmarks/internet/{provider}/{provider_item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_internet_bookmark_route(
    provider: str,
    provider_item_id: str,
):
    try:
        delete_internet_bookmark(
            provider,
            provider_item_id,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    except InternetBookmarkNotFound as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
