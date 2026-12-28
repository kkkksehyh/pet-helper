# 첫 반려생활 도우미: 백엔드

채팅 답변(`POST /chat`)과 할 일 체크리스트(`POST /checklist`)를 만드는 서버입니다.

## 켜 보기

파이썬 3.11 이상이 필요합니다. `main.py`가 있는 폴더에서 실행합니다.

```powershell
pip install -r requirements.txt
python -m uvicorn main:app --port 8000
```

http://localhost:8000 을 엽니다. 예전 데모 화면이 나오면 Ctrl+F5를 누릅니다. `static/index.html`을 바로 열면 채팅이 되지 않으니 꼭 서버를 켜서 열어야 합니다. 끌 때는 터미널에서 Ctrl+C를 누릅니다.

서버를 켠 뒤 법령 질문은 주제마다 처음 한 번만 몇 초 더 걸립니다. 법제처에서 조문을 받아 와 저장해 두기 때문이라, 발표 전에 한 번씩 물어봐 두면 빨라요.

## 키

`main.py` 옆에 `.env` 파일을 만들어 `OPENAI_API_KEY=내키`처럼 한 줄에 하나씩 적습니다. 윈도우 환경 변수에 넣어도 됩니다. `.env`는 깃에 올리지 않습니다. 키를 바꾸면 서버를 다시 켭니다.

| 이름 | 쓰는 곳 | 없으면 |
|---|---|---|
| `OPENAI_API_KEY` | 질문 분류와 답변 | 채팅이 "지금은 답변을 만들지 못했어요"라고만 함 |
| `HOSPITAL_API_KEY` | 동물병원 찾기 | "아직 연결되지 않았어요"라고 함 |
| `ANIMAL_API_KEY` | 구조동물 공고 (`main.py`) | 공고를 불러오지 못함 |

법령 MCP는 키가 필요 없습니다. 병원 키는 [공공데이터포털](https://www.data.go.kr/data/15154952/openapi.do)에서 활용신청을 하고 **일반 인증키(Decoding)** 를 넣은 뒤, 이렇게 확인합니다.

```powershell
python -c "from backend import chat, hospital; print(hospital.find('세종'))"
```

오류가 나면 마지막 줄의 `serviceKey=` 뒤가 내 키입니다. 그 부분을 지우고 공유하세요.

## 파일

| 파일 | 하는 일 |
|---|---|
| `backend/chat.py` | 질문을 분류하고 알맞은 자료를 찾아 답을 만듦. AI에게 주는 지시문과 모델 이름도 여기 있음 |
| `backend/law.py` | 법제처 MCP에서 조문과 과태료를 가져옴. 주제마다 볼 조문은 `TOPICS`에 정해 둠 |
| `backend/checklist.py` | 나이, 견종, 지역으로 할 일을 고름 (AI 없음) |
| `backend/hospital.py` | 세종시 동물병원 찾기 |
| `backend/rag.py` | 돌봄 자료 검색. **임시 코드**이고, 데이터·RAG 담당의 검색으로 바꿀 자리 |

건강 질문은 AI가 답을 쓰지 않고, 동물병원에 전화하라는 정해 둔 문구만 나갑니다.

## 고친 뒤 시험하기

```powershell
pip install pytest
python -m pytest tests -q
python -m tests.ask_questions
```

첫 시험은 인터넷 없이 몇 초면 끝납니다. `ask_questions`는 진짜 AI에게 85개를 묻고 채점하며, 한 번에 20원쯤 듭니다.
