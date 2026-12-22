"""검색 품질 평가 (Hit@1, Hit@k).

실행 (2.rag_basic 폴더에서):
    uv run python -m rag_app.evaluate
    uv run python -m rag_app.evaluate --rerank --k 4
"""
import argparse

from .models import list_sources
from .retrieval import search

CES = "samilpwc_ces2027-preview.pdf"


def eval_set() -> list[tuple[str, str, set[int]]]:
    """(질문, 문서, 정답 페이지)"""
    ict = next(s for s in list_sources() if s != CES)
    return [
        ("CES 2027 최고혁신상 중 한국이 받은 것은 몇 개이고 비중은?", CES, {7, 10}),
        ("CES Foundry는 며칠 동안 운영되나?", CES, {7}),
        ("2025년 글로벌 전력 소비량은?", CES, {45}),
        ("2028년까지 AI 에이전트 오용과 관련될 기업 보안 침해 사고의 비율은?", ict, {35}),
        ("소버린 테크란 무엇인가?", ict, {35}),
        ("BCG의 ASPIRE 프레임워크를 구성하는 6개 영역은?", ict, {36}),
        ("한국은 BCG AI 성숙도 평가에서 어떤 그룹에 합류했나?", ict, {37}),
        ("테라팹은 어떤 구상인가?", ict, {43, 44}),
    ]


def evaluate(k: int = 4, use_rerank: bool = False) -> dict:
    items = eval_set()
    hit_1 = hit_k = 0
    print("(1위 / 상위 %d개)" % k)
    for q, source, pages in items:
        docs = [d for d, _ in search(q, k, use_rerank)]
        found = [d.metadata["source"] == source and d.metadata["page"] in pages for d in docs]
        hit_1 += bool(found and found[0])
        hit_k += any(found)
        print("O" if found and found[0] else "X", "O" if any(found) else "X", q)
    n = len(items)
    print(f"Hit@1 = {hit_1}/{n}, Hit@{k} = {hit_k}/{n}")
    return {"hit_1": hit_1, "hit_k": hit_k, "n": n}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="RAG 검색 품질 평가")
    parser.add_argument("--k", type=int, default=4)
    parser.add_argument("--rerank", action="store_true", help="Rerank 적용")
    args = parser.parse_args()
    evaluate(args.k, args.rerank)
