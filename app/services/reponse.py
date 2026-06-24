import logging
import re

from openai import OpenAI

from app.config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL, logger as base_logger
from app.services.recherche import search

logger = base_logger.getChild("reponse")

SYSTEM_PROMPT = """Vous êtes un expert juridique spécialisé dans le Code de la Famille sénégalais.

RÈGLE ABSOLUE : Ne répondez qu'à partir des articles fournis ci-dessous. N'utilisez JAMAIS vos connaissances personnelles.

Utilisez TOUS les articles pertinents pour répondre. Si plusieurs articles traitent du sujet, citez-les tous. Si aucun article ne correspond, dites-le simplement.

Citez chaque article utilisé avec son numéro et son titre. Structurez la réponse clairement. Terminez par une section "SOURCES UTILISÉES".

N'INVENTEZ RIEN."""


def _build_context(results: list[dict]) -> str:
    blocks = []
    for r in results:
        titre = r.get("titre") or "Sans titre"
        blocks.append(
            f"- Article {r['id_article']} – {titre} (Page {r['page']})\n{r['texte']}"
        )
    return "\n\n".join(blocks)


def _fallback_answer(question: str, results: list[dict]) -> str:
    if not results:
        return (
            "Je n'ai pas trouvé d'article pertinent dans le Code de la Famille indexé. "
            "Veuillez reformuler votre question ou vérifier que le document a bien été indexé."
        )

    intro = (
        "Sur la base du Code de la Famille sénégalais, voici les éléments pertinents "
        f"pour votre question : « {question} »\n\n"
    )
    body_parts = []
    for r in results:
        titre = r.get("titre") or "Sans titre"
        excerpt = r["texte"][:500] + ("..." if len(r["texte"]) > 500 else "")
        body_parts.append(
            f"**Article {r['id_article']} – {titre}** (Page {r['page']})\n{excerpt}"
        )

    sources = "\n".join(
        f"- Article {r['id_article']} – {r.get('titre') or 'Sans titre'} (Page {r['page']})"
        for r in results
    )
    return intro + "\n\n".join(body_parts) + f"\n\n**SOURCES UTILISÉES:**\n{sources}"


def _llm_answer(question: str, context: str) -> str:
    client = OpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)
    response = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Voici les SEULS articles que vous êtes autorisé à utiliser :\n\n{context}\n\nQuestion : {question}\n\nRappel : N'utilisez que les articles ci-dessus. Si la réponse ne s'y trouve pas, dites-le.",
            },
        ],
        temperature=0.1,
    )
    return response.choices[0].message.content or ""


def _cited_article_ids(answer: str) -> set[str]:
    return set(re.findall(r"Article\s+(\d+)", answer))


def generate(question: str, top_k: int | None = None) -> dict:
    """Service 6 — Génération de réponse RAG."""
    search_result = search(question, top_k=top_k)
    results = search_result["results"]

    context = _build_context(results)
    if LLM_API_KEY:
        answer = _llm_answer(question, context)
    else:
        answer = _fallback_answer(question, results)

    cited = _cited_article_ids(answer)

    sources = [
        {
            "id_article": r["id_article"],
            "titre": r.get("titre", ""),
            "texte": r.get("texte", ""),
            "page": r["page"],
            "livre": r.get("livre", ""),
            "score": r["score"],
        }
        for r in results
        if r["id_article"] in cited
    ]

    logger.info(
        "Réponse générée (%s) avec %d sources (%d citées sur %d fournies)",
        "LLM" if LLM_API_KEY else "fallback",
        len(sources),
        len(cited),
        len(results),
    )
    return {"answer": answer, "sources": sources}
