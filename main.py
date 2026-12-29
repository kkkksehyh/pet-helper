import os
from datetime import datetime, timedelta, timezone
import requests
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

load_dotenv()
app = FastAPI()
from backend.chat import router
app.include_router(router)

@app.middleware("http")
async def check_new_files(request, call_next):  # 없으면 브라우저가 저장해 둔 예전 화면을 계속 보여 줄 때가 있다
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-cache"
    return response

URL = "https://apis.data.go.kr/1543061/abandonmentPublicService_v2/abandonmentPublic_v2"

def day(s):  # 20261224 -> 2026-12-24
    return f"{s[:4]}-{s[4:6]}-{s[6:]}" if s and len(s) == 8 else ""

@app.get("/animals")
def animals(region: str, breed: str, lostDate: str):
    today = datetime.now(timezone(timedelta(hours=9))).strftime("%Y%m%d")
    words = [w[:-1] if len(w) > 2 and w.endswith("시") else w for w in region.split()]
    found = []
    try:
        for page in range(1, 6):
            res = requests.get(URL, params={
                "serviceKey": os.getenv("ANIMAL_API_KEY"),
                "bgnde": lostDate.replace("-", "").replace(".", ""), "endde": today,
                "upkind": "417000", "pageNo": page,
                "numOfRows": 1000, "_type": "json",
            }, timeout=20)
            res.raise_for_status()
            body = res.json()["response"]["body"]
            for a in (body.get("items") or {}).get("item", []):
                place = f'{a.get("orgNm", "")} {a.get("careAddr", "")}'
                kind = f'{a.get("kindNm", "")} {a.get("kindFullNm", "")}'
                if all(w in place for w in words) and breed.strip() in kind:
                    found.append({
                        "photo": a.get("popfile1", "").replace("http://", "https://"),
                        "breed": a.get("kindNm", ""),
                        "foundDate": day(a.get("happenDt")),
                        "place": a.get("happenPlace", ""),
                        "shelter": a.get("careNm", ""),
                        "deadline": day(a.get("noticeEdt")),
                        "url": "https://www.animal.go.kr/",
                    })
            if page * 1000 >= int(body.get("totalCount", 0)):
                break
    except Exception as e:
        print("API 오류:", type(e).__name__)
        raise HTTPException(status_code=502, detail="API 호출 실패")
    return {"animals": found[:30], "totalCount": len(found), "hasMore": len(found) > 30}

app.mount("/", StaticFiles(directory="static", html=True))