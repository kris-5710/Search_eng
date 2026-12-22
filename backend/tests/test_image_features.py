import importlib.util
from pathlib import Path

import pytest

from app.ml.image_features import (
    FEATURE_DIMENSION,
    HistogramEdgeExtractor,
    InvalidImageError,
    MissingImageError,
    UnsafeAssetPathError,
    resolve_demo_asset,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEMO_DIR = PROJECT_ROOT / "frontend" / "public" / "demo"


def test_resolve_demo_asset_accepts_repository_asset():
    resolved = resolve_demo_asset(
        PROJECT_ROOT,
        "/demo/arch-brutalist-pavilion.jpg",
    )

    assert resolved == (
        DEMO_DIR / "arch-brutalist-pavilion.jpg"
    ).resolve()


@pytest.mark.parametrize(
    "svg_name",
    [
        "fashion-editorial-coat.svg",
        "nature-botanical-fern.svg",
        "arch-tokyo-alley-night.svg",
        "interior-studio-library.svg",
        "design-bauhaus-chair.svg",
        "nature-basalt-coast.svg",
    ],
)
def test_resolve_demo_asset_uses_pre_rasterized_png(svg_name):
    resolved = resolve_demo_asset(
        PROJECT_ROOT,
        f"/demo/{svg_name}",
    )

    assert resolved == (DEMO_DIR / svg_name).with_suffix(".png").resolve()


def test_resolve_demo_asset_rejects_escape_and_missing_file():
    with pytest.raises(UnsafeAssetPathError):
        resolve_demo_asset(PROJECT_ROOT, "/demo/../outside.jpg")

    with pytest.raises(UnsafeAssetPathError):
        resolve_demo_asset(PROJECT_ROOT, "https://example.com/image.jpg")

    with pytest.raises(MissingImageError):
        resolve_demo_asset(PROJECT_ROOT, "/demo/not-present.jpg")


@pytest.mark.skipif(
    importlib.util.find_spec("PIL") is None,
    reason="Pillow is not installed",
)
def test_invalid_jpeg_is_rejected(tmp_path):
    invalid_jpeg = tmp_path / "invalid.jpg"
    invalid_jpeg.write_bytes(b"not a jpeg")

    with pytest.raises(InvalidImageError):
        HistogramEdgeExtractor().extract(invalid_jpeg)


@pytest.mark.skipif(
    importlib.util.find_spec("PIL") is None,
    reason="Pillow is not installed",
)
@pytest.mark.parametrize(
    "image_name",
    [
        "arch-brutalist-pavilion.jpg",
        "interior-nordic-loft.jpg",
        "landscape-misty-dolomites.jpg",
        "tech-mechanical-synth.jpg",
        "fashion-editorial-coat.svg",
        "design-ceramic-vessels.jpg",
        "nature-botanical-fern.svg",
        "art-abstract-monolith.jpg",
        "arch-tokyo-alley-night.svg",
        "interior-studio-library.svg",
        "design-bauhaus-chair.svg",
        "nature-basalt-coast.svg",
    ],
)
def test_all_demo_assets_produce_deterministic_vectors(image_name):
    extractor = HistogramEdgeExtractor()
    image_path = DEMO_DIR / image_name
    if image_path.suffix.lower() == ".svg":
        image_path = image_path.with_suffix(".png")

    first = extractor.extract(image_path)
    second = extractor.extract(image_path)

    assert len(first.vector) == FEATURE_DIMENSION
    assert first.vector == second.vector
    assert first.checksum == second.checksum
    assert first.width > 0
    assert first.height > 0
