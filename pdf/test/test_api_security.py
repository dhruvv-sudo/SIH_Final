import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from routes.routes import RAGAPIRouter, QueryInput


class DummyRag:
    def count_documents(self):
        return 0


def make_client():
    app = FastAPI()
    RAGAPIRouter(app, DummyRag())
    return TestClient(app)


def test_legacy_data_routes_require_authentication():
    client = make_client()

    assert client.post("/documents", json={"documents": []}).status_code == 401
    assert client.post("/query", json={"query": "test"}).status_code == 401
    assert client.get("/search", params={"query": "test"}).status_code == 401
    assert client.delete("/documents").status_code == 401


def test_query_schema_rejects_oversized_or_unknown_input():
    with pytest.raises(ValueError):
        QueryInput(query="x", top_k=21)
    with pytest.raises(ValueError):
        QueryInput(query="x", max_tokens=2001)
    with pytest.raises(ValueError):
        QueryInput(query="x", unexpected="value")


def test_health_endpoint_remains_public():
    client = make_client()

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
