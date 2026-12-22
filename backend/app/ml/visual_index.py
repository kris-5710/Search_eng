from __future__ import annotations

import json
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from app.db.database import get_db_connection
from app.ml.image_features import (
    FEATURE_VERSION,
    calculate_checksum,
    resolve_demo_asset,
    VisualFeatureExtractor,
)


@dataclass(frozen=True)
class VisualIndexResult:
    indexed: int
    unchanged: int
    failed: int
    rebuilt: bool


@dataclass(frozen=True)
class VisualIndexFailure:
    item_id: str
    error: str


class VisualIndex:
    def __init__(
        self,
        project_root: Path,
        extractor: VisualFeatureExtractor,
    ) -> None:
        self.project_root = project_root.resolve()
        self.extractor = extractor

    def rebuild(self) -> tuple[VisualIndexResult, list[VisualIndexFailure]]:
        return self._build(rebuild=True)

    def update(self) -> tuple[VisualIndexResult, list[VisualIndexFailure]]:
        return self._build(rebuild=False)

    def _build(
        self,
        rebuild: bool,
    ) -> tuple[VisualIndexResult, list[VisualIndexFailure]]:
        indexed = 0
        unchanged = 0
        failures: list[VisualIndexFailure] = []

        with closing(get_db_connection()) as connection:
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
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

            if rebuild:
                connection.execute("DELETE FROM visual_features")

            rows = connection.execute(
                """
                SELECT id, image_src
                FROM items
                ORDER BY created_at DESC, id ASC
                """
            ).fetchall()

            for row in rows:
                item_id = row["id"]
                image_src = row["image_src"]

                try:
                    image_path = resolve_demo_asset(
                        self.project_root,
                        image_src,
                    )
                    checksum = calculate_checksum(image_path)

                    existing = None if rebuild else connection.execute(
                        """
                        SELECT image_checksum, feature_version
                        FROM visual_features
                        WHERE item_id = ?
                        """,
                        (item_id,),
                    ).fetchone()

                    if (
                        existing is not None
                        and existing["image_checksum"] == checksum
                        and existing["feature_version"] == FEATURE_VERSION
                    ):
                        unchanged += 1
                        continue

                    feature = self.extractor.extract(image_path)
                    if len(feature.vector) == 0:
                        raise ValueError("Visual feature vector is empty")

                    connection.execute(
                        """
                        INSERT OR REPLACE INTO visual_features (
                            item_id,
                            image_src,
                            image_checksum,
                            feature_version,
                            vector_json,
                            vector_dimension,
                            width,
                            height,
                            updated_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                        """,
                        (
                            item_id,
                            image_src,
                            feature.checksum,
                            FEATURE_VERSION,
                            json.dumps(
                                list(feature.vector),
                                separators=(",", ":"),
                            ),
                            len(feature.vector),
                            feature.width,
                            feature.height,
                        ),
                    )
                    indexed += 1
                except Exception as error:
                    failures.append(
                        VisualIndexFailure(
                            item_id=item_id,
                            error=f"{type(error).__name__}: {error}",
                        )
                    )

            connection.commit()

        result = VisualIndexResult(
            indexed=indexed,
            unchanged=unchanged,
            failed=len(failures),
            rebuilt=rebuild,
        )
        return result, failures
