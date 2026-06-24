from unittest.mock import MagicMock, patch

import pytest

from app.services.indexation import get_client, index


class TestIndexation:

    @pytest.fixture
    def sample_chunk(self):
        return {
            "chunk_id": "art_112_chunk_1",
            "id_article": "112",
            "titre_article": "Âge légal",
            "texte": "L'homme ne peut contracter mariage...",
            "page": 23,
            "page_debut": 23,
            "page_fin": 23,
            "livre": "Livre II – Du Mariage",
            "chapitre": "Chapitre I",
            "tokens": 25,
            "embedding": [0.1] * 384,
        }

    def test_client_is_singleton(self):
        c1 = get_client()
        c2 = get_client()
        assert c1 is c2

    def test_index_empty_chunks(self):
        result = index({"chunks": [], "recreate": False})
        assert result["indexed"] == 0

    @patch("app.services.indexation.get_client")
    def test_index_with_valid_chunks(self, mock_get_client, sample_chunk):
        mock_collection = MagicMock()
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.list_collections.return_value = []
        mock_client.get_collection.return_value = mock_collection

        data = {"chunks": [sample_chunk]}
        result = index(data)

        assert result["indexed"] == 1
        assert result["collection"] == "code_famille_senegal"
        mock_collection.add.assert_called_once()

    def test_chunk_without_embedding_skipped(self):
        chunk_no_emb = {
            "chunk_id": "art_999_chunk_1",
            "id_article": "999",
            "texte": "test",
            "page": 1,
        }
        data = {"chunks": [chunk_no_emb]}
        result = index(data)
        assert result["indexed"] == 0
