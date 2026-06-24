import json
from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"
SAMPLE_JSON = (
    Path(__file__).resolve().parent.parent / "data" / "sample_articles.json"
)


@pytest.fixture
def sample_articles_data():
    with open(SAMPLE_JSON, encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def sample_article():
    return {
        "id_article": "112",
        "titre_article": "Âge légal du mariage",
        "texte": "L'homme ne peut contracter mariage avant l'âge de dix-huit ans révolus. La femme ne peut contracter mariage avant l'âge de seize ans révolus.",
        "page": 23,
        "livre": "Livre II – Du Mariage",
        "chapitre": "Chapitre I – Des conditions du mariage",
    }


@pytest.fixture
def sample_long_article():
    return {
        "id_article": "500",
        "titre_article": "Article long",
        "texte": "Article 500. Cet article contient de très nombreuses dispositions. " * 200,
        "page": 50,
        "livre": "Livre Test",
        "chapitre": "Chapitre Test",
    }
