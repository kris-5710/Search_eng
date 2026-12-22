from fastapi import APIRouter, HTTPException, Response, status

from app.schemas.collection import (
    CollectionCreate,
    CollectionDetailResponse,
    CollectionItemAdd,
    CollectionItemListResponse,
    CollectionItemResponse,
    CollectionListResponse,
    CollectionResponse,
    CollectionUpdate,
)
from app.services.collection_service import (
    CollectionItemNotFound,
    CollectionNameConflict,
    CollectionNotFound,
    CollectionValidationError,
    UNSET,
    add_collection_item_with_status,
    create_collection,
    delete_collection,
    get_collection,
    list_collection_items,
    list_collections,
    remove_collection_item,
    update_collection,
)


router = APIRouter()


def _http_error(error: Exception):
    if isinstance(error, CollectionNotFound):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    if isinstance(error, CollectionItemNotFound):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    if isinstance(error, CollectionNameConflict):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=str(error),
    ) from error


@router.get(
    "/collections",
    response_model=CollectionListResponse,
)
def get_collections():
    items, total = list_collections()
    return {
        "items": items,
        "total": total,
    }


@router.post(
    "/collections",
    response_model=CollectionResponse,
)
def post_collection(
    request: CollectionCreate,
    response: Response,
):
    try:
        collection = create_collection(
            request.name,
            request.description,
        )
    except (
        CollectionNameConflict,
        CollectionValidationError,
    ) as error:
        _http_error(error)
    response.status_code = status.HTTP_201_CREATED
    return collection


@router.patch(
    "/collections/{collection_id}",
    response_model=CollectionResponse,
)
def patch_collection(
    collection_id: int,
    request: CollectionUpdate,
):
    name = (
        request.name
        if "name" in request.model_fields_set
        else None
    )
    description = (
        request.description
        if "description" in request.model_fields_set
        else UNSET
    )
    try:
        return update_collection(
            collection_id,
            name,
            description,
        )
    except (
        CollectionNotFound,
        CollectionNameConflict,
        CollectionValidationError,
    ) as error:
        _http_error(error)


@router.delete(
    "/collections/{collection_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_collection_route(collection_id: int):
    try:
        delete_collection(collection_id)
    except CollectionNotFound as error:
        _http_error(error)


@router.get(
    "/collections/{collection_id}",
    response_model=CollectionDetailResponse,
)
def get_collection_route(collection_id: int):
    try:
        return get_collection(collection_id)
    except CollectionNotFound as error:
        _http_error(error)


@router.get(
    "/collections/{collection_id}/items",
    response_model=CollectionItemListResponse,
)
def get_collection_items_route(collection_id: int):
    try:
        items, total = list_collection_items(collection_id)
    except CollectionNotFound as error:
        _http_error(error)
    return {
        "items": items,
        "total": total,
    }


@router.post(
    "/collections/{collection_id}/items",
    response_model=CollectionItemResponse,
)
def post_collection_item_route(
    collection_id: int,
    request: CollectionItemAdd,
    response: Response,
):
    try:
        membership, created = add_collection_item_with_status(
            collection_id,
            request.itemType,
            request.itemRef,
            request.snapshot,
        )
    except (
        CollectionNotFound,
        CollectionItemNotFound,
        CollectionValidationError,
    ) as error:
        _http_error(error)
    if created:
        response.status_code = status.HTTP_201_CREATED
    return membership


@router.delete(
    "/collections/{collection_id}/items/{membership_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_collection_item_route(
    collection_id: int,
    membership_id: int,
):
    try:
        remove_collection_item(
            collection_id,
            membership_id,
        )
    except (
        CollectionNotFound,
        CollectionItemNotFound,
    ) as error:
        _http_error(error)
