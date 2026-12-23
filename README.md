# LangChain · RAG · LangGraph 실습 (Furiosa RNGD)

Furiosa RNGD endpoint의 LLM으로 LangChain, RAG, LangGraph를 차례로 실습합니다.
이 문서는 환경 설정 방법과 실습 순서를 설명합니다. (Windows PowerShell 기준)

| 폴더 | 배우는 내용 |
|---|---|
| `1.langchain_basic` | LLM 호출, 프롬프트, 체인, Tool, Agent |
| `2.rag_basic` | PDF 문서를 검색해 답하는 RAG, RAG를 FastAPI 서비스로 만들기 |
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
uv add langchain langchain-openai langchain-text-splitters langchain-chroma pymupdf langgraph langchain-tavily grandalf python-dotenv ipykernel "fastapi[standard]" "uvicorn[standard]"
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
| `fastapi[standard]` | RAG를 API 서비스로 만들기 (`2.rag_basic/rag_app`) |
| `uvicorn[standard]` | FastAPI 앱을 실행하는 웹 서버 |

### 설치 확인

설치를 확인합니다. `OK`가 나오면 정상입니다.

```powershell
uv run python -c "import langchain, langchain_openai, langchain_chroma, pymupdf, langgraph, langchain_tavily, dotenv, ipykernel, fastapi, uvicorn; print('OK')"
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

#### `rag_app/` - RAG를 FastAPI 서비스로 만들기

`02_rag_online.ipynb`의 온라인 작업(검색, Rerank, 답변 생성, 평가)을 Python 모듈로 나누고, FastAPI로 HTTP API를 만든 것입니다. 노트북에서는 셀을 직접 실행했다면, 여기서는 웹 서버를 띄워 두고 다른 프로그램(웹 화면, 챗봇 등)이 요청을 보내 답변을 받습니다.

**모듈 구성**

| 파일 | 내용 |
|---|---|
| `config.py` | `.env`를 읽고 모델 이름, 벡터 저장소 경로, 기본 검색 개수(`k=4`), Rerank 후보 수(20) 등을 설정 |
| `models.py` | LLM, 임베딩 모델, 벡터 저장소 연결 (`@lru_cache`로 한 번만 만들고 재사용) |
| `retrieval.py` | Retrieve: 벡터 검색, 문서 필터, Rerank |
| `generation.py` | Generate: 프롬프트와 답변 생성 (일반, 스트리밍, 검색 없는 비교용) |
| `schemas.py` | API 요청/응답 형식 (Pydantic 모델) |
| `main.py` | FastAPI 앱과 API 경로(endpoint) |
| `evaluate.py` | 검색 품질 평가 (Hit@1, Hit@k) |

요청 하나는 `main.py` → `retrieval.py`(검색) → `generation.py`(답변) 순서로 처리됩니다. 노트북 셀과 비교하면 다음과 같습니다.

| `02_rag_online.ipynb` | `rag_app/` |
|---|---|
| 환경 변수, 모델 이름 셀 | `config.py` |
| `ChatOpenAI`, `OpenAIEmbeddings`, `Chroma` 객체 만들기 | `models.py` |
| 벡터 검색, Rerank 셀 | `retrieval.py` |
| 프롬프트, 체인, 답변 생성 셀 | `generation.py` |
| 검색 품질 평가 셀 | `evaluate.py` |

**서버 실행**

`01_rag_offline.ipynb`로 벡터 저장소(`chroma_db/`)를 먼저 만들어야 합니다. 벡터 저장소가 비어 있으면 서버가 시작할 때 오류를 내고 멈춥니다. `.env`는 프로젝트 루트의 파일을 그대로 사용합니다.

```powershell
cd 2.rag_basic
uv run uvicorn rag_app.main:app --reload
```

- `rag_app.main:app`은 `rag_app/main.py` 안의 `app` 객체를 실행하라는 뜻입니다. 반드시 `2.rag_basic` 폴더에서 실행합니다.
- `--reload`를 붙이면 코드를 수정할 때 서버가 자동으로 다시 시작됩니다.
- 서버를 멈추려면 터미널에서 `Ctrl+C`를 누릅니다.

브라우저에서 http://127.0.0.1:8000/docs 를 열면 API 문서(Swagger UI)가 나옵니다. API를 고르고 **Try it out** → **Execute**를 누르면 브라우저에서 바로 시험할 수 있습니다.

**API 목록**

| API | 설명 |
|---|---|
| `GET /health` | 서버 상태, 저장된 청크 수, 사용 중인 모델 이름 |
| `GET /sources` | 저장된 문서 이름과 문서별 청크 수 |
| `POST /search` | 검색만 수행하고 청크를 돌려줌 (답변 생성 없음) |
| `POST /ask` | 검색 + 답변 생성. 응답에는 답변만 담고, 검색된 컨텍스트는 서버 터미널에 출력 |
| `POST /ask/stream` | `/ask`와 같지만 답변을 토큰 단위로 스트리밍 (NDJSON). 컨텍스트는 서버 터미널에 출력 |
| `POST /ask/no-rag` | 비교용: 검색 없이 LLM에게만 질문 |

`/search`, `/ask`, `/ask/stream`의 요청 항목입니다. `/ask/no-rag`는 `question`만 받습니다.

| 항목 | 기본값 | 설명 |
|---|---|---|
| `question` | (필수) | 질문 |
| `k` | `4` | 가져올 청크 수 (1~20) |
| `use_rerank` | `false` | `true`면 벡터 검색으로 후보 20개를 가져온 뒤 Reranker로 재정렬해 상위 `k`개 사용 |
| `source` | `null` | 이 문서 안에서만 검색. `GET /sources`에 나오는 이름을 사용 |

`/ask`의 응답은 `question`과 `answer`뿐입니다. 답변 끝의 출처는 `[samilpwc_ces2027-preview.pdf 7, 10쪽]`처럼 문서 이름과 쪽 번호로 표시됩니다. LLM은 프롬프트 규칙에 따라 청크 번호(`[1]`)를 적고, 코드(`generation.add_citations`)가 그 번호를 실제 문서 이름과 쪽으로 바꿉니다. LLM에게 전달한 컨텍스트(검색된 청크)는 응답에 넣지 않고, **서버를 실행한 터미널**에 다음처럼 출력합니다. 답변이 이상하면 이 출력을 보고 검색이 제대로 되었는지 확인합니다.

```text
================================================================================
질문: 가트너는 2028년까지 기업 보안 침해 사고의 몇 %가 AI 에이전트 오용과 관련될 것으로 예측했어?
k=4, use_rerank=False, source=None
검색된 청크 (점수: 코사인 거리(작을수록 비슷))
  [1] 과학기술_ICT+정책·기술동향+322호.pdf p.35 | score=0.2939
  [2] 과학기술_ICT+정책·기술동향+322호.pdf p.33 | score=0.4195
  ...
