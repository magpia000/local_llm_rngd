# LangChain · RAG · LangGraph 실습 (Furiosa RNGD)

Furiosa RNGD endpoint의 LLM으로 LangChain, RAG, LangGraph를 차례로 실습합니다.
이 문서는 환경 설정 방법과 실습 순서를 설명합니다. (Windows PowerShell 기준)

| 폴더 | 배우는 내용 |
|---|---|
| `1.langchain_basic` | LLM 호출, 프롬프트, 체인, Tool, Agent |
| `2.rag_basic` | PDF 문서를 검색해 답하는 RAG |
| `3.langgraph_basic` | 그래프로 만드는 챗봇, Agent, 뉴스 검색 에이전트 |

## 1. 준비물

- [VS Code](https://code.visualstudio.com/)와 확장 프로그램 **Python**, **Jupyter**
- [uv](https://docs.astral.sh/uv/) (Python과 라이브러리 관리 도구)
- RNGD endpoint 주소, API 키, 모델 이름
- [Tavily](https://www.tavily.com/) API 키 (`3.langgraph_basic`의 07번 실습에서만 사용)

uv가 없다면 PowerShell에서 설치한 뒤 터미널을 새로 엽니다.

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
uv --version
```

## 2. 가상환경과 라이브러리 설치

두 가지 방법 중 **하나만** 선택합니다.

| 방법 | 이런 경우에 사용 |
|---|---|
| 방법 1. `uv init` + `uv add` | 빈 폴더에서 프로젝트를 처음부터 만들 때 |
| 방법 2. `uv sync` | `pyproject.toml`이 들어 있는 이 프로젝트를 받았을 때 |

### 방법 1. 처음부터 직접 만들기 (`uv init` + `uv add`)

새로 만든 빈 폴더에서 실행합니다.

```powershell
uv init --bare --python 3.12
uv python pin 3.12
uv add langchain langchain-openai langchain-text-splitters langchain-chroma pymupdf langgraph langchain-tavily grandalf python-dotenv ipykernel
```

- `uv init`: 프로젝트 설정 파일인 `pyproject.toml`을 만듭니다.
- `uv python pin`: 사용할 Python 버전을 3.12로 고정합니다.
- `uv add`: `.venv` 가상환경을 만들고 라이브러리를 설치한 뒤, 그 목록을 `pyproject.toml`과 `uv.lock`에 기록합니다.

`pyproject.toml`이 이미 있는 폴더에서는 `uv init`이 오류를 냅니다. 이때는 방법 2를 사용합니다.

빈 폴더에는 실습 파일이 없으므로, 설치한 뒤 실습 폴더(`1.langchain_basic` 등)를 이 폴더로 복사합니다.

### 방법 2. 받은 프로젝트 그대로 설치하기 (`uv sync`)

`pyproject.toml`과 `uv.lock`이 있는 프로젝트 루트 폴더에서 실행합니다.

```powershell
uv sync
```

`uv.lock`에 기록된 버전으로 `.venv`에 라이브러리를 설치합니다. 모두 같은 버전을 사용하게 되므로 수업에서는 이 방법이 편리합니다.

두 방법 모두 Python 3.12가 없으면 uv가 자동으로 내려받습니다.

### 설치되는 라이브러리

| 라이브러리 | 용도 |
|---|---|
| `langchain` | LangChain 기본 기능, Agent |
| `langchain-openai` | `ChatOpenAI`로 RNGD endpoint 호출 |
| `langchain-text-splitters` | 문서를 청크로 나누기 |
| `langchain-chroma` | 벡터 저장소 (Chroma) |
| `pymupdf` | PDF 읽기 |
| `langgraph` | 그래프 기반 워크플로와 Agent |
| `langchain-tavily` | Tavily 웹 검색 |
| `grandalf` | 그래프 구조를 텍스트로 출력 |
| `python-dotenv` | `.env` 파일 읽기 |
| `ipykernel` | VS Code에서 노트북 실행 |

### 설치 확인

설치를 확인합니다. `OK`가 나오면 정상입니다.

```powershell
uv run python -c "import langchain, langchain_openai, langchain_chroma, pymupdf, langgraph, langchain_tavily, dotenv, ipykernel; print('OK')"
```

## 3. `.env` 파일 만들기

프로젝트 루트에서 `.env_example`을 복사해 `.env`를 만듭니다. 이미 `.env`가 있다면 덮어쓰지 말고 값만 수정합니다. 방법 1로 만들어 `.env_example`이 없다면 `.env` 파일을 새로 만들어 아래 내용을 입력합니다.

```powershell
Copy-Item .env_example .env
```

`.env`를 열어 발급받은 값을 입력합니다.

```dotenv
RNGD_BASE_URL=https://endpoint.access.furiosa.dev/v1
RNGD_API_KEY=발급받은_API_키
RNGD_MODEL=furiosa-ai/Qwen3-30B-A3B-FP8
TAVILY_API_KEY=발급받은_Tavily_API_키
```

- `RNGD_BASE_URL`은 `/v1`까지만 입력합니다. `/chat/completions`는 붙이지 않습니다.
- 모델을 바꾸려면 `RNGD_MODEL` 값만 수정합니다. 예: `furiosa-ai/gpt-oss-120b`
- RAG 실습의 임베딩 모델과 Reranker 모델은 노트북 안에 지정되어 있어 `.env`에 추가할 값이 없습니다.
- `TAVILY_API_KEY`는 07번 실습을 할 때만 필요합니다.
- `.env`에는 API 키가 들어 있으므로 공유하거나 Git에 올리지 않습니다. `.gitignore`에 `.env`가 이미 등록되어 있습니다. 실제 키를 `.env_example`에 적지 않도록 주의합니다.

## 4. 노트북 실행하기

1. VS Code에서 **프로젝트 루트 폴더**를 엽니다.
2. `1.langchain_basic/01_openai_test.ipynb`를 엽니다.
3. 오른쪽 위 **커널 선택** → **Python 환경** → `.venv`를 선택합니다.
4. **모두 실행**을 누릅니다. 모델의 답변이 출력되면 설정이 끝난 것입니다.

`.env`를 수정했다면 커널을 다시 시작한 뒤 실행합니다.

## 5. 실습 순서

폴더 번호와 파일 번호 순서대로 진행합니다.

### 1.langchain_basic - LangChain 기초

| 파일 | 내용 |
|---|---|
| `01_openai_test.ipynb` | RNGD endpoint 연결 테스트 |
| `02_chat_model.ipynb` | Chat Model 호출 |
| `03_prompt_message.ipynb` | PromptTemplate과 Message |
| `04_output_parser.ipynb` | Output Parser |
| `05_runnable.ipynb` | Runnable 기본 조합 (LCEL) |
| `06_tool.ipynb` | Tool 정의 |
| `07_agent.ipynb` | Agent 기본 실습 |
| `08_prompt_engineering.ipynb` | 프롬프트 엔지니어링 |
| `09_practice.ipynb` | 종합 실습 문제: 쇼핑몰 고객센터 AI 만들기 (5문제 + 도전 문제) |
| `09_practice_solution.ipynb` | 09번 정답 예시 |

09번은 먼저 스스로 풀어 봅니다. 문제마다 힌트와 결과를 점검하는 확인 셀이 있습니다. 정답 예시의 `# [문제]` 주석은 문제지의 빈칸이고, 바로 아래가 정답 코드입니다.

### 2.rag_basic - RAG 핵심

| 파일 | 내용 |
|---|---|
| `01_rag_offline.ipynb` | 오프라인 작업(인덱싱): PDF 읽기, 청크 나누기, 임베딩, 벡터 저장 |
| `02_rag_online.ipynb` | 온라인 작업: 벡터 저장소 불러오기, 검색, 답변 생성, 검색 품질 평가, Rerank |

- `data/` 폴더의 PDF 2개(CES 2027 전망, 과학기술·ICT 정책 동향)를 사용합니다.
- 임베딩은 `furiosa-ai/Qwen3-Embedding-8B`, 재정렬은 `furiosa-ai/Qwen3-Reranker-8B`를 사용합니다.
- `01_rag_offline.ipynb`를 먼저 실행해야 합니다. 이 노트북이 만든 벡터 저장소(`chroma_db/`)를 `02_rag_online.ipynb`가 불러와 사용합니다.

#### `rag_app/` - RAG 백엔드 API (FastAPI)

`02_rag_online.ipynb`의 온라인 작업(검색, 답변 생성, Rerank, 평가)을 모듈로 나눠 API로 만든 것입니다. `01_rag_offline.ipynb`로 벡터 저장소를 먼저 만들어야 합니다.

| 파일 | 내용 |
|---|---|
| `config.py` | `.env`와 모델 이름, 벡터 저장소 경로 등 설정 |
| `models.py` | LLM, 임베딩, 벡터 저장소 연결 |
| `retrieval.py` | 벡터 검색, 문서 필터, Rerank |
| `generation.py` | 프롬프트와 답변 생성 (일반, 스트리밍) |
| `schemas.py` | API 요청/응답 형식 |
| `main.py` | FastAPI 앱 |
| `evaluate.py` | 검색 품질 평가 (Hit@1, Hit@k) |

```bash
cd 2.rag_basic
uv run uvicorn rag_app.main:app --reload   # http://127.0.0.1:8000/docs 에서 API 시험
uv run python -m rag_app.evaluate --rerank  # 검색 품질 평가
```

| API | 설명 |
|---|---|
| `GET /health` | 상태, 저장된 청크 수, 모델 이름 |
| `GET /sources` | 저장된 문서 목록 |
| `POST /search` | 검색만 수행 (`question`, `k`, `use_rerank`, `source`) |
| `POST /ask` | 검색 + 답변 생성, 근거 청크 포함 |
| `POST /ask/stream` | 답변을 토큰 단위로 스트리밍 (NDJSON) |
| `POST /ask/no-rag` | 비교용: 검색 없이 LLM에게만 질문 |

### 3.langgraph_basic - LangGraph 기초

| 파일 | 내용 |
|---|---|
| `01_langgraph_concept.ipynb` | LangGraph 개념과 첫 번째 그래프 |
| `02_langgraph_state.ipynb` | State와 업데이트 규칙 |
| `03_langgraph_node_edge.ipynb` | Node와 Edge, 순차 실행과 병렬 실행 |
| `04_langgraph_conditional_edge.ipynb` | 조건부 Edge와 반복(Loop) |
| `05_langgraph_llm_chatbot.ipynb` | 대화를 기억하는 LLM 챗봇 |
| `06_langgraph_tool_agent.ipynb` | Tool을 사용하는 ReAct Agent |
| `07-1_langgraph_tavily_search_basic.ipynb` | Tavily 검색 노드 만들기 |
| `07-2_langgraph_tavily_report_pipeline.ipynb` | 검색 결과를 뉴스 리포트로 정리하기 |
| `07-3_langgraph_tavily_advanced_loop.ipynb` | 검증과 재검색 루프 추가하기 |
| `07-4_langgraph_tavily_summary_loop.ipynb` | 기사별 요약을 추가한 뉴스 에이전트 |

- 07번 실습은 2027년 AI 트렌드를 주제로 웹을 검색합니다. `TAVILY_API_KEY`가 필요하고, 검색 결과는 실행할 때마다 달라질 수 있습니다.
- 검색 결과가 충분하면 재검색 없이 바로 리포트를 작성합니다.
- 그래프 그림은 외부 서비스(mermaid.ink)로 그리므로 인터넷 연결이 필요합니다.

### 참고

LLM을 사용하는 노트북은 모두 `.env`에 설정한 RNGD 모델을 호출합니다. 모델이 생성하는 답변은 실행할 때마다 조금씩 다를 수 있습니다.

## 6. 문제 해결

| 증상 | 해결 방법 |
|---|---|
| `ModuleNotFoundError` | 커널이 이 프로젝트의 `.venv`인지 확인하고, `uv sync`를 다시 실행합니다. |
| `KeyError: 'RNGD_...'` 또는 `.env 파일에 값을 입력하세요` | `.env`가 프로젝트 루트에 있는지, 값이 모두 입력되었는지 확인합니다. |
| `401` 인증 오류 | `RNGD_API_KEY` 값을 확인합니다. |
| `404` 오류 | `RNGD_BASE_URL`이 `/v1`로 끝나는지, `RNGD_MODEL` 이름이 정확한지 확인합니다. |
| 07번 실습에서 Tavily 관련 오류 | `.env`의 `TAVILY_API_KEY` 값을 확인하고 커널을 다시 시작합니다. |
| 그래프 그림이 나오지 않음 | 외부 그림 서비스가 응답하지 않는 경우입니다. 잠시 후 그 셀만 다시 실행합니다. 그래프 실행에는 영향이 없습니다. |
| 노트북에 `.venv`가 보이지 않음 | 프로젝트 루트 폴더를 열었는지 확인하고 VS Code를 다시 시작합니다. |
