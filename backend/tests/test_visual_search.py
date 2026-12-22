import sqlite3
from contextlib import closing
from io import BytesIO
from pathlib import Path

from PIL import Image
from fastapi.testclient import TestClient

import app.services.visual_search_service as visual_search_module
from app.main import app


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEMO_DIR = PROJECT_ROOT / "frontend" / "public" / "demo"
client = TestClient(app)


def test_visual_search_returns_exact_demo_image_first():
    image_path = DEMO_DIR / "arch-brutalist-pavilion.jpg"

    response = client.post(
        "/api/v1/search/visual",
        params={"limit": 5},
        files={
            "file": (
                "arch-brutalist-pavilion.jpg",
                image_path.read_bytes(),
                "image/jpeg",
            )
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 5
    assert len(data["items"]) == 5
    assert data["items"][0]["id"] == "arch-brutalist-pavilion"
    assert data["items"][0]["similarity"] > 0.99
    assert data["items"][0]["sourceUrl"].startswith("https://")


def test_visual_search_results_are_ranked_descending():
    image_path = DEMO_DIR / "tech-mechanical-synth.jpg"

    response = client.post(
        "/api/v1/search/visual",
        params={"limit": 12},
        files={
            "file": (
                "tech-mechanical-synth.jpg",
                image_path.read_bytes(),
                "image/jpeg",
            )
        },
    )

    assert response.status_code == 200
    scores = [
        item["similarity"]
        for item in response.json()["items"]
    ]
    assert scores == sorted(scores, reverse=True)


def test_visual_search_accepts_all_12_indexed_demo_images():
    image_names = [
        ("arch-brutalist-pavilion.jpg", "image/jpeg"),
        ("interior-nordic-loft.jpg", "image/jpeg"),
        ("landscape-misty-dolomites.jpg", "image/jpeg"),
        ("tech-mechanical-synth.jpg", "image/jpeg"),
        ("fashion-editorial-coat.png", "image/png"),
        ("design-ceramic-vessels.jpg", "image/jpeg"),
        ("nature-botanical-fern.png", "image/png"),
        ("art-abstract-monolith.jpg", "image/jpeg"),
        ("arch-tokyo-alley-night.png", "image/png"),
        ("interior-studio-library.png", "image/png"),
        ("design-bauhaus-chair.png", "image/png"),
        ("nature-basalt-coast.png", "image/png"),
    ]

    for image_name, content_type in image_names:
        response = client.post(
            "/api/v1/search/visual",
            params={"limit": 20},
            files={
                "file": (
                    image_name,
                    (DEMO_DIR / image_name).read_bytes(),
                    content_type,
                )
            },
        )
        assert response.status_code == 200
        assert response.json()["total"] <= 20


def test_visual_search_accepts_webp_and_png():
    webp_buffer = BytesIO()
    Image.new("RGB", (64, 64), (120, 80, 40)).save(
        webp_buffer,
        format="WEBP",
    )

    webp_response = client.post(
        "/api/v1/search/visual",
        files={
            "file": (
                "query.webp",
                webp_buffer.getvalue(),
                "image/webp",
            )
        },
    )
    assert webp_response.status_code == 200

    png_path = DEMO_DIR / "fashion-editorial-coat.png"
    png_response = client.post(
        "/api/v1/search/visual",
        files={
            "file": (
                "fashion-editorial-coat.png",
                png_path.read_bytes(),
                "image/png",
            )
        },
    )
    assert png_response.status_code == 200


def test_visual_search_rejects_empty_malformed_and_mismatched_uploads():
    empty = client.post(
        "/api/v1/search/visual",
        files={"file": ("empty.jpg", b"", "image/jpeg")},
    )
    assert empty.status_code == 400

    malformed = client.post(
        "/api/v1/search/visual",
        files={"file": ("broken.png", b"not an image", "image/png")},
    )
    assert malformed.status_code == 400

    mismatched = client.post(
        "/api/v1/search/visual",
        files={
            "file": (
                "wrong-format.png",
                (DEMO_DIR / "arch-brutalist-pavilion.jpg").read_bytes(),
                "image/png",
            )
        },
    )
    assert mismatched.status_code == 400


def test_visual_search_rejects_oversized_and_unsupported_uploads():
    oversized = client.post(
        "/api/v1/search/visual",
        files={
            "file": (
                "large.png",
                b"x" * (5 * 1024 * 1024 + 1),
                "image/png",
            )
        },
    )
    assert oversized.status_code == 413

    unsupported = client.post(
        "/api/v1/search/visual",
        files={
            "file": (
                "query.gif",
                b"GIF89a",
                "image/gif",
            )
        },
    )
    assert unsupported.status_code == 415


def test_visual_search_honors_bounded_result_limit():
    image_path = DEMO_DIR / "nature-basalt-coast.png"
    response = client.post(
        "/api/v1/search/visual",
        params={"limit": 3},
        files={
            "file": (
                "nature-basalt-coast.png",
                image_path.read_bytes(),
                "image/png",
            )
        },
    )

    assert response.status_code == 200
    assert response.json()["total"] == 3
    assert len(response.json()["items"]) == 3


def test_visual_search_handles_empty_index(tmp_path, monkeypatch):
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
                palette TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE visual_features (
                item_id TEXT PRIMARY KEY,
                feature_version TEXT NOT NULL,
                vector_json TEXT NOT NULL
            )
            """
        )
        connection.commit()

    monkeypatch.setattr(
        visual_search_module,
        "get_db_connection",
        get_connection,
    )

    image_path = DEMO_DIR / "arch-brutalist-pavilion.jpg"
    response = client.post(
        "/api/v1/search/visual",
        files={
            "file": (
                "query.jpg",
                image_path.read_bytes(),
                "image/jpeg",
            )
        },
    )

    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0}
