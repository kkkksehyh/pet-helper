# 첫 반려생활 도우미: 백엔드

채팅 답변(`POST /chat`)과 할 일 체크리스트(`POST /checklist`)를 만드는 서버입니다.

## 켜 보기

파이썬 3.11 이상이 필요합니다.

```powershell
pip install -r requirements.txt
python run.py
```

http://localhost:8001 을 엽니다. 옆에 `first_pet` 폴더가 있으면 그 화면에 연결되고, 없으면 http://localhost:8001/docs 에서 시험할 수 있어요. 구조동물 공고는 `first_pet/main.py`에 있어서 여기서는 나오지 않습니다.

서버를 켠 뒤 법령 질문은 주제마다 처음 한 번만 몇 초 더 걸립니다. 법제처에서 조문을 받아 와 저장해 두기 때문이라, 발표 전에 한 번씩 물어봐 두면 빨라요.

## 키

`run.py` 옆에(합친 뒤에는 `main.py` 옆에) `.env` 파일을 만들어 `OPENAI_API_KEY=내키`처럼 한 줄에 하나씩 적거나, 윈도우 환경 변수에 넣습니다. `pet_helper/.env`에만 있는 키는 `run.py`가 읽지 못합니다. `.env`는 깃에 올리지 않습니다.

| 이름 | 쓰는 곳 | 없으면 |
|---|---|---|
| `OPENAI_API_KEY` | 질문 분류와 답변 | 채팅이 "지금은 답변을 만들지 못했어요"라고만 함 |
| `HOSPITAL_API_KEY` | 동물병원 찾기 | "아직 연결되지 않았어요"라고 함 |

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

## 팀 저장소에 합치기

1. `backend` 폴더와 `tests` 폴더를 `main.py` 옆에 복사합니다. 팀 저장소에 `.gitignore`가 없으면 그것도 복사합니다(없으면 키가 든 `.env`가 깃에 올라갈 수 있어요). `run.py`는 옮기지 않습니다.
# 완료됨
2. `main.py`의 `app = FastAPI()` **바로 아래**에 두 줄을 넣습니다. 맨 끝의 `app.mount("/", ...)`보다 아래에 넣으면 채팅이 405 오류가 납니다.
   ```python
   from backend.chat import router
   app.include_router(router)
   ```
# 완료됨
3. `requirements.txt`에 `openai`와 `mcp>=2.4`를 더합니다. 팀원은 모두 `pip install -r requirements.txt`를 다시 해야 서버가 켜지고, 채팅까지 쓰려면 각자 키도 넣어야 합니다.
# 완료됨
4. 화면 담당과 함께 `static/api.js` 첫 줄의 `MOCK=true`를 `MOCK=false`로 바꾸고, 브라우저에서 Ctrl+F5를 누릅니다(그냥 새로고침하면 예전 데모가 계속 나올 수 있어요). 데모에서 할 일을 체크했다면 '정보 지우기'도 한 번 누릅니다. 이때부터는 `index.html`을 바로 열지 말고 서버를 켜서 열어야 합니다.
# 완료됨

합치면서 `static/app.js`에서 고칠 곳입니다(화면 담당).

- `/잃어|분실/` → `/잃어버|분실/`: "식욕을 잃어서 밥을 안 먹어요"가 실종 신고로 가서 병원 안내가 나오지 않습니다. **이건 꼭 고쳐야 합니다.**
- `{조회 결과}` → `조회 결과`: 제목에 중괄호가 그대로 보입니다.
- `[p.age,p.breed,p.region].join(` → `[p.age,p.breed,p.region].filter(Boolean).join(`: "몰라"라고 답한 칸에 점만 남습니다.
- `total:c.items.length}` → `total:c.items.length,done:done().filter(d=>c.items.some(t=>t.id===d))}`: 견종을 바꾸면 남은 할 일 수가 틀립니다.

## 고친 뒤 시험하기

```powershell
pip install pytest
python -m pytest tests -q
python -m tests.ask_questions
```

첫 시험은 인터넷 없이 몇 초면 끝납니다. `ask_questions`는 진짜 AI에게 85개를 묻고 채점하며, 한 번에 20원쯤 듭니다.
