from pydantic import BaseModel, Field


class DiscoveryItem(BaseModel):
    id: str
    title: str
    category: str
    source: str
    sourceUrl: str
    imageSrc: str
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    alt: str
    tags: list[str] = Field(default_factory=list)
    palette: list[str] = Field(default_factory=list)


class DiscoveryFeedResponse(BaseModel):
    items: list[DiscoveryItem]
    total: int


class VisualSearchResult(DiscoveryItem):
    similarity: float = Field(ge=-1.0, le=1.0)


class VisualSearchResponse(BaseModel):
    items: list[VisualSearchResult]
    total: int