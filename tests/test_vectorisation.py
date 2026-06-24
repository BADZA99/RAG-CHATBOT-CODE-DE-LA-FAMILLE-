import json
from unittest.mock import patch

import pytest
import numpy as np

from app.services.vectorisation import encode_texts


class TestVectorisation:

    def test_encode_texts_returns_list(self):
        texts = ["Test simple"]
        with patch("app.services.vectorisation.get_model") as mock_get:
            mock_model = mock_get.return_value
            dummy_emb = np.random.rand(1, 384).astype(np.float32)
            mock_model.encode.return_value = dummy_emb

            result = encode_texts(texts)
            assert isinstance(result, list)
            assert len(result) == 1

    def test_embedding_dimension(self):
        texts = ["Test dim"]
        dim = 384
        with patch("app.services.vectorisation.get_model") as mock_get:
            mock_model = mock_get.return_value
            dummy_emb = np.random.rand(1, dim).astype(np.float32)
            mock_model.encode.return_value = dummy_emb

            result = encode_texts(texts)
            assert len(result[0]) == dim

    def test_multiple_texts(self):
        texts = ["Premier texte", "Deuxième texte", "Troisième texte"]
        with patch("app.services.vectorisation.get_model") as mock_get:
            mock_model = mock_get.return_value
            dummy_emb = np.random.rand(len(texts), 384).astype(np.float32)
            mock_model.encode.return_value = dummy_emb

            result = encode_texts(texts)
            assert len(result) == 3

    def test_empty_text_list(self):
        with patch("app.services.vectorisation.get_model") as mock_get:
            mock_model = mock_get.return_value
            dummy_emb = np.empty((0, 384)).astype(np.float32)
            mock_model.encode.return_value = dummy_emb

            result = encode_texts([])
            assert result == []
