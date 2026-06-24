import pytest

from app.services.segmentation import segment


class TestSegmentation:

    def test_segment_single_article(self, sample_article):
        data = {"articles": [sample_article]}
        result = segment(data)

        assert result["count"] >= 1
        assert len(result["chunks"]) == result["count"]

        chunk = result["chunks"][0]
        assert chunk["id_article"] == "112"
        assert "mariage" in chunk["texte"]
        assert chunk["tokens"] > 0

    def test_segment_all_sample(self, sample_articles_data):
        result = segment(sample_articles_data)

        assert result["count"] >= 7
        ids = {c["id_article"] for c in result["chunks"]}
        assert "111" in ids
        assert "112" in ids
        assert "814" in ids

    def test_metadata_preserved(self, sample_article):
        data = {"articles": [sample_article]}
        result = segment(data)
        chunk = result["chunks"][0]

        assert chunk["livre"] == "Livre II – Du Mariage"
        assert chunk["chapitre"] == "Chapitre I – Des conditions du mariage"
        assert chunk["page"] == 23
        assert chunk["page_debut"] == 23
        assert chunk["page_fin"] == 23

    def test_chunk_id_format(self, sample_article):
        data = {"articles": [sample_article]}
        result = segment(data)
        chunk = result["chunks"][0]

        assert chunk["chunk_id"].startswith("art_112_chunk_")

    def test_long_article_is_split(self, sample_long_article):
        data = {"articles": [sample_long_article]}
        result = segment(data)

        assert result["count"] > 1, "L'article long devrait être divisé en plusieurs chunks"

        for chunk in result["chunks"]:
            assert chunk["tokens"] <= 600, f"Chunk trop long: {chunk['tokens']} tokens"

    def test_article_without_text(self):
        empty = {
            "id_article": "999",
            "titre_article": "Vide",
            "texte": "",
            "page": 1,
            "livre": "",
            "chapitre": "",
        }
        result = segment({"articles": [empty]})
        assert result["count"] == 0

    def test_empty_articles_list(self):
        result = segment({"articles": []})
        assert result["count"] == 0
        assert result["chunks"] == []
