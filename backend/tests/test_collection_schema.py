import sqlite3
from contextlib import closing

from app.db.schema import create_tables


def create_test_database(tmp_path):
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


def test_collection_tables_and_indexes_are_created(tmp_path):
    get_connection = create_test_database(tmp_path)

    with closing(get_connection()) as connection:
        tables = {
            row["name"]
            for row in connection.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                """
            ).fetchall()
        }
        assert "collections" in tables
        assert "collection_items" in tables

        indexes = {
            row["name"]
            for row in connection.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'index'
                """
            ).fetchall()
        }
        assert "idx_collections_owner" in indexes
        assert "idx_collection_items_collection_position" in indexes
        assert "idx_collection_items_owner" in indexes


def test_collection_owner_name_uniqueness(tmp_path):
    get_connection = create_test_database(tmp_path)

    with closing(get_connection()) as connection:
        connection.execute(
            """
            INSERT INTO collections (name, owner_id)
            VALUES (?, ?)
            """,
            ("Architecture", "default"),
        )
        try:
            connection.execute(
                """
                INSERT INTO collections (name, owner_id)
                VALUES (?, ?)
                """,
                ("Architecture", "default"),
            )
        except sqlite3.IntegrityError:
            pass
        else:
            raise AssertionError("Duplicate owner/name collection was allowed")
        connection.commit()

        count = connection.execute(
            "SELECT COUNT(*) FROM collections"
        ).fetchone()[0]
        assert count == 1


def test_namespaced_item_references_and_item_type_constraint(tmp_path):
    get_connection = create_test_database(tmp_path)

    with closing(get_connection()) as connection:
        collection_id = connection.execute(
            """
            INSERT INTO collections (name, owner_id)
            VALUES (?, ?)
            """,
            ("Mixed", "default"),
        ).lastrowid

        connection.execute(
            """
            INSERT INTO collection_items (
                collection_id, owner_id, item_type,
                item_ref, position, snapshot_json
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                collection_id,
                "default",
                "local",
                "local:arch-brutalist-pavilion",
                0,
                '{"title":"Local"}',
            ),
        )
        connection.execute(
            """
            INSERT INTO collection_items (
                collection_id, owner_id, item_type,
                item_ref, position, snapshot_json
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                collection_id,
                "default",
                "internet",
                "internet:wikidata:Q12271",
                1,
                '{"title":"Architecture"}',
            ),
        )
        connection.commit()

        count = connection.execute(
            "SELECT COUNT(*) FROM collection_items"
        ).fetchone()[0]
        assert count == 2

        try:
            connection.execute(
                """
                INSERT INTO collection_items (
                    collection_id, owner_id, item_type,
                    item_ref, position, snapshot_json
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    collection_id,
                    "default",
                    "internet",
                    "Q12271",
                    2,
                    "{}",
                ),
            )
        except sqlite3.IntegrityError:
            pass
        else:
            raise AssertionError("Unnamespaced internet item reference was allowed")

        try:
            connection.execute(
                """
                INSERT INTO collection_items (
                    collection_id, owner_id, item_type,
                    item_ref, position, snapshot_json
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    collection_id,
                    "default",
                    "unknown",
                    "unknown:test",
                    2,
                    "{}",
                ),
            )
        except sqlite3.IntegrityError:
            pass
        else:
            raise AssertionError("Unknown item type was allowed")


def test_collection_delete_cascades_only_memberships(tmp_path):
    get_connection = create_test_database(tmp_path)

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
        connection.execute(
            """
            INSERT INTO internet_bookmarks (
                provider, provider_item_id, kind, title,
                source_url, canonical_url
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                "wikidata",
                "Q12271",
                "entity",
                "Architecture",
                "https://www.wikidata.org/wiki/Q12271",
                "https://www.wikidata.org/wiki/Q12271",
            ),
        )
        collection_id = connection.execute(
            """
            INSERT INTO collections (name, owner_id)
            VALUES (?, ?)
            """,
            ("Mixed", "default"),
        ).lastrowid
        connection.execute(
            """
            INSERT INTO collection_items (
                collection_id, owner_id, item_type,
                item_ref, snapshot_json
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                collection_id,
                "default",
                "local",
                "local:local-item",
                '{"title":"Local"}',
            ),
        )
        connection.execute(
            """
            INSERT INTO collection_items (
                collection_id, owner_id, item_type,
                item_ref, snapshot_json
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                collection_id,
                "default",
                "internet",
                "internet:wikidata:Q12271",
                '{"title":"Architecture"}',
            ),
        )
        connection.commit()

        connection.execute(
            "DELETE FROM collections WHERE id = ?",
            (collection_id,),
        )
        connection.commit()

        assert connection.execute(
            "SELECT COUNT(*) FROM collection_items"
        ).fetchone()[0] == 0
        assert connection.execute(
            "SELECT COUNT(*) FROM collections"
        ).fetchone()[0] == 0
        assert connection.execute(
            "SELECT COUNT(*) FROM items"
        ).fetchone()[0] == 1
        assert connection.execute(
            "SELECT COUNT(*) FROM visual_features"
        ).fetchone()[0] == 1
        assert connection.execute(
            "SELECT COUNT(*) FROM internet_bookmarks"
        ).fetchone()[0] == 1
