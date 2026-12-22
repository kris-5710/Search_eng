import httpx

from app.schemas.discovery import InternetDiscoveryResult
from app.services.discovery.base import (
    DiscoveryProvider,
    DiscoveryProviderError,
)
from app.services.discovery.network import (
    USER_AGENT,
    REQUEST_TIMEOUT_SECONDS,
)
from app.services.discovery.ranking import text_relevance_score


class WikidataProvider(DiscoveryProvider):
    provider_name = "wikidata"

    def __init__(
        self,
        client: httpx.Client | None = None,
    ) -> None:
        self.client = client

    def search(
        self,
        query: str,
        limit: int,
    ) -> list[InternetDiscoveryResult]:
        overfetch = min(max(limit * 3, 15), 50)
        params = {
            "action": "wbsearchentities",
            "search": query,
            "language": "en",
            "limit": str(overfetch),
            "format": "json",
        }

        try:
            if self.client is not None:
                response = self.client.get(
                    "https://www.wikidata.org/w/api.php",
                    params=params,
                )
            else:
                with httpx.Client(
                    timeout=REQUEST_TIMEOUT_SECONDS,
                    headers={"User-Agent": USER_AGENT},
                ) as client:
                    response = client.get(
                        "https://www.wikidata.org/w/api.php",
                        params=params,
                    )

            if response.status_code == 429:
                raise DiscoveryProviderError("Wikidata rate limited")
            response.raise_for_status()
            payload = response.json()
        except (
            httpx.TimeoutException,
            httpx.HTTPError,
            ValueError,
        ) as error:
            raise DiscoveryProviderError(
                f"Wikidata request failed: {error}"
            ) from error

        if not isinstance(payload, dict):
            raise DiscoveryProviderError("Malformed Wikidata response")
        entities = payload.get("search")
        if not isinstance(entities, list):
            return []

        ranked: list[tuple[int, int, InternetDiscoveryResult]] = []
        for entity in entities:
            if not isinstance(entity, dict):
                continue
            entity_id = entity.get("id")
            title = entity.get("label")
            if not isinstance(entity_id, str) or not entity_id:
                continue
            if not isinstance(title, str) or not title:
                title = entity_id

            description = entity.get("description")
            if not isinstance(description, str):
                description = None

            ranked.append(
                (
                    text_relevance_score(query, title, description),
                    len(ranked),
                    InternetDiscoveryResult(
                    provider=self.provider_name,
                    providerItemId=entity_id,
                    kind="entity",
                    title=title,
                    description=description,
                    sourceUrl=f"https://www.wikidata.org/wiki/{entity_id}",
                    ),
                )
            )

        ranked.sort(key=lambda item: (-item[0], item[1]))
        results = [item[2] for item in ranked]
        return results[:limit]
