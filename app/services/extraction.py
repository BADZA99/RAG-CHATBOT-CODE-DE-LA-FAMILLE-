import logging
import re
import unicodedata

import fitz

from app.config import logger as base_logger

logger = base_logger.getChild("extraction")


def _strip_accents(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c))

ARTICLE_RE = re.compile(
    r"^(?:Art\.|Article)\s*(1er|\d+)\s*[-–:]?\s*(.*)$",
    re.IGNORECASE,
)
LIVRE_RE = re.compile(
    r"^LIVRE\s+([IVXLC]+)\s*[-–:]\s*(.+)$",
    re.IGNORECASE,
)
CHAPITRE_RE = re.compile(
    r"^CHAPITRE\s+([IVXLC]+)\s*[-–:]\s*(.+)$",
    re.IGNORECASE,
)
HEADER_NOISE = re.compile(
    r"Projet RAG|ISI|M\.\s*Assane\s*BA|Page\s+\d+\s*/\s*\d+|www\.",
    re.IGNORECASE,
)


def _clean_line(line: str) -> str:
    return re.sub(r"\s+", " ", line).strip()


def _remove_hyphenation(text: str) -> str:
    return re.sub(r"(\w)-\n(\w)", r"\1\2", text)


def extract(file) -> dict:
    """Service 1 — Extraction PDF → articles JSON using PyMuPDF."""
    content = file.file.read()
    articles: list[dict] = []
    current_livre = ""
    current_chapitre = ""
    current_article: dict | None = None

    doc = fitz.open(stream=content, filetype="pdf")

    for page_num in range(len(doc)):
        page = doc[page_num]
        full_text = page.get_text("text")
        full_text = _remove_hyphenation(full_text)
        full_text = _strip_accents(full_text)

        for raw_line in full_text.split("\n"):
            line = _clean_line(raw_line)
            if not line or HEADER_NOISE.search(line):
                continue

            livre_match = LIVRE_RE.match(line)
            if livre_match:
                current_livre = f"Livre {livre_match.group(1)} – {livre_match.group(2)}"
                continue

            chapitre_match = CHAPITRE_RE.match(line)
            if chapitre_match:
                current_chapitre = (
                    f"Chapitre {chapitre_match.group(1)} – {chapitre_match.group(2)}"
                )
                continue

            art_match = ARTICLE_RE.match(line)
            if art_match:
                if current_article:
                    articles.append(current_article)

                num = "1" if art_match.group(1) == "1er" else art_match.group(1)
                titre = art_match.group(2).strip()
                current_article = {
                    "id_article": num,
                    "titre_article": titre,
                    "texte": "",
                    "page": page_num + 1,
                    "livre": current_livre,
                    "chapitre": current_chapitre,
                }
                continue

            if current_article:
                sep = " " if current_article["texte"] else ""
                current_article["texte"] += sep + line

        if current_article:
            articles.append(current_article)

    num_pages = len(doc)
    doc.close()

    for article in articles:
        texte = re.sub(r"\s+", " ", article["texte"]).strip()
        article["texte"] = texte
        article["titre_article"] = _strip_accents(article.get("titre_article", ""))

    logger.info("Extraction terminée : %d articles trouvés sur %d pages", len(articles), num_pages)
    return {"articles": articles, "count": len(articles)}
