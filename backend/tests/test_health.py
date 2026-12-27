
def test_root_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200

    data = response.json()

    assert data["success"] is True
    assert data["message"] == "Welcome to NovaFind"


def test_health_endpoint(client):
    response = client.get("/api/health")

    assert response.status_code == 200

    data = response.json()

    assert data["success"] is True
    assert data["status"] == "healthy"


def test_request_id_header(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert "X-Request-ID" in response.headers
