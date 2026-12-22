"""RAG 온라인 작업 API (02_rag_online.ipynb를 모듈화).

실행 (2.rag_basic 폴더에서):
    uv run uvicorn rag_app.main:app --reload
문서: http://127.0.0.1:8000/docs
"""
import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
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


app = FastAPI(
    title="RAG API",
    description="01_rag_offline.ipynb로 만든 벡터 저장소에서 검색하고 답변합니다.",
    lifespan=lifespan,
)


def _check_source(source: str | None) -> None:
    if source and source not in list_sources():
        raise HTTPException(404, f"문서를 찾을 수 없습니다: {source}")


def _search(req: SearchRequest) -> list[tuple[Document, float]]:
    _check_source(req.source)
    try:
        return retrieval.search(req.question, req.k, req.use_rerank, req.source)
    except retrieval.RerankError as e:
        raise HTTPException(502, str(e)) from e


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
def search(req: SearchRequest):
    """Retrieve만 수행합니다. 답변 없이 검색된 청크를 확인할 때 사용합니다."""
    results = _search(req)
    return SearchResponse(question=req.question, use_rerank=req.use_rerank, documents=_to_source_docs(results))


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    """Retrieve + Generate. 검색한 청크를 근거로 답변합니다."""
    results = _search(req)
    answer = generation.generate(req.question, [d for d, _ in results])
    return AskResponse(
        question=req.question,
        use_rerank=req.use_rerank,
        answer=answer,
        documents=_to_source_docs(results),
    )


@app.post("/ask/stream")
def ask_stream(req: AskRequest):
    """답변을 토큰 단위로 스트리밍합니다 (NDJSON: 한 줄에 JSON 하나).

    {"type": "sources", "documents": [...]} → {"type": "token", "content": "..."} 반복 → {"type": "done"}
    """
    results = _search(req)
    docs = [d for d, _ in results]

    def events():
        sources_event = {"type": "sources", "documents": [s.model_dump() for s in _to_source_docs(results)]}
        yield json.dumps(sources_event, ensure_ascii=False) + "\n"
        for token in generation.generate_stream(req.question, docs):
            yield json.dumps({"type": "token", "content": token}, ensure_ascii=False) + "\n"
        yield json.dumps({"type": "done"}) + "\n"

    return StreamingResponse(events(), media_type="application/x-ndjson")


@app.post("/ask/no-rag", response_model=PlainAskResponse)
def ask_no_rag(req: PlainAskRequest):
    """비교용: 문서 검색 없이 LLM에게만 묻습니다."""
    return PlainAskResponse(question=req.question, answer=generation.ask_without_rag(req.question))
