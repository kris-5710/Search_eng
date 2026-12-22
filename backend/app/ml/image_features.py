from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Protocol

try:
    from PIL import Image, ImageFilter, ImageOps
except ImportError:
    Image = None
    ImageFilter = None
    ImageOps = None


FEATURE_VERSION = "lens-color-edge-histogram-v1"
FEATURE_DIMENSION = 128
MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 40_000_000
FEATURE_CANVAS_SIZE = 128


class VisualFeatureError(Exception):
    pass


class MissingImageError(VisualFeatureError):
    pass


class InvalidImageError(VisualFeatureError):
    pass


class UnsafeAssetPathError(VisualFeatureError):
    pass


@dataclass(frozen=True)
class VisualFeature:
    vector: tuple[float, ...]
    width: int
    height: int
    checksum: str


class VisualFeatureExtractor(Protocol):
    def extract(self, image_path: Path) -> VisualFeature:
        ...

    def extract_bytes(self, image_bytes: bytes) -> VisualFeature:
        ...


def resolve_demo_asset(
    project_root: Path,
    image_src: str,
) -> Path:
    root = project_root.resolve()
    demo_dir = (root / "frontend" / "public" / "demo").resolve()

    if not image_src or not image_src.startswith("/demo/"):
        raise UnsafeAssetPathError(
            f"Image path must reference /demo/: {image_src}"
        )

    relative_name = image_src.removeprefix("/demo/")
    if not relative_name or "\x00" in relative_name:
        raise UnsafeAssetPathError(
            f"Invalid image path: {image_src}"
        )

    candidate = (demo_dir / relative_name).resolve()

    try:
        candidate.relative_to(demo_dir)
    except ValueError as error:
        raise UnsafeAssetPathError(
            f"Image path escapes demo asset directory: {image_src}"
        ) from error

    if candidate.suffix.lower() == ".svg":
        candidate = candidate.with_suffix(".png")

    if not candidate.is_file():
        raise MissingImageError(f"Demo image does not exist: {candidate}")

    return candidate


