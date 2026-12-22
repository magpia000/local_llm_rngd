"""API 요청/응답 형식."""
from pydantic import BaseModel, Field, field_validator

from .config import settings

EXAMPLE_QUESTION = "CES 2027 최고혁신상 중 한국이 받은 것은 몇 개이고 비중은 얼마야?"


class SearchRequest(BaseModel):
    # Swagger UI의 요청 예시는 main.py의 ASK_EXAMPLES에서 지정합니다.
    question: str = Field(min_length=1, examples=[EXAMPLE_QUESTION])
    k: int = Field(default=settings.default_k, ge=1, le=20, description="가져올 청크 수")
    use_rerank: bool = Field(default=False, description="벡터 검색 후보를 Reranker로 재정렬")
    source: str | None = Field(
        default=None,
        examples=[None],
        description="이 문서 안에서만 검색 (GET /sources의 이름). 전체 검색은 null 또는 생략",
    )

    @field_validator("source")
    @classmethod
    def blank_source_to_none(cls, v: str | None) -> str | None:
        # 빈 문자열("")도 '필터 없음'으로 처리합니다
        if v is None:
            return None
        return v.strip() or None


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


class AskResponse(BaseModel):
    """답변만 돌려줍니다. 검색된 컨텍스트는 서버 터미널에 출력됩니다."""
    question: str
    answer: str


class PlainAskRequest(BaseModel):
    question: str = Field(min_length=1, examples=[EXAMPLE_QUESTION])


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
