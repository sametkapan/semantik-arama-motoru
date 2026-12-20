"""API (uçtan uca) testleri: HTTP istekleri FastAPI TestClient ile gönderilir."""

from tests.conftest import ASTRONOMY, COOKING


def upload(client, name, content):
    return client.post("/api/documents", files={"file": (name, content, "application/octet-stream")})


def test_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_index_page_is_served(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "Semantik Arama Motoru" in res.text


def test_upload_list_search_delete_flow(client):
    res = upload(client, "astronomi.txt", ASTRONOMY)
    assert res.status_code == 201
    doc_id = res.json()["id"]
    upload(client, "yemek.txt", COOKING)

    assert len(client.get("/api/documents").json()) == 2

    res = client.post("/api/search", json={"query": "Mars kızıl gezegen", "top_k": 3})
    assert res.status_code == 200
    body = res.json()
    assert body["results"][0]["filename"] == "astronomi.txt"
    assert 0 <= body["results"][0]["score"] <= 1

    assert client.delete(f"/api/documents/{doc_id}").status_code == 204
    assert client.get(f"/api/documents/{doc_id}").status_code == 404


def test_unsupported_file_type_returns_415(client):
    res = upload(client, "foto.png", b"\x89PNG....")
    assert res.status_code == 415
    assert res.json()["error"] == "unsupported_file_type"


def test_duplicate_upload_returns_409(client):
    upload(client, "a.txt", ASTRONOMY)
    res = upload(client, "b.txt", ASTRONOMY)
    assert res.status_code == 409


def test_empty_query_returns_422(client):
    res = client.post("/api/search", json={"query": "  "})
    assert res.status_code == 422
    assert res.json()["error"] == "invalid_query"


def test_out_of_range_top_k_returns_422(client):
    res = client.post("/api/search", json={"query": "gezegen", "top_k": 50})
    assert res.status_code == 422
    assert res.json()["error"] == "validation_error"


def test_delete_unknown_document_returns_404(client):
    res = client.delete("/api/documents/yokboyle")
    assert res.status_code == 404
