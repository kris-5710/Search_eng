import json
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

import app.ml.visual_index as visual_index_module
from app.ml.image_features import (
    FEATURE_VERSION,
    VisualFeature,
)
from app.ml.visual_index import VisualIndex


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class StubExtractor:
    def extract(self, image_path):
        checksum = visual_index_module.calculate_checksum(image_path)
        return VisualFeature(
            vector=(1.0, 0.0, 0.0),
            width=10,
            height=20,
            checksum=checksum,
        )


def create_test_database(tmp_path):
    database_path = tmp_path / "lens.db"

    def get_connection():
        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        return connection

    with closing(get_connection()) as connection:
        connection.execute(
            """
            CREATE TABLE items (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                source TEXT NOT NULL,
                source_url TEXT NOT NULL,
                image_src TEXT NOT NULL,
                width INTEGER NOT NULL,
                height INTEGER NOT NULL,
                alt TEXT NOT NULL,
                tags TEXT NOT NULL,
                palette TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.execute(
            """
            INSERT INTO items (
                id, title, category, source, source_url, image_src,
                width, height, alt, tags, palette
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "test-item",
                "Test item",
                "Test",
                "test.example",
                "https://test.example/item",
                "/demo/arch-brutalist-pavilion.jpg",
                864,
                1152,
                "Test image",
                "[]",
                "[]",
            ),
        )
        connection.commit()

    return get_connection


def test_update_and_rebuild_are_repeatable(
    tmp_path,
    monkeypatch,
):
    get_connection = create_test_database(tmp_path)
    monkeypatch.setattr(
        visual_index_module,
        "get_db_connection",
        get_connection,
    )

    visual_index = VisualIndex(PROJECT_ROOT, StubExtractor())

    first, first_failures = visual_index.rebuild()
    assert first.indexed == 1
    assert first.failed == 0
    assert first_failures == []

    second, second_failures = visual_index.update()
    assert second.indexed == 0
    assert second.unchanged == 1
    assert second_failures == []

    third, third_failures = visual_index.rebuild()
    assert third.indexed == 1
    assert third.failed == 0
    assert third_failures == []

    with closing(get_connection()) as connection:
        rows = connection.execute(
            "SELECT * FROM visual_features"
        ).fetchall()

        assert len(rows) == 1
        row = rows[0]
        assert row["item_id"] == "test-item"
        assert row["feature_version"] == FEATURE_VERSION
        assert row["vector_dimension"] == 3
        assert json.loads(row["vector_json"]) == [1.0, 0.0, 0.0]


def test_missing_and_invalid_images_are_reported(
    tmp_path,
    monkeypatch,
):
    get_connection = create_test_database(tmp_path)

    with closing(get_connection()) as connection:
        connection.execute(
            "UPDATE items SET image_src = ?",
            ("https://example.com/not-a-demo-image.jpg",),
        )
        connection.commit()

    monkeypatch.setattr(
        visual_index_module,
        "get_db_connection",
        get_connection,
    )

    visual_index = VisualIndex(PROJECT_ROOT, StubExtractor())
    result, failures = visual_index.update()

    assert result.failed == 1
    assert result.indexed == 0
    assert len(failures) == 1
    assert "UnsafeAssetPathError" in failures[0].error
