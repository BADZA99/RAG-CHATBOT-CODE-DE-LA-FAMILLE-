from unittest.mock import MagicMock, patch

import pytest

from app.services.recherche import _bm25_search, search, set_bm25_index


def _make_chroma_result(metadatas_list):
    return {
        "ids": [[f"chunk_{i}" for i in range(len(metadatas_list))]],
        "distances": [[0.08, 0.15, 0.28][:len(metadatas_list)]],
        "metadatas": [metadatas_list],
        "documents": [[m["texte"] for m in metadatas_list]],
    }


class TestRecherche:

    @pytest.fixture
    def sample_metadatas(self):
        return [
            {
                "id_article": "111",
                "titre_article": "Conditions de fond",
                "texte": "Le mariage ne peut être contracté que par un homme et une femme.",
                "page": 23,
                "livre": "Livre II – Du Mariage",
                "chapitre": "Chapitre I",
            },
            {
                "id_article": "112",
                "titre_article": "Âge légal",
                "texte": "L'homme ne peut contracter mariage avant l'âge de dix-huit ans.",
                "page": 23,
                "livre": "Livre II – Du Mariage",
                "chapitre": "Chapitre I",
            },
            {
                "id_article": "113",
                "titre_article": "Dispense d'âge",
                "texte": "La dispense d'âge ne peut être accordée que sur requête.",
                "page": 24,
                "livre": "Livre II – Du Mariage",
                "chapitre": "Chapitre I",
            },
        ]

    @patch("app.services.recherche.encode_texts")
    @patch("app.services.recherche.get_client")
    def test_search_returns_results(
        self, mock_get_client, mock_encode, sample_metadatas
    ):
        mock_collection = MagicMock()
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.get_collection.return_value = mock_collection
        mock_collection.query.return_value = _make_chroma_result(sample_metadatas)
        mock_encode.return_value = [[0.1] * 384]

        result = search("âge mariage", top_k=3)

        assert result["count"] == 3
        ids = {r["id_article"] for r in result["results"]}
        assert ids == {"111", "112", "113"}

    @patch("app.services.recherche.encode_texts")
    @patch("app.services.recherche.get_client")
    def test_search_empty_results(self, mock_get_client, mock_encode):
        mock_collection = MagicMock()
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.get_collection.return_value = mock_collection
        mock_collection.query.return_value = {
            "ids": [[]],
            "distances": [[]],
            "metadatas": [[]],
            "documents": [[]],
        }
        mock_encode.return_value = [[0.1] * 384]

        result = search("question inconnue")

        assert result["count"] == 0
        assert result["results"] == []

    def test_bm25_index_and_search(self):
        corpus = [
            "Le mariage ne peut être contracté que par un homme et une femme",
            "L'homme ne peut contracter mariage avant l'âge de dix-huit ans",
            "La dispense d'âge ne peut être accordée que sur requête",
        ]
        set_bm25_index(corpus)

        results = _bm25_search("âge mariage", top_k=2)

        assert len(results) <= 2
        for r in results:
            assert "idx" in r
            assert "score" in r
            assert r["score"] >= 0

    def test_bm25_empty_corpus(self):
        set_bm25_index([])
        results = _bm25_search("test", top_k=5)
        assert results == []

    def test_bm25_no_index(self):
        set_bm25_index(None)
        results = _bm25_search("test", top_k=5)
        assert results == []
