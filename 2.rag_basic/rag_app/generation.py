"""Generate: 검색한 청크를 근거로 답변을 만듭니다."""
from collections.abc import Iterator

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from .models import get_llm

NOT_FOUND = "문서에서 찾을 수 없습니다."

prompt = ChatPromptTemplate.from_messages([
    ("system", f"""당신은 문서를 근거로 답하는 어시스턴트입니다.
- 아래 [문서]에 있는 내용만 사용해 한국어로 간결하게 답하세요.
- [문서]에서 답을 찾을 수 없으면 "{NOT_FOUND}"라고만 답하세요.
- 답변에 사용한 문서 번호를 [1]처럼 표시하세요.

[문서]
{{context}}"""),
    ("human", "{question}"),
])


def format_docs(docs: list[Document]) -> str:
    """청크들을 번호와 출처가 붙은 하나의 문자열로 합칩니다."""
    return "\n\n".join(
        f"[{i}] (출처: {d.metadata['source']}, {d.metadata['page']}쪽)\n{d.page_content}"
        for i, d in enumerate(docs, start=1)
    )


def _chain():
    return prompt | get_llm() | StrOutputParser()


def generate(question: str, docs: list[Document]) -> str:
    return _chain().invoke({"context": format_docs(docs), "question": question}).strip()


def generate_stream(question: str, docs: list[Document]) -> Iterator[str]:
    yield from _chain().stream({"context": format_docs(docs), "question": question})


def ask_without_rag(question: str) -> str:
    """비교용: 문서 없이 LLM에게만 묻습니다."""
    return get_llm().invoke(question).content.strip()
