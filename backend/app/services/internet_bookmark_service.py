from contextlib import closing
import sqlite3
import time
from urllib.parse import urldefrag, urlsplit, urlunsplit

from app.db.database import get_db_connection
from app.schemas.discovery import (
    InternetBookmarkResponse,
    InternetDiscoveryResult,
)


VALID_PROVIDERS = {
    "wikimedia_commons",
    "wikipedia",
    "wikidata",
}


class InternetBookmarkConflict(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)


class InternetBookmarkNotFound(Exception):
    pass


def canonicalize_bookmark_url(source_url: str) -> str:
    if not isinstance(source_url, str):
        raise ValueError("sourceUrl must be a string")
    source_url = source_url.strip()
    if not source_url:
        raise ValueError("sourceUrl is required")

    url = urldefrag(source_url)[0]
    parts = urlsplit(url)
    if not parts.scheme or parts.scheme.lower() not in {"http", "https"}:
        raise ValueError("sourceUrl must be an HTTP or HTTPS URL")
    if not parts.netloc:
        raise ValueError("sourceUrl must include a host")

    return urlunsplit(
        (
            parts.scheme.lower(),
            parts.netloc.lower(),
            parts.path,
            parts.query,
            "",
        )
    )


def validate_bookmark(result: InternetDiscoveryResult) -> str:
    if result.provider not in VALID_PROVIDERS:
        raise ValueError("Unsupported discovery provider")
    if not str(result.providerItemId).strip():
        raise ValueError("providerItemId is required")
    if not str(result.title).strip():
        raise ValueError("title is required")
    return canonicalize_bookmark_url(result.sourceUrl)


def _row_to_bookmark(row) -> InternetBookmarkResponse:
    return InternetBookmarkResponse(
        provider=row["provider"],
        providerItemId=row["provider_item_id"],
        kind=row["kind"],
        title=row["title"],
        description=row["description"],
        sourceUrl=row["source_url"],
        imageUrl=row["image_url"],
        thumbnailUrl=row["thumbnail_url"],
        attribution=row["attribution"],
        license=row["license_name"],
        licenseUrl=row["license_url"],
        bookmarkedAt=row["created_at"],
    )


def list_internet_bookmarks(
    limit: int = 100,
    offset: int = 0,
) -> tuple[list[InternetBookmarkResponse], int]:
    limit = max(1, min(limit, 500))
    offset = max(0, offset)

    with closing(get_db_connection()) as connection:
        total = connection.execute(
            "SELECT COUNT(*) FROM internet_bookmarks"
        ).fetchone()[0]
        rows = connection.execute(
            """
            SELECT *
            FROM internet_bookmarks
            ORDER BY created_at DESC,
                provider ASC,
                provider_item_id ASC
            LIMIT ? OFFSET ?
            """,
            (limit, offset),
        ).fetchall()

    return [_row_to_bookmark(row) for row in rows], total


def get_internet_bookmark(
    provider: str,
    provider_item_id: str,
) -> InternetBookmarkResponse:
    if provider not in VALID_PROVIDERS:
        raise ValueError("Unsupported discovery provider")

    with closing(get_db_connection()) as connection:
        row = connection.execute(
            """
            SELECT *
            FROM internet_bookmarks
            WHERE provider = ? AND provider_item_id = ?
            """,
            (provider, provider_item_id),
        ).fetchone()

    if row is None:
        raise InternetBookmarkNotFound(
            "Internet bookmark not found"
        )
    return _row_to_bookmark(row)


def save_internet_bookmark(
    result: InternetDiscoveryResult,
) -> tuple[InternetBookmarkResponse, bool]:
    canonical_url = validate_bookmark(result)
    provider_item_id = str(result.providerItemId).strip()

    with closing(get_db_connection()) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        with connection:
            existing = connection.execute(
                """
                SELECT *
                FROM internet_bookmarks
                WHERE provider = ? AND provider_item_id = ?
                """,
                (result.provider, provider_item_id),
            ).fetchone()
            if existing is not None:
                return _row_to_bookmark(existing), False

            conflicting = connection.execute(
                """
                SELECT *
                FROM internet_bookmarks
                WHERE provider = ? AND canonical_url = ?
                """,
                (result.provider, canonical_url),
            ).fetchone()
            if conflicting is not None:
                raise InternetBookmarkConflict(
                    "Canonical URL is already bookmarked with a different provider item ID"
                )

            insert_succeeded = False
            for attempt in range(8):
                try:
                    connection.execute(
                        """
                        INSERT INTO internet_bookmarks (
                            provider,
                            provider_item_id,
                            kind,
                            title,
                            description,
                            source_url,
                            canonical_url,
                            image_url,
                            thumbnail_url,
                            attribution,
                            license_name,
                            license_url
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            result.provider,
                            provider_item_id,
                            result.kind,
                            str(result.title).strip(),
                            result.description,
                            str(result.sourceUrl),
                            canonical_url,
                            result.imageUrl,
                            result.thumbnailUrl,
                            result.attribution,
                            result.license,
                            result.licenseUrl,
                        ),
                    )
                    insert_succeeded = True
                    break
                except sqlite3.OperationalError as error:
                    if "locked" not in str(error).lower():
                        raise
                    if attempt == 7:
                        raise
                    time.sleep(0.01)
                except sqlite3.IntegrityError:
                    existing = connection.execute(
                        """
                        SELECT *
                        FROM internet_bookmarks
                        WHERE provider = ? AND provider_item_id = ?
                        """,
                        (result.provider, provider_item_id),
                    ).fetchone()
                    if existing is not None:
                        return _row_to_bookmark(existing), False
                    raise InternetBookmarkConflict(
                        "Canonical URL is already bookmarked with a different provider item ID"
                    )
            if not insert_succeeded:
                raise sqlite3.OperationalError("database is locked")
            row = connection.execute(
                """
                SELECT *
                FROM internet_bookmarks
                WHERE provider = ? AND provider_item_id = ?
                """,
                (result.provider, provider_item_id),
            ).fetchone()

    return _row_to_bookmark(row), True


def delete_internet_bookmark(
    provider: str,
    provider_item_id: str,
) -> None:
    if provider not in VALID_PROVIDERS:
        raise ValueError("Unsupported discovery provider")

    with closing(get_db_connection()) as connection:
        connection.execute("PRAGMA busy_timeout = 5000")
        with connection:
            cursor = connection.execute(
                """
                DELETE FROM internet_bookmarks
                WHERE provider = ? AND provider_item_id = ?
                """,
                (provider, provider_item_id),
            )
    if cursor.rowcount == 0:
        raise InternetBookmarkNotFound(
            "Internet bookmark not found"
        )
