import re
from urllib.parse import quote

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
from app.services.discovery.ranking import (
    normalize_text,
    text_relevance_score,
)


class WikimediaCommonsProvider(DiscoveryProvider):
    provider_name = "wikimedia_commons"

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
            "generator": "search",
            "gsrsearch": f"file:{query}",
            "gsrnamespace": "6",
            "gsrlimit": str(overfetch),
            "prop": "imageinfo",
            "iiprop": "url|extmetadata",
            "iiurlwidth": "800",
            "format": "json",
            "formatversion": "2",
        }

        try:
            if self.client is not None:
                response = self.client.get(
                    "https://commons.wikimedia.org/w/api.php",
                    params=params,
                )
            else:
                with httpx.Client(
                    timeout=REQUEST_TIMEOUT_SECONDS,
                    headers={"User-Agent": USER_AGENT},
                ) as client:
                    response = client.get(
                        "https://commons.wikimedia.org/w/api.php",
                        params=params,
                    )

            if response.status_code == 429:
                raise DiscoveryProviderError("Wikimedia Commons rate limited")
            response.raise_for_status()
            payload = response.json()
        except (
            httpx.TimeoutException,
            httpx.HTTPError,
            ValueError,
        ) as error:
            raise DiscoveryProviderError(
                f"Wikimedia Commons request failed: {error}"
            ) from error

        if not isinstance(payload, dict):
            raise DiscoveryProviderError("Malformed Wikimedia Commons response")

        query_payload = payload.get("query")
        if not isinstance(query_payload, dict):
            raise DiscoveryProviderError("Malformed Wikimedia Commons response")
        pages = query_payload.get("pages", [])
        if not isinstance(pages, list):
            return []

        ranked: list[tuple[int, int, InternetDiscoveryResult]] = []
        for page in pages:
            if not isinstance(page, dict):
                continue

            page_id = page.get("pageid")
            title = page.get("title")
            if not isinstance(title, str) or not title:
                continue

            image_info = page.get("imageinfo")
            if not isinstance(image_info, list) or not image_info:
                continue
            info = image_info[0]
            if not isinstance(info, dict):
                continue

            source_url = (
                f"https://commons.wikimedia.org/wiki/"
                f"{quote(title, safe='')}"
            )
            original_url = info.get("url")
            thumbnail_url = info.get("thumburl")
            extmetadata = info.get("extmetadata", {})
            if not isinstance(extmetadata, dict):
                extmetadata = {}

            attribution = self._metadata_value(
                extmetadata,
                "Artist",
            )
            license_name = self._metadata_value(
                extmetadata,
                "LicenseShortName",
            )
            license_url = self._metadata_value(
                extmetadata,
                "LicenseUrl",
            )

            title_without_extension = re.sub(
                r"\.(jpg|jpeg|png|gif|svg|webp)\s*$",
                "",
                title,
                flags=re.IGNORECASE,
            )
            title_without_extension = normalize_text(
                title_without_extension
            )
            score = text_relevance_score(
                query,
                title_without_extension,
            )
            if not original_url and not thumbnail_url:
                score -= 30

            ranked.append(
                (
                    score,
                    len(ranked),
                    InternetDiscoveryResult(
                    provider=self.provider_name,
                    providerItemId=str(page_id) if page_id is not None else title,
                    kind="image",
                    title=title,
                    sourceUrl=source_url,
                    imageUrl=(
                        original_url
                        if isinstance(original_url, str) and original_url
                        else None
                    ),
                    thumbnailUrl=(
                        thumbnail_url
                        if isinstance(thumbnail_url, str) and thumbnail_url
                        else None
                    ),
                    attribution=attribution,
                    license=license_name,
                    licenseUrl=license_url,
                    ),
                )
            )

        ranked.sort(key=lambda item: (-item[0], item[1]))
        results = [item[2] for item in ranked]
        return results[:limit]

    @staticmethod
    def _metadata_value(
        metadata: dict,
        key: str,
    ) -> str | None:
        value = metadata.get(key)
        if not isinstance(value, dict):
            return None
        text = value.get("value")
        if not isinstance(text, str):
            return None
        text = text.strip()
        return text or None
