import logging
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
STATIC_DIR = BASE_DIR / "static"

COLLECTION_NAME = os.getenv("COLLECTION_NAME", "code_famille_senegal")

CHROMADB_PATH = os.getenv("CHROMADB_PATH", str(BASE_DIR / "chroma_data"))
CHROMADB_IS_PERSISTENT = bool(CHROMADB_PATH)
if CHROMADB_IS_PERSISTENT:
    os.makedirs(CHROMADB_PATH, exist_ok=True)

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)
EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIM", "384"))

CROSS_ENCODER_MODEL = os.getenv(
    "CROSS_ENCODER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2"
)
HYBRID_SEARCH_ENABLED = os.getenv("HYBRID_SEARCH", "true").lower() == "true"
RERANKING_ENABLED = os.getenv("RERANKING", "true").lower() == "true"

LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")

PDF_PATH = DATA_DIR / "CODE-DE-LA-FAMILLE.pdf"
TOP_K = int(os.getenv("TOP_K", "4"))

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger("rag")
