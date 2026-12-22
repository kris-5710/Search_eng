import sqlite3
import threading
from contextlib import closing

from fastapi.testclient import TestClient

import app.services.collection_service as collection_module
from app.db.schema import create_tables
from app.main import app


client = TestClient(app)


def create_collection_database(tmp_path):
    database_path = tmp_path / "lens.db"

    def get_connection():
        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        return connection

    with closing(get_connection()) as connection:
        create_tables(connection)
        connection.execute(
            """
            INSERT INTO items (
                id, title, category, source, source_url,
                image_src, width, height, alt, tags, palette
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "arch-brutalist-pavilion",
                "Monolith",
                "Architecture",
                "archjournal.example",
                "https://archjournal.example/monolith",
                "/demo/arch-brutalist-pavilion.jpg",
                864,
                1152,
                "Concrete pavilion",
                '["brutalist","concrete"]',
                '["#000000"]',
            ),
        )
        connection.execute(
            """
            INSERT INTO internet_bookmarks (
                provider, provider_item_id, kind, title,
                description, source_url, canonical_url
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "wikidata",
                "Q12271",
                "entity",
                "Architecture",
                "process of planning",
                "https://www.wikidata.org/wiki/Q12271",
                "https://www.wikidata.org/wiki/Q12271",
            ),
        )
        connection.commit()
    return get_connection


def test_create_list_patch_get_and_delete_collection(tmp_path, monkeypatch):
    get_connection = create_collection_database(tmp_path)
    monkeypatch.setattr(
        collection_module,
        "get_db_connection",
        get_connection,
    )

    created = client.post(
        "/api/v1/collections",
        json={
            "name": "  Architecture  ",
            "description": " Reference board ",
        },
    )
    assert created.status_code == 201
    created_data = created.json()
    assert created_data["name"] == "Architecture"
    assert created_data["ownerId"] == "default"
    assert created_data["itemCount"] == 0

    duplicate_name = client.post(
        "/api/v1/collections",
        json={"name": "Architecture"},
    )
    assert duplicate_name.status_code == 409

    patched = client.patch(
        f"/api/v1/collections/{created_data['id']}",
        json={
            "name": "Architecture Updated",
            "description": None,
        },
    )
    assert patched.status_code == 200
    assert patched.json()["name"] == "Architecture Updated"
    assert patched.json()["description"] is None

    listed = client.get("/api/v1/collections")
    assert listed.status_code == 200
    assert listed.json()["total"] == 1

    detail = client.get(
        f"/api/v1/collections/{created_data['id']}"
    )
    assert detail.status_code == 200
    assert detail.json()["items"] == []

    deleted = client.delete(
        f"/api/v1/collections/{created_data['id']}"
    )
    assert deleted.status_code == 204

    missing = client.get(
        f"/api/v1/collections/{created_data['id']}"
    )
    assert missing.status_code == 404


def test_collection_name_validation(tmp_path, monkeypatch):
    get_connection = create_collection_database(tmp_path)
    monkeypatch.setattr(
        collection_module,
        "get_db_connection",
        get_connection,
    )

    empty = client.post(
        "/api/v1/collections",
        json={"name": "   "},
    )
    assert empty.status_code == 400

    patch_missing = client.patch(
        "/api/v1/collections/999",
        json={},
    )
    assert patch_missing.status_code == 404


