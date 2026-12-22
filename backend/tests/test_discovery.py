import sqlite3
import threading
import time
from contextlib import closing

import httpx
import pytest
from fastapi.testclient import TestClient

import app.api.v1.discovery as discovery_api
import app.services.discovery.cache as cache_module
from app.main import app
from app.schemas.discovery import InternetDiscoveryResult
from app.services.discovery.commons import WikimediaCommonsProvider
from app.services.discovery.base import DiscoveryProviderError
from app.services.discovery.cache import (
    DiscoveryCache,
    normalize_cache_query,
)
from app.services.discovery.service import DiscoveryService
from app.services.discovery.wikipedia import WikipediaProvider
from app.services.discovery.wikidata import WikidataProvider


client = TestClient(app)


def mock_client(handler) -> httpx.Client:
    return httpx.Client(
        transport=httpx.MockTransport(handler),
        timeout=2.0,
    )


def test_commons_provider_returns_typed_metadata():
    def handler(request):
        assert "commons.wikimedia.org" in str(request.url)
        return httpx.Response(
            200,
            json={
                "query": {
                    "pages": [
                        {
                            "pageid": 123,
                            "title": "File:Red chair.jpg",
                            "imageinfo": [
                                {
                                    "url": "https://upload.wikimedia.org/red-chair.jpg",
                                    "thumburl": "https://upload.wikimedia.org/thumb/red-chair.jpg",
                                    "extmetadata": {
                                        "Artist": {"value": "Example Photographer"},
                                        "LicenseShortName": {"value": "CC BY-SA 4.0"},
                                        "LicenseUrl": {
                                            "value": "https://creativecommons.org/licenses/by-sa/4.0/"
                                        },
                                    },
                                }
                            ],
                        }
                    ]
                }
            },
        )

    with mock_client(handler) as http_client:
        results = WikimediaCommonsProvider(http_client).search("red chair", 10)

    assert len(results) == 1
    result = results[0]
    assert result.provider == "wikimedia_commons"
    assert result.providerItemId == "123"
    assert result.kind == "image"
    assert result.title == "File:Red chair.jpg"
    assert result.sourceUrl.startswith("https://commons.wikimedia.org/wiki/")
    assert result.imageUrl.endswith("red-chair.jpg")
    assert result.thumbnailUrl is not None
    assert result.attribution == "Example Photographer"
    assert result.license == "CC BY-SA 4.0"
    assert result.licenseUrl.endswith("/4.0/")


def test_commons_provider_handles_missing_metadata():
    def handler(request):
        return httpx.Response(
            200,
            json={
                "query": {
                    "pages": [
                        {
                            "pageid": None,
                            "title": "File:Unknown.jpg",
                            "imageinfo": [{"url": "https://example.org/unknown.jpg"}],
                        }
                    ]
                }
            },
        )

    with mock_client(handler) as http_client:
        results = WikimediaCommonsProvider(http_client).search("unknown", 10)

    assert len(results) == 1
    assert results[0].providerItemId == "File:Unknown.jpg"
    assert results[0].thumbnailUrl is None
    assert results[0].attribution is None
    assert results[0].license is None


def test_wikipedia_provider_returns_article_results():
    def handler(request):
        return httpx.Response(
            200,
            json={
                "query": {
                    "search": [
                        {
                            "pageid": 42,
                            "title": "Chair",
                            "snippet": "A chair is a piece of furniture.",
                        }
                    ]
                }
            },
        )

    with mock_client(handler) as http_client:
        results = WikipediaProvider(http_client).search("chair", 10)

    assert len(results) == 1
    assert results[0].provider == "wikipedia"
    assert results[0].kind == "article"
    assert results[0].providerItemId == "42"
    assert results[0].description == "A chair is a piece of furniture."
    assert results[0].sourceUrl == "https://en.wikipedia.org/wiki/Chair"


