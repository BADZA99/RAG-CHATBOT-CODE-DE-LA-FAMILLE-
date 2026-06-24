import io
import re

import pytest

from app.services.extraction import ARTICLE_RE, HEADER_NOISE, LIVRE_RE, _clean_line

from .conftest import SAMPLE_JSON


class MockUpload:
    def __init__(self, content: bytes, filename: str = "test.pdf"):
        self.file = io.BytesIO(content)
        self.filename = filename


class TestRegexPatterns:

    def test_article_re_match_standard(self):
        m = ARTICLE_RE.match("Art. 111 – Conditions de fond du mariage")
        assert m is not None
        assert m.group(1) == "111"
        assert "Conditions" in m.group(2)

    def test_article_re_match_article_long(self):
        m = ARTICLE_RE.match("Article 112 Âge légal du mariage")
        assert m is not None
        assert m.group(1) == "112"

    def test_article_re_match_premier(self):
        m = ARTICLE_RE.match("Art. 1er – Dispositions préliminaires")
        assert m is not None
        assert m.group(1) == "1er"

    def test_livre_re_match(self):
        m = LIVRE_RE.match("LIVRE II – Du Mariage")
        assert m is not None
        assert m.group(1) == "II"
        assert "Mariage" in m.group(2)

    def test_header_noise_removal(self):
        assert HEADER_NOISE.search("Projet RAG – Chatbot Juridique")
        assert HEADER_NOISE.search("ISI – Dakar")
        assert HEADER_NOISE.search("Page 1 / 12")
        assert HEADER_NOISE.search("M. Assane BA")
        assert not HEADER_NOISE.search("Code de la Famille du Sénégal")

    def test_clean_line(self):
        assert _clean_line("  Hello   World  ") == "Hello World"
        assert _clean_line("\tTest  spaced\n") == "Test spaced"
        assert _clean_line("") == ""


class TestExtractFromSample:

    @pytest.fixture(autouse=True)
    def setup(self):
        import json
        with open(SAMPLE_JSON, encoding="utf-8") as f:
            self.sample = json.load(f)

    def test_sample_has_articles(self):
        assert len(self.sample["articles"]) == 7

    def test_sample_article_structure(self):
        for art in self.sample["articles"]:
            assert "id_article" in art
            assert "texte" in art
            assert "page" in art
            assert art["texte"], f"Article {art['id_article']} a un texte vide"

    def test_sample_metadata_present(self):
        for art in self.sample["articles"]:
            assert art.get("livre"), f"Article {art['id_article']} manque livre"
            assert art.get("chapitre"), f"Article {art['id_article']} manque chapitre"
