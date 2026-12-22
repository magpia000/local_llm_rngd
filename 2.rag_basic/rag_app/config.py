"""환경 변수와 RAG 설정값."""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

APP_DIR = Path(__file__).resolve().parent
RAG_BASIC_DIR = APP_DIR.parent           # 2.rag_basic/
PROJECT_DIR = RAG_BASIC_DIR.parent       # 프로젝트 루트

load_dotenv(PROJECT_DIR / ".env", override=True)

# RAG 설정값
@dataclass(frozen=True)
class Settings:
    base_url: str = os.environ["RNGD_BASE_URL"]
    api_key: str = os.environ["RNGD_API_KEY"]
    llm_model: str = os.environ["RNGD_MODEL"]
    embedding_model: str = "furiosa-ai/Qwen3-Embedding-8B"
    reranker_model: str = "furiosa-ai/Qwen3-Reranker-8B"

    # 01_rag_offline.ipynb에서 만든 벡터 저장소와 같아야 합니다
    chroma_dir: Path = RAG_BASIC_DIR / "chroma_db"
    collection_name: str = "rag_basic"

    default_k: int = 4
    rerank_candidates: int = 20   # Rerank 전에 벡터 검색으로 가져올 후보 수


settings = Settings()
