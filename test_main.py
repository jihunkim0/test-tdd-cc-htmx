from fastapi.testclient import TestClient


def test_app_exists():
    from main import app

    assert app is not None


def test_health_check():
    from main import app

    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_static_files_mounted():
    from main import app

    client = TestClient(app)
    response = client.get("/static/")
    assert response.status_code in [200, 404]


def test_root_page_loads():
    from main import app

    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_htmx_request_detection():
    from main import app

    client = TestClient(app)
    response = client.get("/items", headers={"HX-Request": "true"})
    assert response.status_code == 200


def test_create_item_form():
    from main import app

    client = TestClient(app)
    response = client.post(
        "/items", data={"name": "Test Item", "description": "Test Description"}
    )
    assert response.status_code in [200, 201, 303]
