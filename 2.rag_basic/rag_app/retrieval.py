"""Retrieve: 벡터 검색과 Rerank."""
import requests
from langchain_core.documents import Document

from .config import settings
from .models import get_vector_store


class RerankError(RuntimeError):
    pass


def _filter(source: str | None) -> dict | None:
    return {"source": source} if source else None


def vector_search(question: str, k: int, source: str | None = None) -> list[Document]:
    return get_vector_store().similarity_search(question, k=k, filter=_filter(source))


def vector_search_with_score(question: str, k: int, source: str | None = None) -> list[tuple[Document, float]]:
    """점수는 코사인 거리이므로 작을수록 비슷합니다."""
    return get_vector_store().similarity_search_with_score(question, k=k, filter=_filter(source))


def rerank(question: str, docs: list[Document], k: int) -> list[tuple[Document, float]]:
    """Reranker로 질문과 청크를 함께 읽고 관련도가 높은 순으로 k개를 돌려줍니다."""
    if not docs:
        return []
    try:
        response = requests.post(
            f"{settings.base_url}/rerank",
            headers={"Authorization": f"Bearer {settings.api_key}"},
            json={
                "model": settings.reranker_model,
                "query": question,
                "documents": [d.page_content for d in docs],
                "top_n": k,
            },
            timeout=60,
        )
        response.raise_for_status()
    except requests.RequestException as e:
        raise RerankError(f"Rerank 요청 실패: {e}") from e
    return [(docs[r["index"]], r["relevance_score"]) for r in response.json()["results"]]


def search(question: str, k: int, use_rerank: bool = False, source: str | None = None) -> list[tuple[Document, float]]:
    """검색 결과와 점수를 돌려줍니다.

    - use_rerank=False: 코사인 거리 (작을수록 비슷)
    - use_rerank=True : Reranker 관련도 (클수록 비슷)
    """
    if not use_rerank:
        return vector_search_with_score(question, k, source)
    candidates = vector_search(question, max(k, settings.rerank_candidates), source)
    return rerank(question, candidates, k)
