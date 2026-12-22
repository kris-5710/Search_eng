from pydantic import BaseModel, Field


class InternetDiscoveryResult(BaseModel):
    provider: str
    providerItemId: str
    kind: str = Field(default="website")
    title: str
    description: str | None = None
    sourceUrl: str
    imageUrl: str | None = None
    thumbnailUrl: str | None = None
    attribution: str | None = None
    license: str | None = None
    licenseUrl: str | None = None


class InternetDiscoveryResponse(BaseModel):
    items: list[InternetDiscoveryResult]
    total: int


class InternetBookmarkResponse(InternetDiscoveryResult):
    bookmarkedAt: str


class InternetBookmarkListResponse(BaseModel):
    items: list[InternetBookmarkResponse]
    total: int
