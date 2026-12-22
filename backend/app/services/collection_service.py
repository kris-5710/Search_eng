import json
import sqlite3
from contextlib import closing
from urllib.parse import urldefrag, urlsplit, urlunsplit

from app.db.database import get_db_connection
from app.schemas.collection import (
    CollectionDetailResponse,
    CollectionItemResponse,
    CollectionResponse,
)
from app.schemas.discovery import InternetDiscoveryResult


DEFAULT_OWNER_ID = "default"
VALID_PROVIDERS = {"wikimedia_commons", "wikipedia", "wikidata"}
UNSET = object()


class CollectionNotFound(Exception):
    pass


class CollectionItemNotFound(Exception):
    pass


class CollectionValidationError(Exception):
    pass


class CollectionNameConflict(Exception):
    pass


def _clean_name(name: str) -> str:
    if not isinstance(name, str):
        raise CollectionValidationError("Collection name is required")
    cleaned = " ".join(name.split())
    if not cleaned:
        raise CollectionValidationError("Collection name cannot be empty")
    if len(cleaned) > 200:
        raise CollectionValidationError(
            "Collection name cannot exceed 200 characters"
        )
    return cleaned


def _canonical_url(source_url: str) -> str:
    if not isinstance(source_url, str):
        raise CollectionValidationError("sourceUrl must be a string")
    source_url = source_url.strip()
    if not source_url:
        raise CollectionValidationError("sourceUrl is required")
    url = urldefrag(source_url)[0]
    parts = urlsplit(url)
    if parts.scheme.lower() not in {"http", "https"} or not parts.netloc:
        raise CollectionValidationError(
            "sourceUrl must be an HTTP or HTTPS URL"
        )
    return urlunsplit(
        (
            parts.scheme.lower(),
            parts.netloc.lower(),
            parts.path,
            parts.query,
            "",
        )
    )


def _collection_row(row) -> CollectionResponse:
    return CollectionResponse(
        id=row["id"],
        name=row["name"],
        description=row["description"],
        ownerId=row["owner_id"],
        itemCount=row["item_count"],
        createdAt=row["created_at"],
        updatedAt=row["updated_at"],
    )


def list_collections() -> tuple[list[CollectionResponse], int]:
    with closing(get_db_connection()) as connection:
        rows = connection.execute(
            """
            SELECT collections.*,
                COUNT(collection_items.id) AS item_count
            FROM collections
            LEFT JOIN collection_items
                ON collection_items.collection_id = collections.id
            WHERE collections.owner_id = ?
            GROUP BY collections.id
            ORDER BY collections.updated_at DESC,
                collections.id ASC
            """,
            (DEFAULT_OWNER_ID,),
        ).fetchall()
    return [_collection_row(row) for row in rows], len(rows)


def create_collection(
    name: str,
    description: str | None,
) -> CollectionResponse:
    cleaned_name = _clean_name(name)
    cleaned_description = (
        " ".join(description.split())
        if isinstance(description, str) and description.strip()
        else None
    )

    with closing(get_db_connection()) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        try:
            with connection:
                cursor = connection.execute(
                    """
                    INSERT INTO collections (
                        name, description, owner_id
                    )
                    VALUES (?, ?, ?)
                    """,
                    (
                        cleaned_name,
                        cleaned_description,
                        DEFAULT_OWNER_ID,
                    ),
                )
                collection_id = cursor.lastrowid
        except sqlite3.IntegrityError as error:
            raise CollectionNameConflict(
                "A collection with this name already exists"
            ) from error

        row = connection.execute(
            """
            SELECT collections.*,
                COUNT(collection_items.id) AS item_count
            FROM collections
            LEFT JOIN collection_items
                ON collection_items.collection_id = collections.id
            WHERE collections.owner_id = ? AND collections.id = ?
            GROUP BY collections.id
            """,
            (DEFAULT_OWNER_ID, collection_id),
        ).fetchone()
    return _collection_row(row)


def update_collection(
    collection_id: int,
    name: str | None,
    description: object = UNSET,
) -> CollectionResponse:
    with closing(get_db_connection()) as connection:
        existing = connection.execute(
            """
            SELECT id
            FROM collections
            WHERE id = ? AND owner_id = ?
            """,
            (collection_id, DEFAULT_OWNER_ID),
        ).fetchone()
        if existing is None:
            raise CollectionNotFound("Collection not found")

        updates = []
        parameters = []
        if name is not None:
            updates.append("name = ?")
            parameters.append(_clean_name(name))
        if description is not UNSET:
            if isinstance(description, str):
                cleaned_description = (
                    " ".join(description.split())
                    if description.strip()
                    else None
                )
            else:
                cleaned_description = None
            updates.append("description = ?")
            parameters.append(cleaned_description)

        if not updates:
            raise CollectionValidationError(
                "At least one collection field is required"
            )

        updates.append("updated_at = CURRENT_TIMESTAMP")
        parameters.extend([collection_id, DEFAULT_OWNER_ID])

        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        try:
            with connection:
                connection.execute(
                    f"""
                    UPDATE collections
                    SET {", ".join(updates)}
                    WHERE id = ? AND owner_id = ?
                    """,
                    parameters,
                )
        except sqlite3.IntegrityError as error:
            raise CollectionNameConflict(
                "A collection with this name already exists"
            ) from error

        row = connection.execute(
            """
            SELECT collections.*,
                COUNT(collection_items.id) AS item_count
            FROM collections
            LEFT JOIN collection_items
                ON collection_items.collection_id = collections.id
            WHERE collections.owner_id = ? AND collections.id = ?
            GROUP BY collections.id
            """,
            (DEFAULT_OWNER_ID, collection_id),
        ).fetchone()
    return _collection_row(row)


