import logging
from functools import lru_cache

from sentence_transformers import SentenceTransformer

from app.config import EMBEDDING_MODEL, logger as base_logger

logger = base_logger.getChild("vectorisation")


@lru_cache(maxsize=1)
def get_model() -> SentenceTransformer:
    return SentenceTransformer(EMBEDDING_MODEL)


def encode_texts(texts: list[str]) -> list[list[float]]:
    model = get_model()
    vectors = model.encode(texts, batch_size=32, show_progress_bar=False)
    return [vec.tolist() for vec in vectors]


def vectorize(data: dict) -> dict:
    """Service 3 — Vectorisation des chunks."""
    chunks = data.get("chunks", [])
    if not chunks:
        return {"chunks": [], "count": 0}

    textes = [c["texte"] for c in chunks]
    embeddings = encode_texts(textes)

    for chunk, embedding in zip(chunks, embeddings):
        chunk["embedding"] = embedding

    logger.info("Vectorisation terminée : %d chunks vectorisés (dim=%d)", len(chunks), len(embeddings[0]) if embeddings else 0)
    return {"chunks": chunks, "count": len(chunks)}
