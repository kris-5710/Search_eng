from __future__ import annotations

import argparse
from pathlib import Path

from app.core.config import PROJECT_ROOT
from app.db.database import initialize_database
from app.db.seed import seed_database
from app.ml.image_features import HistogramEdgeExtractor
from app.ml.visual_index import VisualIndex


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build the local Lens visual feature index."
    )
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="Delete existing vectors and regenerate every demo item.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    project_root = PROJECT_ROOT

    initialize_database()
    seed_database()

    visual_index = VisualIndex(
        project_root=Path(project_root),
        extractor=HistogramEdgeExtractor(),
    )

    if args.rebuild:
        result, failures = visual_index.rebuild()
    else:
        result, failures = visual_index.update()

    print(
        "Visual index "
        f"{'rebuilt' if result.rebuilt else 'updated'}: "
        f"{result.indexed} indexed, "
        f"{result.unchanged} unchanged, "
        f"{result.failed} failed"
    )

    for failure in failures:
        print(f"{failure.item_id}: {failure.error}")

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
