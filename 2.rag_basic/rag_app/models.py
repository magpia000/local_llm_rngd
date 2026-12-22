"""LLM, 임베딩 모델, 벡터 저장소 (한 번만 만들고 재사용)."""
from functools import lru_cache

from langchain_chroma import Chroma
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from .config import settings

# 데코레이터 @lru_cache를 사용하면 한 번 만든 객체를 재사용합니다. 
@lru_cache
def get_llm() -> ChatOpenAI:
    # LLM 객체를 만듭니다. (temperature=0: 항상 같은 답변)
    return ChatOpenAI(
        base_url=settings.base_url,
        api_key=settings.api_key,
        model=settings.llm_model,
        temperature=0,
    )


@lru_cache
def get_embeddings() -> OpenAIEmbeddings:
    # 임베딩 모델 객체를 만듭니다. (chunk_size=32: 32 토큰 단위로 나눠서 임베딩)
    return OpenAIEmbeddings(
        base_url=settings.base_url,
        api_key=settings.api_key,
        model=settings.embedding_model,
        chunk_size=32,
        check_embedding_ctx_length=False,  # 중요: 텍스트를 그대로 전송 (오프라인 노트북과 동일)
    )


@lru_cache
def get_vector_store() -> Chroma:
    """오프라인 작업에서 저장한 벡터 저장소에 연결합니다. reset_collection()은 호출하지 않습니다."""
    return Chroma(
        collection_name=settings.collection_name,
        embedding_function=get_embeddings(),
        persist_directory=str(settings.chroma_dir),
        collection_configuration={"hnsw": {"space": "cosine"}},
    )


def list_sources() -> dict[str, int]:
    """저장된 문서 이름과 문서별 청크 수."""
    counts: dict[str, int] = {}
    for meta in get_vector_store().get(include=["metadatas"])["metadatas"]:
        counts[meta["source"]] = counts.get(meta["source"], 0) + 1
    return counts
