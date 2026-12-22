from abc import ABC, abstractmethod

from app.schemas.discovery import InternetDiscoveryResult


class DiscoveryProviderError(Exception):
    """Provider request or response failed; cached results may be reused."""


class DiscoveryProvider(ABC):
    provider_name: str

    @abstractmethod
    def search(
        self,
        query: str,
        limit: int,
    ) -> list[InternetDiscoveryResult]:
        """Return public discovery results for a text query."""
