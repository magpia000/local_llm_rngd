"""RAG 온라인 작업 API (02_rag_online.ipynb를 모듈화).

실행 (2.rag_basic 폴더에서):
    uv run uvicorn rag_app.main:app --reload
문서: http://127.0.0.1:8000/docs
"""
import json
from contextlib import asynccontextmanager

from typing import Annotated

from fastapi import Body, FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from langchain_core.documents import Document

from . import generation, retrieval
from .config import settings
from .models import list_sources
from .schemas import (
    AskRequest,
    AskResponse,
    HealthResponse,
    PlainAskRequest,
    PlainAskResponse,
    SearchRequest,
    SearchResponse,
    SourceDoc,
    SourceInfo,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 벡터 저장소가 비어 있으면 오프라인 작업을 먼저 하라고 알립니다
    if not list_sources():
        raise RuntimeError(
            f"벡터 저장소가 비어 있습니다 ({settings.chroma_dir}). 01_rag_offline.ipynb를 먼저 실행하세요."
        )
    yield


# Swagger UI(/docs)의 Try it out에 채워질 요청 예시입니다.
# 지정하지 않으면 Swagger UI가 source에 "string"을 채워 "문서를 찾을 수 없습니다"(404)가 납니다.
# source를 넣지 않으면 전체 문서에서 검색합니다.
ASK_EXAMPLES = {
    "ces": {
        "summary": "CES 보고서 질문",
        "value": {"question": "CES 2027 최고혁신상 중 한국이 받은 것은 몇 개이고 비중은 얼마야?", "k": 4, "use_rerank": False},
    },
    "ict": {
        "summary": "ICT 동향 질문",
        "value": {"question": "가트너는 2028년까지 기업 보안 침해 사고의 몇 %가 AI 에이전트 오용과 관련될 것으로 예측했어?", "k": 4, "use_rerank": False},
    },
    "rerank": {
        "summary": "Rerank 사용",
        "value": {"question": "CES Foundry는 며칠 동안 운영되나?", "k": 4, "use_rerank": True},
    },
    "source_filter": {
        "summary": "문서 하나에서만 검색 (source)",
        "value": {"question": "AI 에이전트 동향", "k": 3, "use_rerank": False, "source": "samilpwc_ces2027-preview.pdf"},
    },
}
PLAIN_EXAMPLES = {
    "ces": {
        "summary": "CES 보고서 질문 (RAG 없이)",
        "value": {"question": "CES 2027 최고혁신상 중 한국이 받은 것은 몇 개이고 비중은 얼마야?"},
    },
}

SearchBody = Annotated[SearchRequest, Body(openapi_examples=ASK_EXAMPLES)]
AskBody = Annotated[AskRequest, Body(openapi_examples=ASK_EXAMPLES)]
PlainAskBody = Annotated[PlainAskRequest, Body(openapi_examples=PLAIN_EXAMPLES)]


app = FastAPI(
    title="RAG API",
    description="01_rag_offline.ipynb로 만든 벡터 저장소에서 검색하고 답변합니다.",
    lifespan=lifespan,
)


def _check_source(source: str | None) -> None:
    if source and source not in (names := list_sources()):
        raise HTTPException(
            404,
            f"문서를 찾을 수 없습니다: {source!r}. 사용할 수 있는 이름: {sorted(names)} (전체 검색은 source를 null로 두거나 생략)",
        )


def _search(req: SearchRequest) -> list[tuple[Document, float]]:
    _check_source(req.source)
    try:
        return retrieval.search(req.question, req.k, req.use_rerank, req.source)
    except retrieval.RerankError as e:
        raise HTTPException(502, str(e)) from e


def _print_context(req: SearchRequest, results: list[tuple[Document, float]]) -> None:
    """LLM에게 전달하는 컨텍스트(검색된 청크)를 서버 터미널에 출력합니다. API 응답에는 넣지 않습니다."""
    score_name = "Reranker 관련도(클수록 비슷)" if req.use_rerank else "코사인 거리(작을수록 비슷)"
    line = "=" * 80
    print(line)
    print(f"질문: {req.question}")
    print(f"k={req.k}, use_rerank={req.use_rerank}, source={req.source}")
    print(f"검색된 청크 (점수: {score_name})")
    for i, (d, score) in enumerate(results, start=1):
        print(f"  [{i}] {d.metadata['source']} p.{d.metadata['page']} | score={score:.4f}")
    print("-" * 80)
    print(generation.format_docs([d for d, _ in results]))   # LLM 프롬프트의 {context}에 들어가는 내용
    print(line, flush=True)


def _to_source_docs(results: list[tuple[Document, float]]) -> list[SourceDoc]:
    return [
        SourceDoc(source=d.metadata["source"], page=d.metadata["page"], score=score, content=d.page_content)
        for d, score in results
    ]


@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse(
        status="ok",
        chunks=sum(list_sources().values()),
        llm_model=settings.llm_model,
        embedding_model=settings.embedding_model,
        reranker_model=settings.reranker_model,
    )


@app.get("/sources", response_model=list[SourceInfo])
def sources():
    """저장된 문서 목록. 이름을 search/ask의 source 필터에 사용합니다."""
    return [SourceInfo(source=s, chunks=n) for s, n in sorted(list_sources().items())]


@app.post("/search", response_model=SearchResponse)
def search(req: SearchBody):
    """Retrieve만 수행합니다. 답변 없이 검색된 청크를 확인할 때 사용합니다."""
    results = _search(req)
    return SearchResponse(question=req.question, use_rerank=req.use_rerank, documents=_to_source_docs(results))


@app.post("/ask", response_model=AskResponse)
def ask(req: AskBody):
    """Retrieve + Generate. 검색한 청크를 근거로 답변합니다.

    응답에는 답변만 담고, 검색된 컨텍스트는 서버 터미널에 출력합니다.
    """
    results = _search(req)
    _print_context(req, results)
    answer = generation.generate(req.question, [d for d, _ in results])
    return AskResponse(question=req.question, answer=answer)


@app.post("/ask/stream")
def ask_stream(req: AskBody):
    """답변을 토큰 단위로 스트리밍합니다 (NDJSON: 한 줄에 JSON 하나).

    {"type": "token", "content": "..."} 반복 → {"type": "done"}
    검색된 컨텍스트는 응답에 넣지 않고 서버 터미널에 출력합니다.
    """
    results = _search(req)
    _print_context(req, results)
    docs = [d for d, _ in results]

    def events():
        for token in generation.generate_stream(req.question, docs):
            yield json.dumps({"type": "token", "content": token}, ensure_ascii=False) + "\n"
        yield json.dumps({"type": "done"}) + "\n"

    return StreamingResponse(events(), media_type="application/x-ndjson")


@app.post("/ask/no-rag", response_model=PlainAskResponse)
def ask_no_rag(req: PlainAskBody):
    """비교용: 문서 검색 없이 LLM에게만 묻습니다."""
    return PlainAskResponse(question=req.question, answer=generation.ask_without_rag(req.question))
