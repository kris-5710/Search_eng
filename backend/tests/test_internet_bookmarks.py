import sqlite3
import threading
from contextlib import closing

import pytest
from fastapi.testclient import TestClient

import app.services.internet_bookmark_service as bookmark_module
from app.db.schema import create_tables
from app.main import app


client = TestClient(app)


def create_bookmark_database(tmp_path):
    database_path = tmp_path / "lens.db"

    def get_connection():
        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        return connection

    with closing(get_connection()) as connection:
        create_tables(connection)
    return get_connection


def bookmark_payload(
    provider="wikimedia_commons",
    provider_item_id="123",
    source_url="https://commons.wikimedia.org/wiki/File:Architecture.jpg",
    title="Architecture",
):
    return {
        "provider": provider,
        "providerItemId": provider_item_id,
        "kind": "image" if provider == "wikimedia_commons" else "article",
        "title": title,
        "description": "A public discovery",
        "sourceUrl": source_url,
        "imageUrl": (
            "https://upload.wikimedia.org/architecture.jpg"
            if provider == "wikimedia_commons"
            else None
        ),
        "thumbnailUrl": (
            "https://thumb.wikimedia.org/architecture.jpg"
            if provider == "wikimedia_commons"
            else None
        ),
        "attribution": "Example Artist",
        "license": "CC BY-SA 4.0",
        "licenseUrl": "https://creativecommons.org/licenses/by-sa/4.0/",
    }