def delete_collection(collection_id: int) -> None:
    with closing(get_db_connection()) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        with connection:
            cursor = connection.execute(
                """
                DELETE FROM collections
                WHERE id = ? AND owner_id = ?
                """,
                (collection_id, DEFAULT_OWNER_ID),
            )
    if cursor.rowcount == 0:
        raise CollectionNotFound("Collection not found")


def get_collection(collection_id: int) -> CollectionDetailResponse:
    with closing(get_db_connection()) as connection:
        row = connection.execute(
            """
            SELECT collections.*,
                COUNT(collection_items.id) AS item_count
            FROM collections
            LEFT JOIN collection_items
                ON collection_items.collection_id = collections.id
            WHERE collections.owner_id = ? AND collections.id = ?
            GROUP BY collections.id
            """,
            (DEFAULT_OWNER_ID, collection_id),
        ).fetchone()
        if row is None:
            raise CollectionNotFound("Collection not found")

        item_rows = connection.execute(
            """
            SELECT *
            FROM collection_items
            WHERE collection_id = ? AND owner_id = ?
            ORDER BY position ASC, id ASC
            """,
            (collection_id, DEFAULT_OWNER_ID),
        ).fetchall()

    collection = _collection_row(row)
    items = [_item_row_to_response(item) for item in item_rows]
    return CollectionDetailResponse(
        **collection.model_dump(),
        items=items,
    )


def _item_row_to_response(row) -> CollectionItemResponse:
    snapshot = json.loads(row["snapshot_json"])
    if not isinstance(snapshot, dict):
        snapshot = {}
    return CollectionItemResponse(
        membershipId=row["id"],
        collectionId=row["collection_id"],
        ownerId=row["owner_id"],
        itemType=row["item_type"],
        itemRef=row["item_ref"],
        position=row["position"],
        snapshot=snapshot,
        createdAt=row["created_at"],
    )


def list_collection_items(
    collection_id: int,
) -> tuple[list[CollectionItemResponse], int]:
    with closing(get_db_connection()) as connection:
        exists = connection.execute(
            """
            SELECT id
            FROM collections
            WHERE id = ? AND owner_id = ?
            """,
            (collection_id, DEFAULT_OWNER_ID),
        ).fetchone()
        if exists is None:
            raise CollectionNotFound("Collection not found")

        rows = connection.execute(
            """
            SELECT *
            FROM collection_items
            WHERE collection_id = ? AND owner_id = ?
            ORDER BY position ASC, id ASC
            """,
            (collection_id, DEFAULT_OWNER_ID),
        ).fetchall()
    items = [_item_row_to_response(row) for row in rows]
    return items, len(items)


def _generate_local_snapshot(item_id: str) -> dict:
    with closing(get_db_connection()) as connection:
        row = connection.execute(
            """
            SELECT *
            FROM items
            WHERE id = ?
            """,
            (item_id,),
        ).fetchone()
    if row is None:
        raise CollectionItemNotFound("Local item not found")

    return {
        "provider": None,
        "providerItemId": None,
        "kind": "local",
        "title": row["title"],
        "description": row["alt"],
        "sourceUrl": row["source_url"],
        "imageUrl": row["image_src"],
        "thumbnailUrl": row["image_src"],
        "attribution": row["source"],
        "license": None,
        "licenseUrl": None,
        "category": row["category"],
        "imageSrc": row["image_src"],
        "width": row["width"],
        "height": row["height"],
        "alt": row["alt"],
        "tags": json.loads(row["tags"]),
        "palette": json.loads(row["palette"]),
    }


