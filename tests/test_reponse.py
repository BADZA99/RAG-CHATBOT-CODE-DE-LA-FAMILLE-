import pytest

from app.services.reponse import _build_context, _fallback_answer


class TestReponse:

    @pytest.fixture
    def sample_results(self):
        return [
            {
                "score": 0.94,
                "id_article": "111",
                "titre": "Conditions de fond du mariage",
                "texte": "Le mariage ne peut être contracté que par un homme et une femme.",
                "page": 23,
                "livre": "Livre II – Du Mariage",
                "chapitre": "Chapitre I",
            },
            {
                "score": 0.91,
                "id_article": "112",
                "titre": "Âge légal du mariage",
                "texte": "L'homme ne peut contracter mariage avant l'âge de dix-huit ans.",
                "page": 23,
                "livre": "Livre II – Du Mariage",
                "chapitre": "Chapitre I",
            },
        ]

    def test_build_context(self, sample_results):
        context = _build_context(sample_results)
        assert "Article 111" in context
        assert "Article 112" in context
        assert "Âge légal" in context
        assert "Conditions" in context
        assert "(Page 23)" in context

    def test_fallback_answer_with_results(self, sample_results):
        answer = _fallback_answer("Quel âge pour se marier ?", sample_results)
        assert "Article 111" in answer
        assert "Article 112" in answer
        assert "SOURCES UTILISÉES" in answer
        assert "SOURCES UTILISÉES:" in answer
        sources_section = answer.split("SOURCES UTILISÉES:")[1]
        assert "Article 111" in sources_section
        assert "Article 112" in sources_section

    def test_fallback_answer_empty_results(self):
        answer = _fallback_answer("Question sans réponse", [])
        assert "pas trouvé" in answer.lower()

    @staticmethod
    def _extract_sources_count(answer: str) -> int:
        import re
        if "SOURCES UTILISÉES:" in answer:
            sources = answer.split("SOURCES UTILISÉES:")[1]
            return len(re.findall(r"Article \d+", sources))
        return len(re.findall(r"Article \d+", answer))
