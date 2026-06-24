import logging
import re
import unicodedata
from functools import lru_cache

from app.config import (
    COLLECTION_NAME,
    HYBRID_SEARCH_ENABLED,
    RERANKING_ENABLED,
    TOP_K,
    logger as base_logger,
)
from app.services.indexation import get_client
from app.services.vectorisation import encode_texts

logger = base_logger.getChild("recherche")


def _strip_accents(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c))

_bm25_index: dict | None = None
_bm25_corpus_ids: list[str] | None = None


def _init_bm25():
    global _bm25_index, _bm25_corpus_ids
    if _bm25_index is not None:
        return True
    try:
        from rank_bm25 import BM25Okapi

        collection = get_client().get_collection(COLLECTION_NAME)
        count = collection.count()
        if count == 0:
            return False
        all_data = collection.get(include=["metadatas"])
        corpus = [m["texte"] for m in all_data["metadatas"]]
        tokenized = [doc.lower().replace("'", " ").replace("-", " ").split() for doc in corpus]
        _bm25_index = {
            "model": BM25Okapi(tokenized),
            "corpus": corpus,
        }
        _bm25_corpus_ids = all_data["ids"]
        logger.info("Index BM25 initialisé avec %d documents", len(corpus))
        return True
    except Exception as e:
        logger.warning("BM25 non disponible : %s", e)
        return False


def set_bm25_index(corpus: list[str]) -> None:
    global _bm25_index, _bm25_corpus_ids
    if not corpus:
        _bm25_index = None
        _bm25_corpus_ids = None
        return
    try:
        from rank_bm25 import BM25Okapi

        tokenized = [doc.lower().replace("'", " ").replace("-", " ").split() for doc in corpus]
        _bm25_index = {
            "model": BM25Okapi(tokenized),
            "corpus": corpus,
        }
        collection = get_client().get_collection(COLLECTION_NAME)
        all_data = collection.get(include=[])
        _bm25_corpus_ids = all_data["ids"]
        logger.info("Index BM25 créé avec %d documents", len(corpus))
    except ImportError:
        logger.warning("rank_bm25 non installé – hybrid search désactivé")
        _bm25_index = None
        _bm25_corpus_ids = None


def _ensure_bm25():
    if _bm25_index is None:
        _init_bm25()


def _bm25_search(question: str, top_k: int) -> list[dict]:
    if _bm25_index is None or _bm25_corpus_ids is None:
        return []
    tokenized_query = question.lower().replace("'", " ").replace("-", " ").split()
    scores = _bm25_index["model"].get_scores(tokenized_query)
    indexed = sorted(
        [(i, scores[i]) for i in range(len(scores)) if scores[i] > 0],
        key=lambda x: x[1],
        reverse=True,
    )[:top_k]
    return [{"chunk_id": _bm25_corpus_ids[i], "score": round(s, 4)} for i, s in indexed]


@lru_cache(maxsize=1)
def _get_reranker():
    if not RERANKING_ENABLED:
        return None
    try:
        from sentence_transformers import CrossEncoder

        from app.config import CROSS_ENCODER_MODEL

        logger.info("Chargement du cross-encoder : %s", CROSS_ENCODER_MODEL)
        return CrossEncoder(CROSS_ENCODER_MODEL)
    except Exception as e:
        logger.warning("Cross-encoder non disponible : %s", e)
        return None


def _rerank_results(question: str, results: list[dict], top_k: int) -> list[dict]:
    reranker = _get_reranker()
    if reranker is None:
        return results[:top_k]

    pairs = [(question, r["texte"]) for r in results]
    scores = reranker.predict(pairs)
    for r, s in zip(results, scores):
        r["rerank_score"] = round(float(s), 4)

    reranked = sorted(results, key=lambda x: x.get("rerank_score", 0), reverse=True)
    logger.info(
        "Reranking effectué : meilleur score %.4f → article %s",
        reranked[0]["rerank_score"] if reranked else 0,
        reranked[0]["id_article"] if reranked else "N/A",
    )
    return reranked[:top_k]


def _chroma_to_items(results) -> list[dict]:
    items = []
    for i in range(len(results["ids"][0])):
        items.append({
            "score": round(1 - results["distances"][0][i], 4),
            "id_article": results["metadatas"][0][i].get("id_article", ""),
            "titre": results["metadatas"][0][i].get("titre_article", ""),
            "texte": results["metadatas"][0][i].get("texte", ""),
            "page": results["metadatas"][0][i].get("page", 1),
            "livre": results["metadatas"][0][i].get("livre", ""),
            "chapitre": results["metadatas"][0][i].get("chapitre", ""),
            "chunk_id": results["ids"][0][i],
        })
    return items


def search(question: str, top_k: int | None = None) -> dict:
    """Service 5 — Recherche top-K avec hybrid search + reranking."""
    k = top_k or TOP_K
    normalized = _strip_accents(question)
    query_vector = encode_texts([normalized])[0]

    collection = get_client().get_collection(COLLECTION_NAME)
    results = collection.query(
        query_embeddings=[query_vector],
        n_results=50,
    )

    items = _chroma_to_items(results)
    items_by_chunk = {it["chunk_id"]: it for it in items}
    seen_articles = {it["id_article"] for it in items}

    if HYBRID_SEARCH_ENABLED:
        _ensure_bm25()

    if HYBRID_SEARCH_ENABLED and _bm25_index:
        bm25_results = _bm25_search(question, k * 2)
        if bm25_results:
            bm25_max = max(r["score"] for r in bm25_results) or 1.0
            for br in bm25_results:
                chunk_id = br["chunk_id"]
                bm25_norm = br["score"] / bm25_max
                if chunk_id in items_by_chunk:
                    item = items_by_chunk[chunk_id]
                    item["score"] = round(
                        item["score"] * 0.6 + bm25_norm * 0.4,
                        4,
                    )
                else:
                    raw = collection.get(ids=[chunk_id], include=["metadatas"])
                    if raw and raw["metadatas"]:
                        meta = raw["metadatas"][0]
                        art_id = meta.get("id_article", "")
                        if art_id not in seen_articles:
                            seen_articles.add(art_id)
                            new_item = {
                                "score": bm25_norm,
                                "id_article": art_id,
                                "titre": meta.get("titre_article", ""),
                                "texte": meta.get("texte", ""),
                                "page": meta.get("page", 1),
                                "livre": meta.get("livre", ""),
                                "chapitre": meta.get("chapitre", ""),
                                "chunk_id": chunk_id,
                            }
                            items.append(new_item)
                            items_by_chunk[chunk_id] = new_item

            items.sort(key=lambda x: x["score"], reverse=True)

    items = sorted(items, key=lambda x: x["score"], reverse=True)[:k]

    logger.info("Recherche terminée : %d résultats pour « %s »", len(items), question[:80])
    return {"results": items, "count": len(items)}