def test_local_and_internet_memberships(tmp_path, monkeypatch):
    get_connection = create_collection_database(tmp_path)
    monkeypatch.setattr(
        collection_module,
        "get_db_connection",
        get_connection,
    )

    created = client.post(
        "/api/v1/collections",
        json={"name": "Mixed"},
    ).json()
    collection_id = created["id"]

    local = client.post(
        f"/api/v1/collections/{collection_id}/items",
        json={
            "itemType": "local",
            "itemRef": "local:arch-brutalist-pavilion",
        },
    )
    assert local.status_code == 201
    local_data = local.json()
    assert local_data["itemRef"] == "local:arch-brutalist-pavilion"
    assert local_data["snapshot"]["title"] == "Monolith"
    assert local_data["snapshot"]["tags"] == [
        "brutalist",
        "concrete",
    ]

    duplicate = client.post(
        f"/api/v1/collections/{collection_id}/items",
        json={
            "itemType": "local",
            "itemRef": "local:arch-brutalist-pavilion",
        },
    )
    assert duplicate.status_code == 200
    assert duplicate.json()["membershipId"] == local_data["membershipId"]

    internet = client.post(
        f"/api/v1/collections/{collection_id}/items",
        json={
            "itemType": "internet",
            "itemRef": "internet:wikidata:Q12271",
            "snapshot": {
                "provider": "wikidata",
                "providerItemId": "Q12271",
                "kind": "entity",
                "title": "Architecture",
                "description": "process of planning",
                "sourceUrl": "https://www.wikidata.org/wiki/Q12271",
                "imageUrl": None,
                "thumbnailUrl": None,
                "attribution": "Example",
                "license": "CC0",
                "licenseUrl": "https://creativecommons.org/publicdomain/zero/1.0/",
            },
        },
    )
    assert internet.status_code == 201
    internet_data = internet.json()
    assert internet_data["itemRef"] == "internet:wikidata:Q12271"
    assert internet_data["snapshot"]["license"] == "CC0"

    listed = client.get(
        f"/api/v1/collections/{collection_id}/items"
    )
    assert listed.status_code == 200
    assert listed.json()["total"] == 2
    assert [
        item["position"]
        for item in listed.json()["items"]
    ] == [0, 1]


def test_local_item_validation_and_internet_identity_validation(
    tmp_path,
    monkeypatch,
):
    get_connection = create_collection_database(tmp_path)
    monkeypatch.setattr(
        collection_module,
        "get_db_connection",
        get_connection,
    )
    collection_id = client.post(
        "/api/v1/collections",
        json={"name": "Validation"},
    ).json()["id"]

    missing_local = client.post(
        f"/api/v1/collections/{collection_id}/items",
        json={
            "itemType": "local",
            "itemRef": "local:not-present",
        },
    )
    assert missing_local.status_code == 404

    unnamespaced = client.post(
        f"/api/v1/collections/{collection_id}/items",
        json={
            "itemType": "local",
            "itemRef": "arch-brutalist-pavilion",
        },
    )
    assert unnamespaced.status_code == 400

    mismatched = client.post(
        f"/api/v1/collections/{collection_id}/items",
        json={
            "itemType": "internet",
            "itemRef": "internet:wikidata:Q12271",
            "snapshot": {
                "provider": "wikipedia",
                "providerItemId": "Architecture",
                "kind": "article",
                "title": "Architecture",
                "sourceUrl": "https://en.wikipedia.org/wiki/Architecture",
            },
        },
    )
    assert mismatched.status_code == 400


def test_removal_and_delete_preserve_underlying_records(
    tmp_path,
    monkeypatch,
):
    get_connection = create_collection_database(tmp_path)
    monkeypatch.setattr(
        collection_module,
        "get_db_connection",
        get_connection,
    )
    collection_id = client.post(
        "/api/v1/collections",
        json={"name": "Preserve"},
    ).json()["id"]

    local = client.post(
        f"/api/v1/collections/{collection_id}/items",
        json={
            "itemType": "local",
            "itemRef": "local:arch-brutalist-pavilion",
        },
    ).json()
    internet = client.post(
        f"/api/v1/collections/{collection_id}/items",
        json={
            "itemType": "internet",
            "itemRef": "internet:wikidata:Q12271",
            "snapshot": {
                "provider": "wikidata",
                "providerItemId": "Q12271",
                "kind": "entity",
                "title": "Architecture",
                "sourceUrl": "https://www.wikidata.org/wiki/Q12271",
            },
        },
    ).json()

    removed = client.delete(
        f"/api/v1/collections/{collection_id}/items/{local['membershipId']}"
    )
    assert removed.status_code == 204

    missing = client.delete(
        f"/api/v1/collections/{collection_id}/items/{local['membershipId']}"
    )
    assert missing.status_code == 404

    deleted = client.delete(
        f"/api/v1/collections/{collection_id}"
    )
    assert deleted.status_code == 204

    with closing(get_connection()) as connection:
        assert connection.execute(
            "SELECT COUNT(*) FROM items"
        ).fetchone()[0] == 1
        assert connection.execute(
            "SELECT COUNT(*) FROM visual_features"
        ).fetchone()[0] == 0
        assert connection.execute(
            "SELECT COUNT(*) FROM internet_bookmarks"
        ).fetchone()[0] == 1
        assert connection.execute(
            "SELECT COUNT(*) FROM collection_items"
        ).fetchone()[0] == 0


