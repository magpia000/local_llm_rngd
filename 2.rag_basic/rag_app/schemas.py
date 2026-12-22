"""API 요청/응답 형식."""
from pydantic import BaseModel, Field

from .config import settings


class SearchRequest(BaseModel):
    question: str = Field(min_length=1, examples=["CES 2027 최고혁신상 중 한국이 받은 것은 몇 개이고 비중은 얼마야?"])
    k: int = Field(default=settings.default_k, ge=1, le=20, description="가져올 청크 수")
    use_rerank: bool = Field(default=False, description="벡터 검색 후보를 Reranker로 재정렬")
    source: str | None = Field(default=None, description="이 문서 안에서만 검색 (GET /sources의 이름)")


class AskRequest(SearchRequest):
    pass


class SourceDoc(BaseModel):
    source: str
    page: int
    score: float = Field(description="use_rerank=False: 코사인 거리(작을수록 비슷), True: Reranker 관련도(클수록 비슷)")
    content: str


class SearchResponse(BaseModel):
    question: str
    use_rerank: bool
    documents: list[SourceDoc]


class AskResponse(SearchResponse):
    answer: str


class PlainAskRequest(BaseModel):
    question: str = Field(min_length=1)


class PlainAskResponse(BaseModel):
    question: str
    answer: str


class SourceInfo(BaseModel):
    source: str
    chunks: int


class HealthResponse(BaseModel):
    status: str
    chunks: int
    llm_model: str
    embedding_model: str
    reranker_model: str