def test_wikidata_provider_returns_entity_results():
    def handler(request):
        return httpx.Response(
            200,
            json={
                "search": [
                    {
                        "id": "Q15026",
                        "label": "chair",
                        "description": "piece of furniture",
                    }
                ]
            },
        )

    with mock_client(handler) as http_client:
        results = WikidataProvider(http_client).search("chair", 10)

    assert len(results) == 1
    assert results[0].provider == "wikidata"
    assert results[0].kind == "entity"
    assert results[0].providerItemId == "Q15026"
    assert results[0].description == "piece of furniture"
    assert results[0].sourceUrl == "https://www.wikidata.org/wiki/Q15026"


@pytest.mark.parametrize(
    "provider",
    [
        WikimediaCommonsProvider,
        WikipediaProvider,
        WikidataProvider,
    ],
)
def test_provider_returns_empty_for_http_errors_and_malformed_payloads(provider):
    def error_handler(request):
        return httpx.Response(503, json={"error": "unavailable"})

    with mock_client(error_handler) as http_client:
        with pytest.raises(DiscoveryProviderError):
            provider(http_client).search("chair", 10)

    def malformed_handler(request):
        return httpx.Response(200, json=["not", "an", "object"])

    with mock_client(malformed_handler) as http_client:
        with pytest.raises(DiscoveryProviderError):
            provider(http_client).search("chair", 10)


@pytest.mark.parametrize(
    "provider",
    [
        WikimediaCommonsProvider,
        WikipediaProvider,
        WikidataProvider,
    ],
)
def test_provider_handles_timeout_and_rate_limit(provider):
    def timeout_handler(request):
        raise httpx.ReadTimeout("provider timeout", request=request)

    with mock_client(timeout_handler) as http_client:
        with pytest.raises(DiscoveryProviderError):
            provider(http_client).search("chair", 10)

    def rate_limit_handler(request):
        return httpx.Response(429, json={"error": "rate limited"})

    with mock_client(rate_limit_handler) as http_client:
        with pytest.raises(DiscoveryProviderError):
            provider(http_client).search("chair", 10)


def test_provider_search_returns_empty_when_query_has_no_results():
    def handler(request):
        if "commons.wikimedia.org" in str(request.url):
            return httpx.Response(200, json={"query": {"pages": []}})
        return httpx.Response(200, json={"query": {"search": []}})

    with mock_client(handler) as commons_client:
        commons = WikimediaCommonsProvider(commons_client).search("zzz", 10)
    with mock_client(handler) as wikipedia_client:
        wikipedia = WikipediaProvider(wikipedia_client).search("zzz", 10)

    assert commons == []
    assert wikipedia == []


class StubProvider:
    provider_name = "stub"

    def __init__(self, results):
        self.results = results

    def search(self, query, limit):
        return self.results[:limit]


def test_discovery_service_deduplicates_by_canonical_url():
    duplicate = InternetDiscoveryResult(
        provider="wikimedia_commons",
        providerItemId="image-1",
        kind="image",
        title="Same image",
        sourceUrl="https://example.org/view#section",
    )
    canonical_duplicate = InternetDiscoveryResult(
        provider="wikipedia",
        providerItemId="article-1",
        kind="article",
        title="Duplicate",
        sourceUrl="https://EXAMPLE.ORG/view",
    )
    unique = InternetDiscoveryResult(
        provider="wikidata",
        providerItemId="Q1",
        kind="entity",
        title="Unique",
        sourceUrl="https://www.wikidata.org/wiki/Q1",
    )

    service = DiscoveryService(
        providers={
            "commons": StubProvider([duplicate]),
            "wikipedia": StubProvider([canonical_duplicate]),
            "wikidata": StubProvider([unique]),
        }
    )

    results = service.search(
        "chair",
        limit=10,
        providers=["commons", "wikipedia", "wikidata"],
    )

    assert len(results) == 2
    assert results[0].title == "Same image"
    assert results[1].title == "Unique"