def test_complete_http_lifecycle(tmp_path, monkeypatch):
    get_connection = create_collection_database(tmp_path)
    monkeypatch.setattr(
        collection_module,
        "get_db_connection",
        get_connection,
    )

    created = client.post(
        "/api/v1/collections",
        json={"name": "Lifecycle", "description": "Full flow"},
    )
    assert created.status_code == 201
    collection_id = created.json()["id"]

    membership = client.post(
        f"/api/v1/collections/{collection_id}/items",
        json={
            "itemType": "local",
            "itemRef": "local:arch-brutalist-pavilion",
        },
    )
    assert membership.status_code == 201
    membership_id = membership.json()["membershipId"]

    detail = client.get(
        f"/api/v1/collections/{collection_id}"
    )
    assert detail.status_code == 200
    assert detail.json()["itemCount"] == 1
    assert len(detail.json()["items"]) == 1

    items = client.get(
        f"/api/v1/collections/{collection_id}/items"
    )
    assert items.status_code == 200
    assert items.json()["total"] == 1

    removed = client.delete(
        f"/api/v1/collections/{collection_id}/items/{membership_id}"
    )
    assert removed.status_code == 204

    empty_detail = client.get(
        f"/api/v1/collections/{collection_id}"
    )
    assert empty_detail.status_code == 200
    assert empty_detail.json()["itemCount"] == 0
    assert empty_detail.json()["items"] == []

    deleted = client.delete(
        f"/api/v1/collections/{collection_id}"
    )
    assert deleted.status_code == 204
    assert client.get(
        f"/api/v1/collections/{collection_id}"
    ).status_code == 404