@pytest.mark.parametrize(
    ("provider", "provider_item_id"),
    [
        ("wikimedia_commons", "commons-123"),
        ("wikipedia", "42"),
        ("wikidata", "Q12271"),
    ],
)
def test_save_and_lookup_all_providers(
    tmp_path,
    monkeypatch,
    provider,
    provider_item_id,
):
    get_connection = create_bookmark_database(tmp_path)
    monkeypatch.setattr(bookmark_module, "get_db_connection", get_connection)

    payload = bookmark_payload(provider, provider_item_id)
    response = client.post("/api/v1/bookmarks/internet", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert data["provider"] == provider
    assert data["providerItemId"] == provider_item_id

    lookup = client.get(
        f"/api/v1/bookmarks/internet/{provider}/{provider_item_id}"
    )
    assert lookup.status_code == 200
    assert lookup.json()["sourceUrl"] == payload["sourceUrl"]


def test_repeated_save_returns_existing_bookmark(tmp_path, monkeypatch):
    get_connection = create_bookmark_database(tmp_path)
    monkeypatch.setattr(bookmark_module, "get_db_connection", get_connection)
    payload = bookmark_payload()

    first = client.post("/api/v1/bookmarks/internet", json=payload)
    second = client.post("/api/v1/bookmarks/internet", json=payload)

    assert first.status_code == 201
    assert second.status_code == 200
    assert first.json()["providerItemId"] == second.json()["providerItemId"]

    listed = client.get("/api/v1/bookmarks/internet")
    assert listed.status_code == 200
    assert listed.json()["total"] == 1


def test_canonical_url_conflict_returns_409(tmp_path, monkeypatch):
    get_connection = create_bookmark_database(tmp_path)
    monkeypatch.setattr(bookmark_module, "get_db_connection", get_connection)

    first = bookmark_payload(
        provider_item_id="one",
        source_url="https://commons.wikimedia.org/wiki/File:Architecture.jpg?x=1#old",
    )
    conflict = bookmark_payload(
        provider_item_id="two",
        source_url="https://commons.wikimedia.org/wiki/File:Architecture.jpg?x=1",
    )

    assert client.post(
        "/api/v1/bookmarks/internet",
        json=first,
    ).status_code == 201
    response = client.post(
        "/api/v1/bookmarks/internet",
        json=conflict,
    )
    assert response.status_code == 409


def test_canonical_url_preserves_case_sensitive_paths(tmp_path, monkeypatch):
    get_connection = create_bookmark_database(tmp_path)
    monkeypatch.setattr(bookmark_module, "get_db_connection", get_connection)

    first = bookmark_payload(
        provider_item_id="lower",
        source_url="https://example.org/Architecture/Room",
    )
    second = bookmark_payload(
        provider_item_id="upper",
        source_url="https://example.org/architecture/Room",
    )
    first["provider"] = "wikidata"
    second["provider"] = "wikidata"

    assert client.post(
        "/api/v1/bookmarks/internet",
        json=first,
    ).status_code == 201
    assert client.post(
        "/api/v1/bookmarks/internet",
        json=second,
    ).status_code == 201


def test_delete_missing_and_existing(tmp_path, monkeypatch):
    get_connection = create_bookmark_database(tmp_path)
    monkeypatch.setattr(bookmark_module, "get_db_connection", get_connection)

    payload = bookmark_payload(
        provider="wikipedia",
        provider_item_id="42",
        source_url="https://en.wikipedia.org/wiki/Architecture",
    )
    assert client.post(
        "/api/v1/bookmarks/internet",
        json=payload,
    ).status_code == 201

    deleted = client.delete(
        "/api/v1/bookmarks/internet/wikipedia/42"
    )
    assert deleted.status_code == 204

    missing = client.delete(
        "/api/v1/bookmarks/internet/wikipedia/42"
    )
    assert missing.status_code == 404

    lookup = client.get(
        "/api/v1/bookmarks/internet/wikipedia/42"
    )
    assert lookup.status_code == 404


def test_missing_metadata_round_trip(tmp_path, monkeypatch):
    get_connection = create_bookmark_database(tmp_path)
    monkeypatch.setattr(bookmark_module, "get_db_connection", get_connection)

    payload = bookmark_payload(
        provider="wikidata",
        provider_item_id="Q12271",
        source_url="https://www.wikidata.org/wiki/Q12271",
    )
    payload.update(
        {
            "description": None,
            "imageUrl": None,
            "thumbnailUrl": None,
            "attribution": None,
            "license": None,
            "licenseUrl": None,
        }
    )

    response = client.post(
        "/api/v1/bookmarks/internet",
        json=payload,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["description"] is None
    assert data["imageUrl"] is None
    assert data["thumbnailUrl"] is None
    assert data["attribution"] is None
    assert data["license"] is None
    assert data["licenseUrl"] is None


def test_metadata_round_trip(tmp_path, monkeypatch):
    get_connection = create_bookmark_database(tmp_path)
    monkeypatch.setattr(bookmark_module, "get_db_connection", get_connection)

    payload = bookmark_payload(
        provider="wikimedia_commons",
        provider_item_id="123",
        source_url="https://commons.wikimedia.org/wiki/File:Architecture.jpg",
    )
    response = client.post(
        "/api/v1/bookmarks/internet",
        json=payload,
    )

    assert response.status_code == 201
    data = response.json()
    assert data["attribution"] == "Example Artist"
    assert data["license"] == "CC BY-SA 4.0"
    assert data["licenseUrl"].endswith("/4.0/")
    assert data["sourceUrl"] == payload["sourceUrl"]


def test_deterministic_ordering(tmp_path, monkeypatch):
    get_connection = create_bookmark_database(tmp_path)
    monkeypatch.setattr(bookmark_module, "get_db_connection", get_connection)

    payloads = [
        bookmark_payload("wikidata", "Q2", "https://example.org/Q2"),
        bookmark_payload("wikimedia_commons", "commons-b", "https://example.org/b"),
        bookmark_payload("wikipedia", "a", "https://example.org/a"),
        bookmark_payload("wikidata", "Q1", "https://example.org/Q1"),
    ]
    for payload in payloads:
        assert client.post(
            "/api/v1/bookmarks/internet",
            json=payload,
        ).status_code == 201

    with closing(get_connection()) as connection:
        connection.execute(
            """
            UPDATE internet_bookmarks
            SET created_at = '2026-12-23 00:00:00'
            """
        )
        connection.commit()

    listed = client.get(
        "/api/v1/bookmarks/internet",
        params={"limit": 20},
    )
    assert listed.status_code == 200
    identities = [
        (item["provider"], item["providerItemId"])
        for item in listed.json()["items"]
    ]
    assert identities == sorted(
        identities,
        key=lambda identity: (
            identity[0],
            identity[1],
        ),
    )


def test_invalid_provider_and_source_url(tmp_path, monkeypatch):
    get_connection = create_bookmark_database(tmp_path)
    monkeypatch.setattr(bookmark_module, "get_db_connection", get_connection)

    invalid_provider = bookmark_payload(
        provider="google",
        provider_item_id="1",
    )
    provider_response = client.post(
        "/api/v1/bookmarks/internet",
        json=invalid_provider,
    )
    assert provider_response.status_code == 400

    invalid_url = bookmark_payload(
        provider="wikipedia",
        provider_item_id="2",
        source_url="javascript:alert(1)",
    )
    url_response = client.post(
        "/api/v1/bookmarks/internet",
        json=invalid_url,
    )
    assert url_response.status_code == 400


def test_cache_independence_and_local_record_preservation(tmp_path, monkeypatch):
    get_connection = create_bookmark_database(tmp_path)
    monkeypatch.setattr(bookmark_module, "get_db_connection", get_connection)

    with closing(get_connection()) as connection:
        connection.execute(
            """
            INSERT INTO items (
                id, title, category, source, source_url,
                image_src, width, height, alt
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "local-item",
                "Local",
                "Art",
                "Local",
                "https://example.org/local",
                "/demo/local.jpg",
                100,
                100,
                "Local item",
            ),
        )
        connection.execute(
            """
            INSERT INTO visual_features (
                item_id, image_src, image_checksum,
                feature_version, vector_json, vector_dimension
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                "local-item",
                "/demo/local.jpg",
                "checksum",
                "version",
                "[1]",
                1,
            ),
        )
        connection.commit()

    payload = bookmark_payload(
        provider="wikidata",
        provider_item_id="Q12271",
        source_url="https://www.wikidata.org/wiki/Q12271",
    )
    assert client.post(
        "/api/v1/bookmarks/internet",
        json=payload,
    ).status_code == 201

    with closing(get_connection()) as connection:
        assert connection.execute(
            "SELECT COUNT(*) FROM items"
        ).fetchone()[0] == 1
        assert connection.execute(
            "SELECT COUNT(*) FROM visual_features"
        ).fetchone()[0] == 1
        assert connection.execute(
            "SELECT COUNT(*) FROM discovery_cache_queries"
        ).fetchone()[0] == 0


def test_repeated_concurrent_saves(tmp_path, monkeypatch):
    get_connection = create_bookmark_database(tmp_path)
    monkeypatch.setattr(bookmark_module, "get_db_connection", get_connection)
    payload = bookmark_payload(
        provider="wikipedia",
        provider_item_id="42",
        source_url="https://en.wikipedia.org/wiki/Architecture",
    )
    statuses = []

    def save():
        statuses.append(
            client.post(
                "/api/v1/bookmarks/internet",
                json=payload,
            ).status_code
        )

    threads = [
        threading.Thread(target=save)
        for _ in range(6)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert 201 in statuses
    assert all(status in {200, 201} for status in statuses), statuses

    listed = client.get("/api/v1/bookmarks/internet")
    assert listed.json()["total"] == 1
