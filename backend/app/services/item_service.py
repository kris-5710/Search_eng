
import json
from contextlib import closing

from app.db.database import get_db_connection


def get_discovery_items(
    query: str | None = None,
    category: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[dict], int]:
    conditions = []
    parameters = []

    if query and query.strip():
        conditions.append(
            """
            (
                title LIKE ?
                OR category LIKE ?
                OR source LIKE ?
                OR tags LIKE ?
                OR alt LIKE ?
            )
            """
        )
        search_term = f"%{query.strip()}%"
        parameters.extend([search_term] * 5)

    if category and category != "All":
        conditions.append("category = ?")
        parameters.append(category)

    where_clause = (
        f"WHERE {' AND '.join(conditions)}" if conditions else ""
    )

    with closing(get_db_connection()) as connection:
        total = connection.execute(
            f"SELECT COUNT(*) FROM items {where_clause}",
            parameters,
        ).fetchone()[0]

        rows = connection.execute(
            f"""
            SELECT *
            FROM items
            {where_clause}
            ORDER BY created_at DESC, id ASC
            LIMIT ? OFFSET ?
            """,
            [*parameters, limit, offset],
        ).fetchall()

    items = []

    for row in rows:
        item = dict(row)
        item["sourceUrl"] = item.pop("source_url")
        item["imageSrc"] = item.pop("image_src")
        item["tags"] = json.loads(item["tags"])
        item["palette"] = json.loads(item["palette"])
        item.pop("created_at", None)
        items.append(item)

    return items, total
