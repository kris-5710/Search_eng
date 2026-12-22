import sqlite3


def create_tables(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS items (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            source TEXT NOT NULL,
            source_url TEXT NOT NULL,
            image_src TEXT NOT NULL,
            width INTEGER NOT NULL,
            height INTEGER NOT NULL,
            alt TEXT NOT NULL,
            tags TEXT NOT NULL DEFAULT '[]',
            palette TEXT NOT NULL DEFAULT '[]',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS visual_features (
            item_id TEXT PRIMARY KEY,
            image_src TEXT NOT NULL,
            image_checksum TEXT NOT NULL,
            feature_version TEXT NOT NULL,
            vector_json TEXT NOT NULL,
            vector_dimension INTEGER NOT NULL,
            width INTEGER,
            height INTEGER,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (item_id) REFERENCES items(id) ON DELETE CASCADE
        )
        """
    )

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS discovery_cache_queries (
            normalized_query TEXT NOT NULL,
            provider TEXT NOT NULL,
            fetched_at INTEGER NOT NULL,
            expires_at INTEGER NOT NULL,
            result_count INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (normalized_query, provider)
        )
        """
    )

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS discovery_cache_items (
            normalized_query TEXT NOT NULL,
            provider TEXT NOT NULL,
            provider_item_id TEXT NOT NULL,
            kind TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            source_url TEXT NOT NULL,
            canonical_url TEXT NOT NULL,
            image_url TEXT,
            thumbnail_url TEXT,
            attribution TEXT,
            license_name TEXT,
            license_url TEXT,
            position INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (normalized_query, provider, provider_item_id),
            UNIQUE (normalized_query, provider, canonical_url),
            FOREIGN KEY (normalized_query, provider)
                REFERENCES discovery_cache_queries(
                    normalized_query,
                    provider
                )
                ON DELETE CASCADE
        )
        """
    )

    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_discovery_cache_queries_expiration
        ON discovery_cache_queries(expires_at)
        """
    )
    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_discovery_cache_items_position
        ON discovery_cache_items(
            normalized_query,
            provider,
            position
        )
        """
    )

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS internet_bookmarks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            provider TEXT NOT NULL,
            provider_item_id TEXT NOT NULL,
            kind TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            source_url TEXT NOT NULL,
            canonical_url TEXT NOT NULL,
            image_url TEXT,
            thumbnail_url TEXT,
            attribution TEXT,
            license_name TEXT,
            license_url TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (provider, provider_item_id)
        )
        """
    )

    connection.execute(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS idx_internet_bookmarks_canonical
        ON internet_bookmarks(provider, canonical_url)
        """
    )
    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_internet_bookmarks_created
        ON internet_bookmarks(created_at DESC, provider, provider_item_id)
        """
    )
    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_internet_bookmarks_provider
        ON internet_bookmarks(provider)
        """
    )

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS collections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            owner_id TEXT NOT NULL DEFAULT 'default',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (owner_id, name)
        )
        """
    )

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS collection_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            collection_id INTEGER NOT NULL,
            owner_id TEXT NOT NULL DEFAULT 'default',
            item_type TEXT NOT NULL,
            item_ref TEXT NOT NULL,
            position INTEGER NOT NULL DEFAULT 0,
            snapshot_json TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (collection_id)
                REFERENCES collections(id)
                ON DELETE CASCADE,
            CHECK (item_type IN ('local', 'internet')),
            CHECK (
                (item_type = 'local' AND item_ref LIKE 'local:%')
                OR
                (item_type = 'internet' AND item_ref LIKE 'internet:%')
            ),
            UNIQUE (collection_id, item_type, item_ref)
        )
        """
    )

    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_collections_owner
        ON collections(owner_id, updated_at DESC)
        """
    )
    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_collection_items_collection_position
        ON collection_items(collection_id, position)
        """
    )
    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_collection_items_owner
        ON collection_items(owner_id)
        """
    )

    connection.commit()