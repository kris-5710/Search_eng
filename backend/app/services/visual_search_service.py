import json
import math
from contextlib import closing
from typing import Iterable

from app.db.database import get_db_connection
from app.ml.image_features import (
    FEATURE_VERSION,
    HistogramEdgeExtractor,
    InvalidImageError,
    VisualFeatureExtractor,
)


def cosine_similarity(
    left: Iterable[float],
    right: Iterable[float],
) -> float:
    left_values = tuple(left)
    right_values = tuple(right)
    if len(left_values) != len(right_values) or not left_values:
        return 0.0

    dot_product = sum(a * b for a, b in zip(left_values, right_values))
    left_magnitude = math.sqrt(sum(value * value for value in left_values))
    right_magnitude = math.sqrt(sum(value * value for value in right_values))
    if left_magnitude == 0.0 or right_magnitude == 0.0:
        return 0.0
    return dot_product / (left_magnitude * right_magnitude)


def search_visual_index(
    image_bytes: bytes,
    limit: int = 20,
    extractor: VisualFeatureExtractor | None = None,
) -> list[dict]:
    if not image_bytes:
        raise InvalidImageError("Uploaded image is empty")
    if limit < 1 or limit > 100:
        raise ValueError("Limit must be between 1 and 100")

    feature_extractor = extractor or HistogramEdgeExtractor()
    feature = feature_extractor.extract_bytes(image_bytes)

    with closing(get_db_connection()) as connection:
        rows = connection.execute(
            """
            SELECT
                items.id,
                items.title,
                items.category,
                items.source,
                items.source_url,
                items.image_src,
                items.width,
                items.height,
                items.alt,
                items.tags,
                items.palette,
                visual_features.vector_json
            FROM visual_features
            JOIN items ON items.id = visual_features.item_id
            WHERE visual_features.feature_version = ?
            """,
            (FEATURE_VERSION,),
        ).fetchall()

    matches = []
    for row in rows:
        indexed_vector = json.loads(row["vector_json"])
        score = cosine_similarity(feature.vector, indexed_vector)
        item = dict(row)
        item["sourceUrl"] = item.pop("source_url")
        item["imageSrc"] = item.pop("image_src")
        item["tags"] = json.loads(item["tags"])
        item["palette"] = json.loads(item["palette"])
        item.pop("vector_json", None)
        item["similarity"] = round(score, 6)
        matches.append(item)

    matches.sort(
        key=lambda item: (-item["similarity"], item["id"]),
    )
    return matches[:limit]
