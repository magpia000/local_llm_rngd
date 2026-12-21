# LangChain · LangGraph 실습 (Furiosa RNGD)

Furiosa RNGD endpoint의 LLM으로 LangChain과 LangGraph를 실습합니다.
이 문서는 `1.langchain_basic` 폴더를 실습하기 위한 환경 설정 방법을 설명합니다. (Windows PowerShell 기준)

## 1. 준비물

- [VS Code](https://code.visualstudio.com/)와 확장 프로그램 **Python**, **Jupyter**
- [uv](https://docs.astral.sh/uv/) (Python과 라이브러리 관리 도구)
- RNGD endpoint 주소, API 키, 모델 이름

uv가 없다면 PowerShell에서 설치한 뒤 터미널을 새로 엽니다.

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
uv --version
```

## 2. 가상환경과 라이브러리 설치

`pyproject.toml`이 있는 프로젝트 루트 폴더에서 실행합니다.

```powershell
uv sync
```

`.venv` 폴더가 만들어지고 필요한 라이브러리가 모두 설치됩니다. Python 3.12가 없으면 uv가 자동으로 내려받습니다.

| 라이브러리 | 용도 |
|---|---|
| `langchain` | LangChain 기본 기능, Agent |
| `langchain-openai` | `ChatOpenAI`로 RNGD endpoint 호출 |
| `python-dotenv` | `.env` 파일 읽기 |
| `ipykernel` | VS Code에서 노트북 실행 |

설치를 확인합니다. `OK`가 나오면 정상입니다.

```powershell
uv run python -c "import langchain, langchain_openai, dotenv, ipykernel; print('OK')"
```

<details>
<summary>참고: 빈 폴더에서 프로젝트를 처음부터 만드는 방법</summary>

이미 `pyproject.toml`이 있다면 필요 없습니다.

```powershell
uv init --bare --python 3.12
uv python pin 3.12
uv add langchain langchain-openai python-dotenv ipykernel
```

</details>

## 3. `.env` 파일 만들기

프로젝트 루트에 `.env` 파일을 만들고 값을 입력합니다.

```dotenv
RNGD_BASE_URL=https://endpoint.access.furiosa.dev/v1
RNGD_API_KEY=발급받은_API_키
RNGD_MODEL=furiosa-ai/Qwen3-30B-A3B-FP8
```

- `RNGD_BASE_URL`은 `/v1`까지만 입력합니다. `/chat/completions`는 붙이지 않습니다.
- 모델을 바꾸려면 `RNGD_MODEL` 값만 수정합니다. 예: `furiosa-ai/gpt-oss-120b`
- `.env`에는 API 키가 들어 있으므로 공유하거나 Git에 올리지 않습니다. Git을 사용한다면 `.gitignore`에 `.env`와 `.venv/`를 추가합니다.

## 4. 노트북 실행하기

1. VS Code에서 **프로젝트 루트 폴더**를 엽니다.
2. `1.langchain_basic/01_openai_test.ipynb`를 엽니다.
3. 오른쪽 위 **커널 선택** → **Python 환경** → `.venv`를 선택합니다.
4. **모두 실행**을 누릅니다. 모델의 답변이 출력되면 설정이 끝난 것입니다.

`.env`를 수정했다면 커널을 다시 시작한 뒤 실행합니다.

## 5. 실습 순서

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

모든 노트북은 `.env`에 설정한 RNGD 모델을 사용합니다. 모델이 생성하는 답변은 실행할 때마다 조금씩 다를 수 있습니다.

## 6. 문제 해결

| 증상 | 해결 방법 |
|---|---|
| `ModuleNotFoundError` | 커널이 이 프로젝트의 `.venv`인지 확인하고, `uv sync`를 다시 실행합니다. |
| `KeyError: 'RNGD_...'` 또는 `.env 파일에 값을 입력하세요` | `.env`가 프로젝트 루트에 있는지, 값이 모두 입력되었는지 확인합니다. |
| `401` 인증 오류 | `RNGD_API_KEY` 값을 확인합니다. |
| `404` 오류 | `RNGD_BASE_URL`이 `/v1`로 끝나는지, `RNGD_MODEL` 이름이 정확한지 확인합니다. |
| 노트북에 `.venv`가 보이지 않음 | 프로젝트 루트 폴더를 열었는지 확인하고 VS Code를 다시 시작합니다. |
