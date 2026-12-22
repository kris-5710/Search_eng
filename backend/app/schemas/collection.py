from pydantic import BaseModel, Field

from app.schemas.discovery import InternetDiscoveryResult
from app.schemas.item import DiscoveryItem


class CollectionCreate(BaseModel):
    name: str
    description: str | None = None


class CollectionUpdate(BaseModel):
    name: str | None = None
    description: str | None = None


class CollectionResponse(BaseModel):
    id: int
    name: str
    description: str | None = None
    ownerId: str
    itemCount: int = 0
    createdAt: str
    updatedAt: str


class CollectionListResponse(BaseModel):
    items: list[CollectionResponse]
    total: int


class CollectionItemAdd(BaseModel):
    itemType: str
    itemRef: str
    snapshot: InternetDiscoveryResult | None = None


class CollectionItemResponse(BaseModel):
    membershipId: int
    collectionId: int
    ownerId: str
    itemType: str
    itemRef: str
    position: int
    snapshot: dict
    createdAt: str


class CollectionItemListResponse(BaseModel):
    items: list[CollectionItemResponse]
    total: int


class CollectionDetailResponse(CollectionResponse):
    items: list[CollectionItemResponse] = Field(default_factory=list)