def test_concurrent_duplicate_local_membership(tmp_path, monkeypatch):
    get_connection = create_collection_database(tmp_path)
    monkeypatch.setattr(
        collection_module,
        "get_db_connection",
        get_connection,
    )
    collection_id = client.post(
        "/api/v1/collections",
        json={"name": "Concurrent Local"},
    ).json()["id"]
    statuses = []
    ids = []

    def add_item():
        response = client.post(
            f"/api/v1/collections/{collection_id}/items",
            json={
                "itemType": "local",
                "itemRef": "local:arch-brutalist-pavilion",
            },
        )
        statuses.append(response.status_code)
        if response.status_code in {200, 201}:
            ids.append(response.json()["membershipId"])

    threads = [
        threading.Thread(target=add_item)
        for _ in range(6)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert 201 in statuses
    assert all(status in {200, 201} for status in statuses)
    assert len(set(ids)) == 1

    listed = client.get(
        f"/api/v1/collections/{collection_id}/items"
    )
    assert listed.status_code == 200
    assert listed.json()["total"] == 1


def test_concurrent_duplicate_internet_membership(tmp_path, monkeypatch):
    get_connection = create_collection_database(tmp_path)
    monkeypatch.setattr(
        collection_module,
        "get_db_connection",
        get_connection,
    )
    collection_id = client.post(
        "/api/v1/collections",
        json={"name": "Concurrent Internet"},
    ).json()["id"]
    payload = {
        "itemType": "internet",
        "itemRef": "internet:wikidata:Q12271",
        "snapshot": {
            "provider": "wikidata",
            "providerItemId": "Q12271",
            "kind": "entity",
            "title": "Architecture",
            "description": "process of planning",
            "sourceUrl": "https://www.wikidata.org/wiki/Q12271",
            "attribution": "Example",
            "license": "CC0",
            "licenseUrl": "https://creativecommons.org/publicdomain/zero/1.0/",
        },
    }
    statuses = []
    ids = []

    def add_item():
        response = client.post(
            f"/api/v1/collections/{collection_id}/items",
            json=payload,
        )
        statuses.append(response.status_code)
        if response.status_code in {200, 201}:
            ids.append(response.json()["membershipId"])

    threads = [
        threading.Thread(target=add_item)
        for _ in range(6)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert 201 in statuses
    assert all(status in {200, 201} for status in statuses)
    assert len(set(ids)) == 1

    listed = client.get(
        f"/api/v1/collections/{collection_id}/items"
    )
    assert listed.json()["total"] == 1


def test_concurrent_collection_name_creation(tmp_path, monkeypatch):
    get_connection = create_collection_database(tmp_path)
    monkeypatch.setattr(
        collection_module,
        "get_db_connection",
        get_connection,
    )
    statuses = []

    def create_collection():
        response = client.post(
            "/api/v1/collections",
            json={"name": "Concurrent Name"},
        )
        statuses.append(response.status_code)

    threads = [
        threading.Thread(target=create_collection)
        for _ in range(6)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert 201 in statuses
    assert all(status in {201, 409} for status in statuses)

    listed = client.get("/api/v1/collections")
    matching = [
        item
        for item in listed.json()["items"]
        if item["name"] == "Concurrent Name"
    ]
    assert len(matching) == 1


def test_internet_snapshot_survives_bookmark_and_cache_removal(
    tmp_path,
    monkeypatch,
):
    get_connection = create_collection_database(tmp_path)
    monkeypatch.setattr(
        collection_module,
        "get_db_connection",
        get_connection,
    )
    collection_id = client.post(
        "/api/v1/collections",
        json={"name": "Snapshot Integrity"},
    ).json()["id"]
    membership = client.post(
        f"/api/v1/collections/{collection_id}/items",
        json={
            "itemType": "internet",
            "itemRef": "internet:wikidata:Q12271",
            "snapshot": {
                "provider": "wikidata",
                "providerItemId": "Q12271",
                "kind": "entity",
                "title": "Architecture",
                "description": "process of planning",
                "sourceUrl": "https://www.wikidata.org/wiki/Q12271",
                "imageUrl": "https://upload.wikimedia.org/architecture.jpg",
                "thumbnailUrl": "https://thumb.wikimedia.org/architecture.jpg",
                "attribution": "Example Photographer",
                "license": "CC BY-SA 4.0",
                "licenseUrl": "https://creativecommons.org/licenses/by-sa/4.0/",
            },
        },
    )
    assert membership.status_code == 201

    with closing(get_connection()) as connection:
        connection.execute(
            "DELETE FROM internet_bookmarks"
        )
        connection.execute(
            "DELETE FROM discovery_cache_items"
        )
        connection.execute(
            "DELETE FROM discovery_cache_queries"
        )
        connection.commit()

    detail = client.get(
        f"/api/v1/collections/{collection_id}/items"
    )
    assert detail.status_code == 200
    snapshot = detail.json()["items"][0]["snapshot"]
    assert snapshot["sourceUrl"] == "https://www.wikidata.org/wiki/Q12271"
    assert snapshot["attribution"] == "Example Photographer"
    assert snapshot["license"] == "CC BY-SA 4.0"
    assert snapshot["licenseUrl"].endswith("/4.0/")
    assert snapshot["provider"] == "wikidata"
    assert snapshot["providerItemId"] == "Q12271"


def test_local_and_internet_snapshot_metadata(tmp_path, monkeypatch):
    get_connection = create_collection_database(tmp_path)
    monkeypatch.setattr(
        collection_module,
        "get_db_connection",
        get_connection,
    )
    collection_id = client.post(
        "/api/v1/collections",
        json={"name": "Snapshots"},
    ).json()["id"]

    local = client.post(
        f"/api/v1/collections/{collection_id}/items",
        json={
            "itemType": "local",
            "itemRef": "local:arch-brutalist-pavilion",
        },
    )
    assert local.status_code == 201
    local_snapshot = local.json()["snapshot"]
    assert local_snapshot["title"] == "Monolith"
    assert local_snapshot["category"] == "Architecture"
    assert local_snapshot["sourceUrl"].endswith("/monolith")
    assert local_snapshot["width"] == 864
    assert local_snapshot["height"] == 1152
    assert local_snapshot["tags"] == ["brutalist", "concrete"]
    assert local_snapshot["palette"] == ["#000000"]

    internet = client.post(
        f"/api/v1/collections/{collection_id}/items",
        json={
            "itemType": "internet",
            "itemRef": "internet:wikidata:Q12271",
            "snapshot": {
                "provider": "wikidata",
                "providerItemId": "Q12271",
                "kind": "entity",
                "title": "Architecture",
                "description": "process",
                "sourceUrl": "https://www.wikidata.org/wiki/Q12271",
                "attribution": "Example",
                "license": "CC0",
                "licenseUrl": "https://creativecommons.org/publicdomain/zero/1.0/",
            },
        },
    )
    assert internet.status_code == 201
    internet_snapshot = internet.json()["snapshot"]
    assert internet_snapshot["attribution"] == "Example"
    assert internet_snapshot["license"] == "CC0"


def test_edge_validation_cases(tmp_path, monkeypatch):
    get_connection = create_collection_database(tmp_path)
    monkeypatch.setattr(
        collection_module,
        "get_db_connection",
        get_connection,
    )

    assert client.post(
        "/api/v1/collections",
        json={"name": ""},
    ).status_code == 400
    assert client.post(
        "/api/v1/collections",
        json={"name": "   "},
    ).status_code == 400

    collection_id = client.post(
        "/api/v1/collections",
        json={"name": "Edge"},
    ).json()["id"]

    invalid_type = client.post(
        f"/api/v1/collections/{collection_id}/items",
        json={"itemType": "unknown", "itemRef": "unknown:1"},
    )
    assert invalid_type.status_code == 400

    malformed_local = client.post(
        f"/api/v1/collections/{collection_id}/items",
        json={"itemType": "local", "itemRef": "local:"},
    )
    assert malformed_local.status_code == 400

    malformed_internet = client.post(
        f"/api/v1/collections/{collection_id}/items",
        json={
            "itemType": "internet",
            "itemRef": "internet:wikidata",
            "snapshot": {
                "provider": "wikidata",
                "providerItemId": "Q1",
                "title": "Architecture",
                "sourceUrl": "https://www.wikidata.org/wiki/Q1",
            },
        },
    )
    assert malformed_internet.status_code == 400

    unsupported_provider = client.post(
        f"/api/v1/collections/{collection_id}/items",
        json={
            "itemType": "internet",
            "itemRef": "internet:google:123",
            "snapshot": {
                "provider": "google",
                "providerItemId": "123",
                "title": "Google Result",
                "sourceUrl": "https://example.org/123",
            },
        },
    )
    assert unsupported_provider.status_code == 400

    missing_collection = client.get(
        "/api/v1/collections/999/items"
    )
    assert missing_collection.status_code == 404

    missing_membership = client.delete(
        f"/api/v1/collections/{collection_id}/items/999"
    )
    assert missing_membership.status_code == 404


def test_deterministic_collection_and_membership_ordering(
    tmp_path,
    monkeypatch,
):
    get_connection = create_collection_database(tmp_path)
    monkeypatch.setattr(
        collection_module,
        "get_db_connection",
        get_connection,
    )

    first = client.post(
        "/api/v1/collections",
        json={"name": "Second"},
    ).json()
    second = client.post(
        "/api/v1/collections",
        json={"name": "First"},
    ).json()

    with closing(get_connection()) as connection:
        connection.execute(
            """
            UPDATE collections
            SET updated_at = '2026-12-23 00:00:00'
            """
        )
        connection.commit()

    listed = client.get("/api/v1/collections").json()["items"]
    ids = [item["id"] for item in listed]
    assert ids == sorted([first["id"], second["id"]])
