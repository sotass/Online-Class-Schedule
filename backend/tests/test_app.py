"""The app starts, the database answers, the API is a pure JSON API."""

import pytest



def test_health_reports_ok(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"


def test_root_describes_the_api(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["docs"] == "/api/docs"
    assert response.json()["health"] == "/api/health"


def test_no_static_frontend_is_served(client):
    for path in ["/index.html", "/js/app.js", "/css/style.css"]:
        assert client.get(path).status_code == 404, path


def test_unknown_api_path_returns_json_404(client):
    response = client.get("/api/does-not-exist")

    assert response.status_code == 404
    assert response.json() == {
        "detail": {"code": "err.apiNotFound", "params": {"path": "/api/does-not-exist"}}
    }


def test_openapi_docs_are_available(client):
    assert client.get("/api/openapi.json").status_code == 200
    assert client.get("/api/docs").status_code == 200


@pytest.mark.parametrize("origin", ["http://localhost:5173", "http://localhost:3000",
                                    "http://127.0.0.1:5500"])
def test_cors_allows_frontend_dev_servers(client, origin):
    response = client.get("/api/health", headers={"Origin": origin})

    assert response.headers.get("access-control-allow-origin") == origin


def test_cors_preflight_allows_authorization_header(client):
    response = client.options("/api/me/registrations", headers={
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "authorization,content-type",
    })

    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_cors_rejects_unknown_origin(client):
    response = client.get("/api/health", headers={"Origin": "http://evil.test"})

    assert "access-control-allow-origin" not in response.headers
