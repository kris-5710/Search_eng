from io import BytesIO

from fastapi import APIRouter, File, HTTPException, Query, UploadFile, status
from PIL import Image

from app.schemas.item import VisualSearchResponse
from app.ml.image_features import InvalidImageError
from app.services.visual_search_service import search_visual_index


router = APIRouter()

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
ALLOWED_MIME_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
}
MIME_TO_FORMAT = {
    "image/jpeg": {"JPEG"},
    "image/png": {"PNG"},
    "image/webp": {"WEBP"},
}


def validate_upload_format(
    image_bytes: bytes,
    content_type: str,
) -> None:
    try:
        with Image.open(BytesIO(image_bytes)) as image:
            image_format = image.format
            if image_format not in MIME_TO_FORMAT[content_type]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="The uploaded content does not match its declared image type.",
                )
            image.verify()
    except HTTPException:
        raise
    except (OSError, ValueError, SyntaxError) as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Malformed or unsupported image data.",
        ) from error


@router.post("/search/visual", response_model=VisualSearchResponse)
async def visual_search(
    file: UploadFile = File(...),
    limit: int = Query(default=20, ge=1, le=100),
):
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An image filename is required.",
        )

    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unsupported image type. Use JPEG, PNG or WebP.",
        )

    image_bytes = await file.read(MAX_UPLOAD_BYTES + 1)
    if not image_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image is empty.",
        )
    if len(image_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Uploaded image exceeds the 5 MB limit.",
        )

    validate_upload_format(image_bytes, file.content_type)

    try:
        items = search_visual_index(image_bytes, limit=limit)
    except InvalidImageError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )

    return {
        "items": items,
        "total": len(items),
    }