def calculate_checksum(image_path: Path) -> str:
    digest = hashlib.sha256()
    with image_path.open("rb") as image_file:
        for chunk in iter(lambda: image_file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _validate_file_size(image_path: Path) -> None:
    if image_path.stat().st_size > MAX_IMAGE_BYTES:
        raise InvalidImageError(
            f"Image exceeds the {MAX_IMAGE_BYTES}-byte limit: {image_path}"
        )


def _decode_image(image_path: Path) -> Image.Image:
    if Image is None:
        raise VisualFeatureError(
            "Pillow is required to process image assets"
        )

    _validate_file_size(image_path)
    suffix = image_path.suffix.lower()

    if suffix not in {".jpg", ".jpeg", ".png"}:
        raise InvalidImageError(
            f"Unsupported demo image format: {image_path.suffix}"
        )

    try:
        with Image.open(image_path) as source:
            source.load()
            width, height = source.size
            if width * height > MAX_IMAGE_PIXELS:
                raise InvalidImageError(
                    f"Image pixel count exceeds the limit: {image_path}"
                )
            source = ImageOps.exif_transpose(source)
            image = source.convert("RGB")
    except (OSError, ValueError) as error:
        raise InvalidImageError(
            f"Could not decode JPEG: {image_path}"
        ) from error

    return image


def _decode_image_bytes(image_bytes: bytes) -> tuple[Image.Image, str]:
    if Image is None:
        raise VisualFeatureError(
            "Pillow is required to process image uploads"
        )
    if not image_bytes:
        raise InvalidImageError("Uploaded image is empty")

    try:
        with Image.open(BytesIO(image_bytes)) as source:
            source_format = source.format
            if source_format not in {"JPEG", "PNG", "WEBP"}:
                raise InvalidImageError(
                    f"Unsupported image format: {source_format or 'unknown'}"
                )
            source.load()
            width, height = source.size
            if width <= 0 or height <= 0:
                raise InvalidImageError("Uploaded image has invalid dimensions")
            if width * height > MAX_IMAGE_PIXELS:
                raise InvalidImageError(
                    "Uploaded image dimensions exceed the supported limit"
                )
            source = ImageOps.exif_transpose(source)
            image = source.convert("RGB")
    except InvalidImageError:
        raise
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        raise InvalidImageError("Could not decode uploaded image") from error

    return image, source_format


def _normalize_histogram(histogram: list[int]) -> list[float]:
    total = sum(histogram)
    if total == 0:
        return [0.0] * len(histogram)
    return [value / total for value in histogram]


def _l2_normalize(vector: list[float]) -> tuple[float, ...]:
    magnitude = math.sqrt(sum(value * value for value in vector))
    if magnitude == 0:
        return tuple(vector)
    return tuple(value / magnitude for value in vector)


class HistogramEdgeExtractor:
    def extract(self, image_path: Path) -> VisualFeature:
        source = _decode_image(image_path)
        width, height = source.size
        checksum = calculate_checksum(image_path)

        try:
            canvas = Image.new(
                "RGB",
                (FEATURE_CANVAS_SIZE, FEATURE_CANVAS_SIZE),
                (0, 0, 0),
            )
            fitted = source.copy()
            fitted.thumbnail(
                (FEATURE_CANVAS_SIZE, FEATURE_CANVAS_SIZE),
                Image.Resampling.LANCZOS,
            )
            left = (FEATURE_CANVAS_SIZE - fitted.width) // 2
            top = (FEATURE_CANVAS_SIZE - fitted.height) // 2
            canvas.paste(fitted, (left, top))

            rgb = canvas
            red_histogram = [0] * 32
            green_histogram = [0] * 32
            blue_histogram = [0] * 32

            for red, green, blue in rgb.getdata():
                red_histogram[min(31, red * 32 // 256)] += 1
                green_histogram[min(31, green * 32 // 256)] += 1
                blue_histogram[min(31, blue * 32 // 256)] += 1

            edge_histogram = [0] * 32
            edge = rgb.convert("L").filter(ImageFilter.FIND_EDGES)
            for value in edge.getdata():
                edge_histogram[min(31, value * 32 // 256)] += 1

            vector = (
                _normalize_histogram(red_histogram)
                + _normalize_histogram(green_histogram)
                + _normalize_histogram(blue_histogram)
                + _normalize_histogram(edge_histogram)
            )
            normalized = _l2_normalize(vector)

            if len(normalized) != FEATURE_DIMENSION:
                raise VisualFeatureError(
                    f"Unexpected visual feature dimension: {len(normalized)}"
                )

            return VisualFeature(
                vector=normalized,
                width=width,
                height=height,
                checksum=checksum,
            )
        finally:
            source.close()

    def extract_bytes(self, image_bytes: bytes) -> VisualFeature:
        source, _ = _decode_image_bytes(image_bytes)
        width, height = source.size
        checksum = hashlib.sha256(image_bytes).hexdigest()

        try:
            canvas = Image.new(
                "RGB",
                (FEATURE_CANVAS_SIZE, FEATURE_CANVAS_SIZE),
                (0, 0, 0),
            )
            fitted = source.copy()
            fitted.thumbnail(
                (FEATURE_CANVAS_SIZE, FEATURE_CANVAS_SIZE),
                Image.Resampling.LANCZOS,
            )
            left = (FEATURE_CANVAS_SIZE - fitted.width) // 2
            top = (FEATURE_CANVAS_SIZE - fitted.height) // 2
            canvas.paste(fitted, (left, top))

            red_histogram = [0] * 32
            green_histogram = [0] * 32
            blue_histogram = [0] * 32
            for red, green, blue in canvas.getdata():
                red_histogram[min(31, red * 32 // 256)] += 1
                green_histogram[min(31, green * 32 // 256)] += 1
                blue_histogram[min(31, blue * 32 // 256)] += 1

            edge_histogram = [0] * 32
            edge = canvas.convert("L").filter(ImageFilter.FIND_EDGES)
            for value in edge.getdata():
                edge_histogram[min(31, value * 32 // 256)] += 1

            vector = (
                _normalize_histogram(red_histogram)
                + _normalize_histogram(green_histogram)
                + _normalize_histogram(blue_histogram)
                + _normalize_histogram(edge_histogram)
            )
            normalized = _l2_normalize(vector)
            if len(normalized) != FEATURE_DIMENSION:
                raise VisualFeatureError(
                    f"Unexpected visual feature dimension: {len(normalized)}"
                )

            return VisualFeature(
                vector=normalized,
                width=width,
                height=height,
                checksum=checksum,
            )
        finally:
            source.close()
