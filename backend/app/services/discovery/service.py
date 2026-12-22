import httpx

from app.schemas.discovery import InternetDiscoveryResult
from app.services.discovery.base import (
    DiscoveryProvider,
    DiscoveryProviderError,
)
from app.services.discovery.cache import (
    DiscoveryCache,
    canonicalize_url,
    normalize_cache_query,
)
from app.services.discovery.commons import WikimediaCommonsProvider
from app.services.discovery.network import (
    USER_AGENT,
    REQUEST_TIMEOUT_SECONDS,
)
from app.services.discovery.wikipedia import WikipediaProvider
from app.services.discovery.wikidata import WikidataProvider


class DiscoveryService:
    provider_names = (
        "commons",
        "wikipedia",
        "wikidata",
    )

    def __init__(
        self,
        providers: dict[str, DiscoveryProvider] | None = None,
        cache: DiscoveryCache | None = None,
    ) -> None:
        self.providers = providers
        self.cache = cache or DiscoveryCache()
        self.cache_enabled = providers is None

    def search(
        self,
        query: str,
        limit: int = 20,
        providers: list[str] | None = None,
    ) -> list[InternetDiscoveryResult]:
        selected_names = providers or list(self.provider_names)
        unknown = [
            name
            for name in selected_names
            if name not in self.provider_names
        ]
        if unknown:
            raise ValueError(
                f"Unknown discovery provider: {unknown[0]}"
            )

        if self.providers is not None:
            provider_instances = []
            for name in selected_names:
                provider_instance = self.providers.get(name)
                if provider_instance is None:
                    continue
                setattr(
                    provider_instance,
                    "_lens_cache_provider_name",
                    name,
                )
                provider_instances.append(provider_instance)
        else:
            with httpx.Client(
                timeout=REQUEST_TIMEOUT_SECONDS,
                headers={"User-Agent": USER_AGENT},
            ) as client:
                provider_instances = [
                    provider
                    for name in selected_names
                    for provider in (
                        [WikimediaCommonsProvider(client)]
                        if name == "commons"
                        else [WikipediaProvider(client)]
                        if name == "wikipedia"
                        else [WikidataProvider(client)]
                    )
                ]

                return self._merge(
                    provider_instances,
                    query,
                    limit,
                )

        return self._merge(
            provider_instances,
            query,
            limit,
        )

    def _merge(
        self,
        provider_instances: list[DiscoveryProvider],
        query: str,
        limit: int,
    ) -> list[InternetDiscoveryResult]:
        merged: list[InternetDiscoveryResult] = []
        seen: set[str] = set()
        seen_provider_items: set[str] = set()
        normalized_query = normalize_cache_query(query)

        for provider in provider_instances:
            cache_provider = self._cache_provider_name(provider)
            cached, valid = self.cache.lookup(
                normalized_query,
                cache_provider,
                limit,
            )
            if valid:
                provider_results = cached or []
            else:
                stale_results = self.cache.lookup_stale(
                    normalized_query,
                    cache_provider,
                    limit,
                )
                try:
                    provider_results = provider.search(query, 50)
                except (DiscoveryProviderError, Exception):
                    provider_results = stale_results
                else:
                    if isinstance(provider_results, list):
                        try:
                            self.cache.insert(
                                normalized_query,
                                cache_provider,
                                provider_results,
                            )
                        except Exception:
                            pass

            if not isinstance(provider_results, list):
                continue

            for result in provider_results:
                canonical = canonicalize_url(result.sourceUrl)
                provider_item_key = (
                    f"{result.provider}:{result.providerItemId}"
                )
                if provider_item_key in seen_provider_items:
                    continue
                seen_provider_items.add(provider_item_key)

                if canonical:
                    if canonical in seen:
                        continue
                    seen.add(canonical)

                merged.append(result)
                if len(merged) >= limit:
                    return merged

        return merged

    @staticmethod
    def _cache_provider_name(provider: DiscoveryProvider) -> str:
        configured_name = getattr(
            provider,
            "_lens_cache_provider_name",
            None,
        )
        if isinstance(configured_name, str):
            return configured_name
        mapping = {
            "wikimedia_commons": "commons",
            "wikipedia": "wikipedia",
            "wikidata": "wikidata",
        }
        return mapping.get(provider.provider_name, provider.provider_name)