--------------------------------------------------------------------------------
[1] (출처: 과학기술_ICT+정책·기술동향+322호.pdf, 35쪽)
(LLM 프롬프트의 {context}에 들어간 청크 내용)
...
================================================================================
```

청크 내용까지 API 응답으로 받아야 한다면 `/search`를 사용합니다. `/search` 응답의 `documents`에는 청크마다 `source`(문서), `page`(쪽), `score`, `content`가 들어 있습니다. `score`는 `use_rerank`에 따라 뜻이 다릅니다.

- `use_rerank: false` → 코사인 거리. **작을수록** 질문과 비슷합니다.
- `use_rerank: true` → Reranker 관련도. **클수록** 질문과 비슷합니다.

**PowerShell에서 호출하기**

서버를 켠 터미널은 그대로 두고, 새 터미널에서 실행합니다.

```powershell
# 상태와 문서 목록
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8000/sources

# 검색 + 답변 (Rerank 사용)
$body = @{ question = "CES 2027 최고혁신상 중 한국이 받은 것은 몇 개이고 비중은 얼마야?"; k = 4; use_rerank = $true } | ConvertTo-Json
$res = Invoke-RestMethod http://127.0.0.1:8000/ask -Method Post -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($body))
$res.answer   # 검색된 컨텍스트는 서버 터미널에서 확인
```

한글이 깨지지 않도록 본문을 UTF-8 바이트로 바꿔 보냅니다.

**스트리밍 응답 형식 (`/ask/stream`)**

한 줄에 JSON 하나씩(NDJSON) 차례로 보냅니다. 답변 토큰을 만들어지는 대로 보내고, 끝나면 `done`을 보냅니다. 검색된 컨텍스트는 `/ask`처럼 서버 터미널에 출력합니다.

```text
{"type": "token", "content": "한국은"}
{"type": "token", "content": " ..."}
{"type": "done"}
```

Swagger UI는 스트림을 모두 받은 뒤 한꺼번에 보여 주므로, 토큰이 나뉘어 오는 모습은 `curl.exe -N`으로 확인합니다.

```powershell
[IO.File]::WriteAllText("$PWD\q.json", '{"question": "CES Foundry는 며칠 동안 운영되나?"}')   # UTF-8로 저장
curl.exe -N -X POST http://127.0.0.1:8000/ask/stream -H "Content-Type: application/json" --data-binary "@q.json"
```

**검색 품질 평가**

질문 8개와 정답 페이지로 검색 품질을 측정합니다. 서버를 켜지 않아도 실행할 수 있습니다.

```powershell
cd 2.rag_basic
uv run python -m rag_app.evaluate           # 벡터 검색만
uv run python -m rag_app.evaluate --rerank  # Rerank 적용
uv run python -m rag_app.evaluate --rerank --k 8
```

- `Hit@1`: 1위 청크가 정답 페이지인 질문 수
- `Hit@k`: 상위 `k`개 안에 정답 페이지가 있는 질문 수

두 결과를 비교해 Rerank가 검색 순위를 얼마나 개선하는지 확인합니다.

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
| `uvicorn` 실행 시 `벡터 저장소가 비어 있습니다` | `01_rag_offline.ipynb`를 먼저 끝까지 실행해 `2.rag_basic/chroma_db/`를 만듭니다. |
| `uvicorn` 실행 시 `No module named 'rag_app'` | `2.rag_basic` 폴더로 이동한 뒤 실행합니다. |
| 서버 실행 시 포트 `8000`이 이미 사용 중 | 이미 켜 둔 서버를 `Ctrl+C`로 끄거나, `--port 8001`처럼 다른 포트를 지정합니다. |
| API 호출 시 `502` 오류 (`Rerank 요청 실패`) | Reranker 호출이 실패한 경우입니다. `use_rerank`를 `false`로 두고 다시 시도하거나 잠시 후 다시 요청합니다. |
| API 호출 시 `404` (`문서를 찾을 수 없습니다`) | `source` 값을 `GET /sources`에 나오는 이름과 똑같이 입력합니다. 전체 문서에서 검색하려면 `source`를 빼거나 `null`로 둡니다. (Swagger UI가 `"source": "string"`을 채워 넣었다면 지웁니다.) |
| 노트북에 `.venv`가 보이지 않음 | 프로젝트 루트 폴더를 열었는지 확인하고 VS Code를 다시 시작합니다. |