def test_discovery_service_honors_limit_and_rejects_unknown_provider():
    result = InternetDiscoveryResult(
        provider="wikidata",
        providerItemId="Q1",
        kind="entity",
        title="Chair",
        sourceUrl="https://www.wikidata.org/wiki/Q1",
    )
    service = DiscoveryService(
        providers={"wikidata": StubProvider([result])}
    )

    assert len(service.search("chair", limit=1, providers=["wikidata"])) == 1
    with pytest.raises(ValueError, match="Unknown discovery provider"):
        service.search("chair", providers=["unknown"])


def test_discovery_endpoint(monkeypatch):
    result = InternetDiscoveryResult(
        provider="wikipedia",
        providerItemId="42",
        kind="article",
        title="Chair",
        description="Furniture",
        sourceUrl="https://en.wikipedia.org/wiki/Chair",
    )

    class StubService:
        def search(self, query, limit, providers):
            assert query == "chair"
            assert limit == 5
            assert providers == ["wikipedia"]
            return [result]

    monkeypatch.setattr(discovery_api, "DiscoveryService", StubService)

    response = client.get(
        "/api/v1/discovery/search",
        params={
            "q": "chair",
            "limit": 5,
            "providers": "wikipedia",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["provider"] == "wikipedia"
    assert data["items"][0]["sourceUrl"] == "https://en.wikipedia.org/wiki/Chair"


def test_wikidata_exact_label_ranks_above_weak_matches():
    def handler(request):
        return httpx.Response(
            200,
            json={
                "search": [
                    {
                        "id": "Q1",
                        "label": "C",
                        "description": "programming language",
                    },
                    {
                        "id": "Q2",
                        "label": "Architecture",
                        "description": "process of planning, designing and construction",
                    },
                    {
                        "id": "Q3",
                        "label": "architectural firm",
                        "description": "company offering architecture-related services",
                    },
                ]
            },
        )

    with mock_client(handler) as http_client:
        results = WikidataProvider(http_client).search("architecture", 3)

    assert [result.providerItemId for result in results] == ["Q2", "Q3", "Q1"]


def test_wikidata_preserves_distinct_ids_with_duplicate_labels():
    def handler(request):
        return httpx.Response(
            200,
            json={
                "search": [
                    {"id": "Q10", "label": "Architecture", "description": "art and science"},
                    {"id": "Q11", "label": "architecture", "description": "magazine"},
                ]
            },
        )

    with mock_client(handler) as http_client:
        results = WikidataProvider(http_client).search("architecture", 2)

    assert len(results) == 2
    assert {result.providerItemId for result in results} == {"Q10", "Q11"}


def test_wikipedia_strips_search_highlighting():
    def handler(request):
        return httpx.Response(
            200,
            json={
                "query": {
                    "search": [
                        {
                            "pageid": 50,
                            "title": "Gothic architecture",
                            "snippet": "<span class=\"searchmatch\">Gothic architecture</span> is a style.",
                        },
                        {
                            "pageid": 51,
                            "title": "Architecture",
                            "snippet": "<span class=\"searchmatch\">Architecture</span> is planning.",
                        },
                    ]
                }
            },
        )

    with mock_client(handler) as http_client:
        results = WikipediaProvider(http_client).search("architecture", 2)

    assert results[0].title == "Architecture"
    assert results[0].description == "Architecture is planning."
    assert "<span" not in results[0].description


def test_commons_normalizes_titles_and_ranks_exact_match_first():
    def handler(request):
        return httpx.Response(
            200,
            json={
                "query": {
                    "pages": [
                        {
                            "pageid": 20,
                            "title": "File:Architecture_history.jpg",
                            "imageinfo": [{"url": "https://upload.wikimedia.org/history.jpg"}],
                        },
                        {
                            "pageid": 21,
                            "title": "File:Architecture.png",
                            "imageinfo": [{"url": "https://upload.wikimedia.org/exact.png"}],
                        },
                    ]
                }
            },
        )

    with mock_client(handler) as http_client:
        results = WikimediaCommonsProvider(http_client).search("architecture", 2)

    assert results[0].title == "File:Architecture.png"
    assert results[0].license is None
    assert results[0].imageUrl.endswith("exact.png")


def test_service_deduplicates_provider_item_ids_and_canonical_urls():
    first = InternetDiscoveryResult(
        provider="wikidata",
        providerItemId="Q1",
        kind="entity",
        title="Architecture",
        sourceUrl="https://www.wikidata.org/wiki/Q1",
    )
    duplicate_id = InternetDiscoveryResult(
        provider="wikidata",
        providerItemId="Q1",
        kind="entity",
        title="Architecture duplicate",
        sourceUrl="https://www.wikidata.org/wiki/Q1",
    )
    duplicate_url = InternetDiscoveryResult(
        provider="wikimedia_commons",
        providerItemId="123",
        kind="image",
        title="Architecture image",
        sourceUrl="https://www.wikidata.org/wiki/Q1#section",
    )
    distinct_id = InternetDiscoveryResult(
        provider="wikidata",
        providerItemId="Q2",
        kind="entity",
        title="architecture",
        sourceUrl="https://www.wikidata.org/wiki/Q2",
    )

    service = DiscoveryService(
        providers={
            "wikidata": StubProvider([first, duplicate_id, distinct_id]),
            "commons": StubProvider([duplicate_url]),
        }
    )

    results = service.search(
        "architecture",
        limit=10,
        providers=["wikidata", "commons"],
    )

    assert len(results) == 2
    assert {result.providerItemId for result in results} == {"Q1", "Q2"}


def create_cache_database(tmp_path):
    database_path = tmp_path / "cache.db"

    def get_connection():
        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    from app.db.schema import create_tables

    with closing(get_connection()) as connection:
        create_tables(connection)
    return database_path, get_connection


def test_cache_hit_miss_insertion_and_query_normalization(tmp_path, monkeypatch):
    database_path, get_connection = create_cache_database(tmp_path)
    monkeypatch.setattr(cache_module, "get_db_connection", get_connection)

    cache = DiscoveryCache(ttl_seconds=3600)
    normalized = normalize_cache_query("  ARCHITECTURE\n ")
    assert normalized == "architecture"

    assert cache.lookup(normalized, "wikidata", 20) == (None, False)

    result = InternetDiscoveryResult(
        provider="wikidata",
        providerItemId="Q1",
        kind="entity",
        title="Architecture",
        description="planning and design",
        sourceUrl="https://www.wikidata.org/wiki/Q1",
        attribution=None,
        license="CC0",
        licenseUrl="https://creativecommons.org/publicdomain/zero/1.0/",
    )
    cache.insert(normalized, "wikidata", [result])

    cached, valid = cache.lookup("architecture", "wikidata", 20)
    assert valid is True
    assert len(cached or []) == 1
    assert cached[0].title == "Architecture"
    assert cached[0].license == "CC0"
    assert database_path.is_file()


def test_service_cache_hit_and_miss(tmp_path, monkeypatch):
    database_path, get_connection = create_cache_database(tmp_path)
    monkeypatch.setattr(cache_module, "get_db_connection", get_connection)

    class CountingProvider:
        provider_name = "wikidata"

        def __init__(self):
            self.calls = 0

        def search(self, query, limit):
            self.calls += 1
            return [
                InternetDiscoveryResult(
                    provider="wikidata",
                    providerItemId="Q1",
                    kind="entity",
                    title="Architecture",
                    description="design",
                    sourceUrl="https://www.wikidata.org/wiki/Q1",
                )
            ]

    provider = CountingProvider()
    service = DiscoveryService(
        providers={"wikidata": provider},
        cache=DiscoveryCache(ttl_seconds=3600),
    )

    first = service.search(" Architecture ", limit=20, providers=["wikidata"])
    second = service.search("architecture", limit=20, providers=["wikidata"])

    assert len(first) == 1
    assert len(second) == 1
    assert provider.calls == 1


def test_expired_cache_refresh_and_provider_failure_stale(tmp_path, monkeypatch):
    database_path, get_connection = create_cache_database(tmp_path)
    monkeypatch.setattr(cache_module, "get_db_connection", get_connection)
    cache = DiscoveryCache(ttl_seconds=3600)
    normalized = normalize_cache_query("architecture")

    stale = InternetDiscoveryResult(
        provider="wikidata",
        providerItemId="Q1",
        kind="entity",
        title="Old Architecture",
        sourceUrl="https://www.wikidata.org/wiki/Q1",
    )
    cache.insert(normalized, "wikidata", [stale])

    with closing(get_connection()) as connection:
        connection.execute(
            """
            UPDATE discovery_cache_queries
            SET expires_at = ?
            WHERE normalized_query = ? AND provider = ?
            """,
            (int(time.time()) - 1, normalized, "wikidata"),
        )
        connection.commit()

    class FailingProvider:
        provider_name = "wikidata"

        def search(self, query, limit):
            raise DiscoveryProviderError("temporary failure")

    service = DiscoveryService(
        providers={"wikidata": FailingProvider()},
        cache=cache,
    )
    results = service.search("architecture", limit=20, providers=["wikidata"])

    assert len(results) == 1
    assert results[0].title == "Old Architecture"


def test_provider_failure_without_stale_cache(tmp_path, monkeypatch):
    database_path, get_connection = create_cache_database(tmp_path)
    monkeypatch.setattr(cache_module, "get_db_connection", get_connection)

    class FailingProvider:
        provider_name = "wikidata"

        def search(self, query, limit):
            raise DiscoveryProviderError("temporary failure")

    service = DiscoveryService(
        providers={"wikidata": FailingProvider()},
        cache=DiscoveryCache(ttl_seconds=3600),
    )
    assert service.search(
        "no-cache",
        limit=20,
        providers=["wikidata"],
    ) == []


def test_valid_empty_result_is_cached(tmp_path, monkeypatch):
    database_path, get_connection = create_cache_database(tmp_path)
    monkeypatch.setattr(cache_module, "get_db_connection", get_connection)

    class EmptyProvider:
        provider_name = "wikipedia"

        def __init__(self):
            self.calls = 0

        def search(self, query, limit):
            self.calls += 1
            return []

    provider = EmptyProvider()
    service = DiscoveryService(
        providers={"wikipedia": provider},
        cache=DiscoveryCache(ttl_seconds=3600),
    )

    assert service.search("zzzzz", limit=20, providers=["wikipedia"]) == []
    assert service.search("zzzzz", limit=20, providers=["wikipedia"]) == []
    assert provider.calls == 1


def test_cache_metadata_round_trip_limit_and_duplicate_prevention(tmp_path, monkeypatch):
    database_path, get_connection = create_cache_database(tmp_path)
    monkeypatch.setattr(cache_module, "get_db_connection", get_connection)
    cache = DiscoveryCache(ttl_seconds=3600)

    result = InternetDiscoveryResult(
        provider="wikimedia_commons",
        providerItemId="123",
        kind="image",
        title="Architecture",
        description="A public image",
        sourceUrl="https://commons.wikimedia.org/wiki/File:Architecture.jpg",
        imageUrl="https://upload.wikimedia.org/architecture.jpg",
        thumbnailUrl="https://thumb.wikimedia.org/architecture.jpg",
        attribution="Example Artist",
        license="CC BY-SA 4.0",
        licenseUrl="https://creativecommons.org/licenses/by-sa/4.0/",
    )
    cache.insert(
        "architecture",
        "commons",
        [result, result],
    )

    cached, valid = cache.lookup("architecture", "commons", 1)
    assert valid is True
    assert len(cached or []) == 1
    assert cached[0].sourceUrl == result.sourceUrl
    assert cached[0].imageUrl == result.imageUrl
    assert cached[0].thumbnailUrl == result.thumbnailUrl
    assert cached[0].attribution == result.attribution
    assert cached[0].license == result.license
    assert cached[0].licenseUrl == result.licenseUrl


def test_cache_cleanup_is_conservative(tmp_path, monkeypatch):
    database_path, get_connection = create_cache_database(tmp_path)
    monkeypatch.setattr(cache_module, "get_db_connection", get_connection)
    cache = DiscoveryCache(ttl_seconds=3600)
    cache.insert(
        "architecture",
        "wikipedia",
        [
            InternetDiscoveryResult(
                provider="wikipedia",
                providerItemId="42",
                kind="article",
                title="Architecture",
                sourceUrl="https://en.wikipedia.org/wiki/Architecture",
            )
        ],
    )

    assert cache.cleanup() == 0

    with closing(get_connection()) as connection:
        connection.execute(
            """
            UPDATE discovery_cache_queries
            SET expires_at = ?
            WHERE normalized_query = ? AND provider = ?
            """,
            (int(time.time()) - 8 * 24 * 60 * 60, "architecture", "wikipedia"),
        )
        connection.commit()

    assert cache.cleanup() == 1


def test_concurrent_cache_writes(tmp_path, monkeypatch):
    database_path, get_connection = create_cache_database(tmp_path)
    monkeypatch.setattr(cache_module, "get_db_connection", get_connection)
    cache = DiscoveryCache(ttl_seconds=3600)
    errors = []

    def write(index):
        try:
            cache.insert(
                "architecture",
                "wikipedia",
                [
                    InternetDiscoveryResult(
                        provider="wikipedia",
                        providerItemId=str(index),
                        kind="article",
                        title=f"Architecture {index}",
                        sourceUrl=f"https://en.wikipedia.org/wiki/Architecture_{index}",
                    )
                ],
            )
        except Exception as error:
            errors.append(error)

    threads = [
        threading.Thread(target=write, args=(index,))
        for index in range(4)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert errors == []
    cached, valid = cache.lookup("architecture", "wikipedia", 50)
    assert valid is True
    assert len(cached or []) == 1


def test_cache_does_not_touch_local_database_tables(tmp_path, monkeypatch):
    database_path, get_connection = create_cache_database(tmp_path)
    monkeypatch.setattr(cache_module, "get_db_connection", get_connection)
    cache = DiscoveryCache(ttl_seconds=3600)

    with closing(get_connection()) as connection:
        before_items = connection.execute("SELECT COUNT(*) FROM items").fetchone()[0]
        before_features = connection.execute(
            "SELECT COUNT(*) FROM visual_features"
        ).fetchone()[0]

    cache.insert(
        "architecture",
        "wikidata",
        [
            InternetDiscoveryResult(
                provider="wikidata",
                providerItemId="Q12271",
                kind="entity",
                title="Architecture",
                sourceUrl="https://www.wikidata.org/wiki/Q12271",
            )
        ],
    )

    with closing(get_connection()) as connection:
        assert connection.execute("SELECT COUNT(*) FROM items").fetchone()[0] == before_items
        assert connection.execute(
            "SELECT COUNT(*) FROM visual_features"
        ).fetchone()[0] == before_features


def test_cache_ttl_validation():
    assert DiscoveryCache(ttl_seconds=299).ttl_seconds == 86400
    assert DiscoveryCache(ttl_seconds=604801).ttl_seconds == 86400
    assert DiscoveryCache(ttl_seconds=300).ttl_seconds == 300
    assert DiscoveryCache(ttl_seconds=604800).ttl_seconds == 604800
