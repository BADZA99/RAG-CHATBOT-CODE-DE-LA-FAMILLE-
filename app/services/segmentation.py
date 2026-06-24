import logging
from functools import lru_cache

from transformers import AutoTokenizer

from app.config import EMBEDDING_MODEL, logger as base_logger

logger = base_logger.getChild("segmentation")

MAX_TOKENS = 500
OVERLAP_TOKENS = 75


@lru_cache(maxsize=1)
def _get_tokenizer():
    return AutoTokenizer.from_pretrained(EMBEDDING_MODEL)


def _count_tokens(text: str) -> int:
    tokenizer = _get_tokenizer()
    return len(tokenizer.encode(text, add_special_tokens=False))


def _split_at_sentence_boundary(text: str, max_len: int) -> int:
    tokenizer = _get_tokenizer()
    tokens = tokenizer.encode(text, add_special_tokens=False)
    if len(tokens) <= max_len:
        return len(text)

    encoded = tokenizer.encode(text, add_special_tokens=False)
    cutoff = max_len
    while cutoff > max_len // 2:
        partial = tokenizer.decode(encoded[:cutoff], skip_special_tokens=True)
        last_period = partial.rfind(". ")
        if last_period > len(partial) // 2:
            return last_period + 1
        cutoff -= 10
    return len(tokenizer.decode(encoded[:max_len], skip_special_tokens=True))


def _split_text_by_tokens(text: str) -> list[str]:
    tokenizer = _get_tokenizer()
    all_tokens = tokenizer.encode(text, add_special_tokens=False)
    if len(all_tokens) <= MAX_TOKENS:
        return [text]

    parts: list[str] = []
    token_start = 0
    while token_start < len(all_tokens):
        remaining = len(all_tokens) - token_start
        if remaining <= MAX_TOKENS:
            chunk = tokenizer.decode(all_tokens[token_start:], skip_special_tokens=True)
            parts.append(chunk.strip())
            break

        chunk_end = token_start + MAX_TOKENS
        chunk_text = tokenizer.decode(all_tokens[token_start:chunk_end], skip_special_tokens=True)

        cut = _split_at_sentence_boundary(chunk_text, MAX_TOKENS)
        if cut > 0 and cut < len(chunk_text):
            chunk_text = chunk_text[:cut]

        parts.append(chunk_text.strip())

        overlap_tokens_nb = min(OVERLAP_TOKENS, remaining // 2)
        token_start += MAX_TOKENS - overlap_tokens_nb

    return [p for p in parts if p]


def segment(data: dict) -> dict:
    """Service 2 — Segmentation articles → chunks."""
    articles = data.get("articles", [])
    chunks: list[dict] = []

    for article in articles:
        texte = (article.get("texte") or "").strip()
        if not texte:
            continue

        id_article = str(article.get("id_article", ""))
        titre = article.get("titre_article", "")
        page = int(article.get("page", 1))
        livre = article.get("livre", "")
        chapitre = article.get("chapitre", "")

        enriched = (
            f"Article {id_article}"
            + (f" – {titre}" if titre else "")
            + (f" | {livre}" if livre else "")
            + f"\n{texte}"
        )

        parts = _split_text_by_tokens(enriched)
        for idx, part in enumerate(parts, start=1):
            chunk_id = f"art_{id_article}_chunk_{idx}"
            chunks.append(
                {
                    "chunk_id": chunk_id,
                    "id_article": id_article,
                    "titre_article": titre,
                    "texte": part,
                    "page_debut": page,
                    "page_fin": page,
                    "page": page,
                    "livre": livre,
                    "chapitre": chapitre,
                    "tokens": _count_tokens(part),
                }
            )

    logger.info("Segmentation terminée : %d chunks générés à partir de %d articles", len(chunks), len(articles))
    return {"chunks": chunks, "count": len(chunks)}