def _validate_internet_snapshot(
    item_ref: str,
    snapshot: InternetDiscoveryResult | None,
) -> dict:
    if snapshot is None:
        raise CollectionValidationError(
            "Internet items require a snapshot"
        )
    prefix = "internet:"
    if not item_ref.startswith(prefix):
        raise CollectionValidationError(
            "Internet item_ref must use the internet: namespace"
        )
    remainder = item_ref.removeprefix(prefix)
    parts = remainder.split(":", 1)
    if len(parts) != 2:
        raise CollectionValidationError(
            "Invalid internet item_ref"
        )
    provider, provider_item_id = parts
    if provider not in VALID_PROVIDERS:
        raise CollectionValidationError(
            "Unsupported discovery provider"
        )
    if not provider_item_id:
        raise CollectionValidationError(
            "providerItemId is required"
        )
    if snapshot.provider != provider:
        raise CollectionValidationError(
            "Snapshot provider does not match item_ref"
        )
    if snapshot.providerItemId != provider_item_id:
        raise CollectionValidationError(
            "Snapshot providerItemId does not match item_ref"
        )
    _canonical_url(snapshot.sourceUrl)
    return snapshot.model_dump(by_alias=True)


def add_collection_item(
    collection_id: int,
    item_type: str,
    item_ref: str,
    snapshot: InternetDiscoveryResult | None,
) -> tuple[CollectionItemResponse, bool]:
    if item_type not in {"local", "internet"}:
        raise CollectionValidationError(
            "itemType must be local or internet"
        )
    if not isinstance(item_ref, str) or not item_ref.strip():
        raise CollectionValidationError("itemRef is required")

    if item_type == "local":
        if not item_ref.startswith("local:"):
            raise CollectionValidationError(
                "Local itemRef must use the local: namespace"
            )
        local_id = item_ref.removeprefix("local:")
        if not local_id:
            raise CollectionValidationError(
                "Local item id is required"
            )
        snapshot_data = _generate_local_snapshot(local_id)
    else:
        snapshot_data = _validate_internet_snapshot(
            item_ref,
            snapshot,
        )

    with closing(get_db_connection()) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        existing_collection = connection.execute(
            """
            SELECT id
            FROM collections
            WHERE id = ? AND owner_id = ?
            """,
            (collection_id, DEFAULT_OWNER_ID),
        ).fetchone()
        if existing_collection is None:
            raise CollectionNotFound("Collection not found")

        existing = connection.execute(
            """
            SELECT *
            FROM collection_items
            WHERE collection_id = ? AND owner_id = ?
                AND item_type = ? AND item_ref = ?
            """,
            (
                collection_id,
                DEFAULT_OWNER_ID,
                item_type,
                item_ref,
            ),
        ).fetchone()
        if existing is not None:
            return _item_row_to_response(existing), False

        next_position = connection.execute(
            """
            SELECT COALESCE(MAX(position), -1) + 1
            FROM collection_items
            WHERE collection_id = ? AND owner_id = ?
            """,
            (collection_id, DEFAULT_OWNER_ID),
        ).fetchone()[0]

        try:
            with connection:
                cursor = connection.execute(
                    """
                    INSERT INTO collection_items (
                        collection_id, owner_id, item_type,
                        item_ref, position, snapshot_json
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        collection_id,
                        DEFAULT_OWNER_ID,
                        item_type,
                        item_ref,
                        next_position,
                        json.dumps(
                            snapshot_data,
                            separators=(",", ":"),
                        ),
                    ),
                )
                membership_id = cursor.lastrowid
        except sqlite3.IntegrityError as error:
            existing = connection.execute(
                """
                SELECT *
                FROM collection_items
                WHERE collection_id = ? AND owner_id = ?
                    AND item_type = ? AND item_ref = ?
                """,
                (
                    collection_id,
                    DEFAULT_OWNER_ID,
                    item_type,
                    item_ref,
                ),
            ).fetchone()
            if existing is not None:
                return _item_row_to_response(existing), False
            raise CollectionValidationError(
                "Could not add collection item"
            ) from error

        row = connection.execute(
            """
            SELECT *
            FROM collection_items
            WHERE id = ? AND owner_id = ?
            """,
            (membership_id, DEFAULT_OWNER_ID),
        ).fetchone()
    return _item_row_to_response(row), True


def add_collection_item_with_status(
    collection_id: int,
    item_type: str,
    item_ref: str,
    snapshot,
):
    return add_collection_item(
        collection_id,
        item_type,
        item_ref,
        snapshot,
    )


def remove_collection_item(
    collection_id: int,
    membership_id: int,
) -> None:
    with closing(get_db_connection()) as connection:
        collection = connection.execute(
            """
            SELECT id
            FROM collections
            WHERE id = ? AND owner_id = ?
            """,
            (collection_id, DEFAULT_OWNER_ID),
        ).fetchone()
        if collection is None:
            raise CollectionNotFound("Collection not found")

        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        with connection:
            cursor = connection.execute(
                """
                DELETE FROM collection_items
                WHERE id = ? AND collection_id = ?
                    AND owner_id = ?
                """,
                (
                    membership_id,
                    collection_id,
                    DEFAULT_OWNER_ID,
                ),
            )
    if cursor.rowcount == 0:
        raise CollectionItemNotFound(
            "Collection item not found"
        )
