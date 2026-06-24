from pydantic import BaseModel, Field


class Article(BaseModel):
    id_article: str
    titre_article: str = ""
    texte: str
    page: int
    livre: str = ""
    chapitre: str = ""


class SegmentRequest(BaseModel):
    articles: list[Article]


class ChunkPayload(BaseModel):
    chunk_id: str
    id_article: str
    titre_article: str = ""
    texte: str
    page_debut: int
    page_fin: int
    livre: str = ""
    chapitre: str = ""
    tokens: int = 0


class VectorizeRequest(BaseModel):
    chunks: list[dict]


class IndexRequest(BaseModel):
    chunks: list[dict]
    recreate: bool = False


class QuestionRequest(BaseModel):
    text: str = Field(..., min_length=3)
    top_k: int | None = None


class SourceItem(BaseModel):
    id_article: str
    titre: str
    texte: str
    page: int
    livre: str = ""
    score: float
    pdf_url: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceItem]
