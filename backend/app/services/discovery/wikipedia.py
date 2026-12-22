from urllib.parse import quote
from html.parser import HTMLParser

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


class _SnippetTextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        if data:
            self.parts.append(data)


def _plain_text_snippet(snippet: str | None) -> str | None:
    if not isinstance(snippet, str):
        return None
    parser = _SnippetTextParser()
    try:
        parser.feed(snippet)
        parser.close()
    except Exception:
        return snippet
    text = " ".join(parser.parts)
    return " ".join(text.split()) or None


class WikipediaProvider(DiscoveryProvider):
    provider_name = "wikipedia"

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
            "action": "query",
            "list": "search",
            "srsearch": query,
            "srlimit": str(overfetch),
            "format": "json",
            "formatversion": "2",
        }

        try:
            if self.client is not None:
                response = self.client.get(
                    "https://en.wikipedia.org/w/api.php",
                    params=params,
                )
            else:
                with httpx.Client(
                    timeout=REQUEST_TIMEOUT_SECONDS,
                    headers={"User-Agent": USER_AGENT},
                ) as client:
                    response = client.get(
                        "https://en.wikipedia.org/w/api.php",
                        params=params,
                    )

            if response.status_code == 429:
                raise DiscoveryProviderError("Wikipedia rate limited")
            response.raise_for_status()
            payload = response.json()
        except (
            httpx.TimeoutException,
            httpx.HTTPError,
            ValueError,
        ) as error:
            raise DiscoveryProviderError(
                f"Wikipedia request failed: {error}"
            ) from error

        if not isinstance(payload, dict):
            raise DiscoveryProviderError("Malformed Wikipedia response")
        query_payload = payload.get("query")
        if not isinstance(query_payload, dict):
            raise DiscoveryProviderError("Malformed Wikipedia response")
        search = query_payload.get("search", [])
        if not isinstance(search, list):
            return []

        ranked: list[tuple[int, int, InternetDiscoveryResult]] = []
        for item in search:
            if not isinstance(item, dict):
                continue
            title = item.get("title")
            page_id = item.get("pageid")
            if not isinstance(title, str) or not title:
                continue

            snippet = _plain_text_snippet(item.get("snippet"))

            ranked.append(
                (
                    text_relevance_score(query, title, snippet),
                    len(ranked),
                    InternetDiscoveryResult(
                    provider=self.provider_name,
                    providerItemId=str(page_id) if page_id is not None else title,
                    kind="article",
                    title=title,
                    description=snippet,
                    sourceUrl=(
                        "https://en.wikipedia.org/wiki/"
                        f"{quote(title, safe='')}"
                    ),
                    ),
                )
            )

        ranked.sort(key=lambda item: (-item[0], item[1]))
        results = [item[2] for item in ranked]
        return results[:limit]
