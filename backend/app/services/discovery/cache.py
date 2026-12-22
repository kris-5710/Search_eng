import unicodedata
import sqlite3
from contextlib import closing
from time import time
from urllib.parse import urldefrag, urlsplit, urlunsplit

from app.core.config import settings
from app.db.database import get_db_connection
from app.schemas.discovery import InternetDiscoveryResult


STALE_RETENTION_SECONDS = 7 * 24 * 60 * 60
MAX_CACHE_RESULTS = 50


def normalize_cache_query(query: str) -> str:
    normalized = unicodedata.normalize("NFKC", query or "")
    normalized = normalized.strip().casefold()
    normalized = " ".join(normalized.split())
    return normalized


def canonicalize_url(url: str) -> str:
    if not isinstance(url, str) or not url.strip():
        return ""
    url = urldefrag(url.strip())[0]
    parts = urlsplit(url)
    if not parts.scheme or not parts.netloc:
        return url.rstrip("/")
    return urlunsplit(
        (
            parts.scheme.lower(),
            parts.netloc.lower(),
            parts.path.rstrip("/"),
            parts.query,
            "",
        )
    )


def ensure_cache_tables(connection) -> None:
    from app.db.schema import create_tables
    create_tables(connection)


class DiscoveryCache:
    def __init__(
        self,
        ttl_seconds: int | None = None,
    ) -> None:
        if ttl_seconds is None:
            ttl_seconds = settings.DISCOVERY_CACHE_TTL_SECONDS
        if not 300 <= ttl_seconds <= 604800:
            ttl_seconds = 86400
        self.ttl_seconds = ttl_seconds

    def lookup(
        self,
        normalized_query: str,
        provider: str,
        limit: int,
    ) -> tuple[list[InternetDiscoveryResult] | None, bool]:
        now = int(time())
        try:
            with closing(get_db_connection()) as connection:
                connection.execute("PRAGMA busy_timeout = 5000")
                ensure_cache_tables(connection)
                row = connection.execute(
                    """
                    SELECT expires_at
                    FROM discovery_cache_queries
                    WHERE normalized_query = ? AND provider = ?
                    """,
                    (normalized_query, provider),
                ).fetchone()
        except sqlite3.Error:
            return None, False

        if row is None:
            return None, False

        try:
            with closing(get_db_connection()) as connection:
                connection.execute("PRAGMA busy_timeout = 5000")
                rows = connection.execute(
                    """
                    SELECT *
                    FROM discovery_cache_items
                    WHERE normalized_query = ? AND provider = ?
                    ORDER BY position ASC,
                        provider_item_id ASC
                    LIMIT ?
                    """,
                    (normalized_query, provider, limit),
                ).fetchall()
        except sqlite3.Error:
            return None, False
        results = [
            self._result_from_row(row)
            for row in rows
        ]
        valid = int(row["expires_at"]) > now
        return results, valid

    def lookup_stale(
        self,
        normalized_query: str,
        provider: str,
        limit: int,
    ) -> list[InternetDiscoveryResult]:
        now = int(time())
        stale_after = now - STALE_RETENTION_SECONDS
        try:
            with closing(get_db_connection()) as connection:
                connection.execute("PRAGMA busy_timeout = 5000")
                ensure_cache_tables(connection)
                row = connection.execute(
                    """
                    SELECT fetched_at, expires_at
                    FROM discovery_cache_queries
                    WHERE normalized_query = ?
                        AND provider = ?
                        AND expires_at >= ?
                    """,
                    (
                        normalized_query,
                        provider,
                        stale_after,
                    ),
                ).fetchone()
                if row is None:
                    return []

                rows = connection.execute(
                    """
                    SELECT *
                    FROM discovery_cache_items
                    WHERE normalized_query = ? AND provider = ?
                    ORDER BY position ASC,
                        provider_item_id ASC
                    LIMIT ?
                    """,
                    (normalized_query, provider, limit),
                ).fetchall()
                return [
                    self._result_from_row(row)
                    for row in rows
                ]
        except sqlite3.Error:
            return []

    def insert(
        self,
        normalized_query: str,
        provider: str,
        results: list[InternetDiscoveryResult],
    ) -> None:
        now = int(time())
        expires_at = now + self.ttl_seconds
        bounded = results[:MAX_CACHE_RESULTS]

        try:
            with closing(get_db_connection()) as connection:
                connection.execute("PRAGMA busy_timeout = 5000")
                connection.execute("PRAGMA foreign_keys = ON")
                ensure_cache_tables(connection)
                with connection:
                    connection.execute(
                        """
                        INSERT INTO discovery_cache_queries (
                            normalized_query,
                            provider,
                            fetched_at,
                            expires_at,
                            result_count,
                            updated_at
                        )
                        VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                        ON CONFLICT(normalized_query, provider)
                        DO UPDATE SET
                            fetched_at = excluded.fetched_at,
                            expires_at = excluded.expires_at,
                            result_count = excluded.result_count,
                            updated_at = CURRENT_TIMESTAMP
                        """,
                        (
                            normalized_query,
                            provider,
                            now,
                            expires_at,
                            len(bounded),
                        ),
                    )
                    connection.execute(
                        """
                        DELETE FROM discovery_cache_items
                        WHERE normalized_query = ? AND provider = ?
                        """,
                        (normalized_query, provider),
                    )

                    seen_ids: set[str] = set()
                    seen_urls: set[str] = set()
                    position = 0
                    for result in bounded:
                        item_id = str(result.providerItemId).strip()
                        source_url = str(result.sourceUrl).strip()
                        canonical_url = canonicalize_url(source_url)
                        if not item_id or not source_url:
                            continue
                        if item_id in seen_ids:
                            continue
                        if canonical_url and canonical_url in seen_urls:
                            continue
                        seen_ids.add(item_id)
                        if canonical_url:
                            seen_urls.add(canonical_url)

                        connection.execute(
                            """
                            INSERT INTO discovery_cache_items (
                                normalized_query,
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
                                license_url,
                                position
                            )
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                normalized_query,
                                provider,
                                item_id,
                                result.kind,
                                result.title,
                                result.description,
                                source_url,
                                canonical_url or source_url,
                                result.imageUrl,
                                result.thumbnailUrl,
                                result.attribution,
                                result.license,
                                result.licenseUrl,
                                position,
                            ),
                        )
                        position += 1

                    connection.execute(
                        """
                        UPDATE discovery_cache_queries
                        SET result_count = ?
                        WHERE normalized_query = ? AND provider = ?
                        """,
                        (
                            position,
                            normalized_query,
                            provider,
                        ),
                    )
        except sqlite3.Error:
            return

    def cleanup(self) -> int:
        cutoff = int(time()) - STALE_RETENTION_SECONDS
        try:
            with closing(get_db_connection()) as connection:
                connection.execute("PRAGMA busy_timeout = 5000")
                ensure_cache_tables(connection)
                with connection:
                    cursor = connection.execute(
                        """
                        DELETE FROM discovery_cache_queries
                        WHERE expires_at < ?
                        """,
                        (cutoff,),
                    )
                    return cursor.rowcount
        except sqlite3.Error:
            return 0

    @staticmethod
    def _result_from_row(row) -> InternetDiscoveryResult:
        return InternetDiscoveryResult(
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
        )
