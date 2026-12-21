
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check():
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "database": "connected",
    }


def test_discovery_feed():
    response = client.get("/api/v1/feed")

    assert response.status_code == 200

    data = response.json()

    assert isinstance(data["items"], list)
    assert data["total"] == len(data["items"])
    assert data["total"] == 12

    if data["items"]:
        item = data["items"][0]

        expected_fields = {
            "id",
            "title",
            "category",
            "source",
            "sourceUrl",
            "imageSrc",
            "width",
            "height",
            "alt",
            "tags",
            "palette",
        }

        assert expected_fields.issubset(item.keys())
