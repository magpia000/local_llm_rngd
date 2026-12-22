"""Generate: 검색한 청크를 근거로 답변을 만듭니다."""
import re
from collections.abc import Iterable, Iterator

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from .models import get_llm

NOT_FOUND = "문서에서 찾을 수 없습니다."

prompt = ChatPromptTemplate.from_messages([
    ("system", f"""당신은 문서를 근거로 답하는 어시스턴트입니다.
- 아래 [문서]에 있는 내용만 사용해 한국어로 간결하게 답하세요.
- [문서]에서 답을 찾을 수 없으면 "{NOT_FOUND}"라고만 답하세요.
- 답변에 사용한 문서 번호를 [1]처럼 표시하세요. 답을 찾을 수 없을 때는 번호를 붙이지 마세요.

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


# 출처 번호 표시: [1], [1][3], [1, 3] 같은 묶음
_CITE_MARK = r"\[\s*\d+(?:\s*,\s*\d+)*\s*\]"
_CITE_GROUP = re.compile(rf"{_CITE_MARK}(?:\s*{_CITE_MARK})*")
_CITE_CHARS = set("[]0123456789, ")


def _cite_label(numbers: list[int], docs: list[Document]) -> str:
    """번호 목록을 [문서 이름 쪽] 형식으로 바꿉니다. 예: [samilpwc_ces2027-preview.pdf 7, 10쪽]"""
    pages: dict[str, list[int]] = {}
    for n in numbers:
        d = docs[n - 1]
        page_list = pages.setdefault(d.metadata["source"], [])
        if d.metadata["page"] not in page_list:
            page_list.append(d.metadata["page"])
    return "".join(
        f"[{source} {', '.join(map(str, sorted(page_list)))}쪽]" for source, page_list in pages.items()
    )


def _is_not_found(text: str) -> bool:
    """출처 표시를 뺀 답변이 "문서에서 찾을 수 없습니다."뿐인지 확인합니다."""
    return _CITE_GROUP.sub("", text).strip() == NOT_FOUND


def add_citations(answer: str, docs: list[Document], before: str = "") -> str:
    """LLM이 쓴 청크 번호([1])를 실제 문서 이름과 쪽 번호로 바꿉니다.

    번호는 format_docs()에서 붙인 청크 순서이므로 코드로 정확하게 바꿀 수 있습니다.
    - 범위를 벗어난 번호가 있으면 그 묶음은 그대로 둡니다.
    - "문서에서 찾을 수 없습니다." 뒤에 붙은 번호는 근거가 아니므로 지웁니다.
      (검색은 항상 청크 k개를 가져오므로, 엉뚱한 질문에도 LLM이 번호를 붙이는 경우가 있습니다)
    before: 스트리밍에서 이미 보낸 앞부분 (찾을 수 없음 판단에 사용)
    """
    def replace(match: re.Match) -> str:
        if _is_not_found(before + answer[:match.start()]):
            return ""
        numbers = [int(n) for n in re.findall(r"\d+", match.group())]
        if not all(1 <= n <= len(docs) for n in numbers):
            return match.group()
        return _cite_label(numbers, docs)

    return _CITE_GROUP.sub(replace, answer)


def add_citations_stream(tokens: Iterable[str], docs: list[Document]) -> Iterator[str]:
    """스트리밍용 add_citations. "[1]"이 "[", "1", "]"처럼 나뉘어 올 수 있으므로,
    출처 표시가 될 수 있는 끝부분은 다음 토큰이 올 때까지 보내지 않고 기다립니다."""
    buffer = ""
    sent = ""                      # 이미 보낸 답변
    for token in tokens:
        buffer += token
        # 끝에서부터 출처 표시에 쓰이는 문자만 이어진 구간을 찾습니다
        start = len(buffer)
        while start > 0 and buffer[start - 1] in _CITE_CHARS:
            start -= 1
        bracket = buffer.find("[", start)
        if bracket == -1:          # 출처 표시가 진행 중이 아니면 모두 보냅니다
            hold = len(buffer)
        else:                      # "[" 부터는 다음 토큰을 기다립니다
            hold = bracket
        if hold:
            chunk = add_citations(buffer[:hold], docs, before=sent)
            sent += chunk
            buffer = buffer[hold:]
            yield chunk
    if buffer:
        yield add_citations(buffer, docs, before=sent)


def _chain():
    return prompt | get_llm() | StrOutputParser()


def generate(question: str, docs: list[Document]) -> str:
    answer = _chain().invoke({"context": format_docs(docs), "question": question})
    return add_citations(answer, docs).strip()


def generate_stream(question: str, docs: list[Document]) -> Iterator[str]:
    tokens = _chain().stream({"context": format_docs(docs), "question": question})
    yield from add_citations_stream(tokens, docs)


def ask_without_rag(question: str) -> str:
    """비교용: 문서 없이 LLM에게만 묻습니다."""
    return get_llm().invoke(question).content.strip()
