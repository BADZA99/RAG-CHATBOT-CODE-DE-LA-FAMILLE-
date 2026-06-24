import json
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

SAMPLE_JSON = Path(__file__).resolve().parent.parent / "data" / "sample_articles.json"

with open(SAMPLE_JSON, encoding="utf-8") as f:
    SAMPLE_ARTICLES = json.load(f)


@pytest.fixture(scope="session")
def client():
    from app.main import app
    with TestClient(app) as c:
        yield c


class TestAPI:

    def test_health(self, client):
        r = client.get("/api/health")
        assert r.status_code == 200
        assert r.json() == {"status": "ok"}

    def test_home(self, client):
        r = client.get("/")
        assert r.status_code == 200

    def test_pdf_exists(self, client):
        r = client.get("/api/pdf")
        assert r.status_code == 200

    @patch("app.services.recherche.search")
    def test_search(self, mock_search, client):
        mock_search.return_value = {
            "results": [
                {
                    "score": 0.95,
                    "id_article": "112",
                    "titre": "Âge légal",
                    "texte": "L'homme ne peut contracter mariage...",
                    "page": 23,
                    "livre": "Livre II",
                    "chapitre": "Chapitre I",
                }
            ],
            "count": 1,
        }

        r = client.post("/api/search", json={"text": "âge mariage"})
        assert r.status_code == 200
        data = r.json()
        assert data["count"] == 1
        assert data["results"][0]["id_article"] == "112"

    @patch("app.services.reponse.search")
    @patch("app.services.reponse.LLM_API_KEY")
    def test_chat_no_api_key(self, mock_key, mock_search, client):
        mock_key.__bool__ = lambda self: False
        mock_search.return_value = {
            "results": [
                {
                    "score": 0.90,
                    "id_article": "111",
                    "titre": "Conditions",
                    "texte": "Le mariage ne peut être contracté...",
                    "page": 23,
                    "livre": "Livre II",
                    "chapitre": "Chapitre I",
                }
            ],
            "count": 1,
        }

        r = client.post("/api/chat", json={"text": "conditions mariage"})
        assert r.status_code == 200
        data = r.json()
        assert "answer" in data
        assert "sources" in data
        assert len(data["sources"]) == 1

    def test_chat_short_question(self, client):
        r = client.post("/api/chat", json={"text": "ab"})
        assert r.status_code == 422

    @patch("app.services.extraction.extract")
    def test_extract_endpoint(self, mock_extract, client):
        mock_extract.return_value = {**SAMPLE_ARTICLES, "count": len(SAMPLE_ARTICLES["articles"])}
        pdf_content = b"%PDF-1.4 fake pdf content"
        r = client.post("/api/extract", files={"file": ("test.pdf", pdf_content, "application/pdf")})
        assert r.status_code == 200
        data = r.json()
        assert data["count"] == 7

    def test_extract_non_pdf(self, client):
        r = client.post("/api/extract", files={"file": ("test.txt", b"not a pdf", "text/plain")})
        assert r.status_code == 400
