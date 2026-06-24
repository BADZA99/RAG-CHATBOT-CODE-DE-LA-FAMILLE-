import logging

import chromadb
from chromadb.config import Settings

from app.config import CHROMADB_IS_PERSISTENT, CHROMADB_PATH, COLLECTION_NAME, EMBEDDING_DIM, logger as base_logger

logger = base_logger.getChild("indexation")

_client: chromadb.ClientAPI | None = None


def get_client() -> chromadb.ClientAPI:
    global _client
    if _client is None:
        if CHROMADB_IS_PERSISTENT:
            _client = chromadb.PersistentClient(
                path=CHROMADB_PATH,
                settings=Settings(anonymized_telemetry=False),
            )
        else:
            _client = chromadb.Client(
                settings=Settings(anonymized_telemetry=False),
            )
    return _client


def ensure_collection(recreate: bool = False):
    client = get_client()
    existing = [c.name for c in client.list_collections()]

    if COLLECTION_NAME in existing:
        if recreate:
            client.delete_collection(COLLECTION_NAME)
        else:
            return

    client.create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


def index(data: dict) -> dict:
    """Service 4 — Indexation dans ChromaDB."""
    chunks = data.get("chunks", [])
    recreate = data.get("recreate", False)

    if not chunks:
        return {"indexed": 0, "collection": COLLECTION_NAME}

    ensure_collection(recreate=recreate)
    collection = get_client().get_collection(COLLECTION_NAME)

    embeddings = []
    metadatas = []
    ids = []

    for idx, chunk in enumerate(chunks):
        if "embedding" not in chunk:
            continue
        embeddings.append(chunk["embedding"])
        metadatas.append({
            "chunk_id": chunk.get("chunk_id", f"chunk_{idx}"),
            "id_article": str(chunk.get("id_article", "")),
            "titre_article": chunk.get("titre_article", ""),
            "texte": chunk.get("texte", ""),
            "page": int(chunk.get("page", chunk.get("page_debut", 1))),
            "livre": chunk.get("livre", ""),
            "chapitre": chunk.get("chapitre", ""),
        })
        ids.append(f"chunk_{idx}")

    if embeddings:
        collection.add(embeddings=embeddings, metadatas=metadatas, ids=ids)

    corpus = [chunk.get("texte", "") for chunk in chunks if "embedding" in chunk]
    try:
        from app.services.recherche import set_bm25_index
        set_bm25_index(corpus)
    except ImportError:
        pass

    logger.info("Indexation terminée : %d chunks indexés dans %s", len(ids), COLLECTION_NAME)
    return {"indexed": len(ids), "collection": COLLECTION_NAME}
