"""인터넷도 키도 없이 몇 초 만에 도는 시험. backend 폴더가 보이는 곳에서: python -m pytest tests -q"""
import json
import re
from types import SimpleNamespace as Obj

import anyio
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend import chat, hospital, law
from backend.checklist import make_checklist, months

app = FastAPI()
app.include_router(chat.router)
web = TestClient(app)


def broken(*args, **kwargs):
    raise RuntimeError("고장")


@pytest.fixture(autouse=True)
def no_key(monkeypatch):  # .env에 키가 있어도 진짜 병원 API를 부르지 않게
    monkeypatch.delenv("HOSPITAL_API_KEY", raising=False)
    hospital._fetch.cache_clear()


@pytest.fixture
def ask(monkeypatch):
    """AI가 intent로 분류했다고 치고 /chat에 물어본다."""
    def go(intent, told=None, **body):
        told = {"age": None, "breed": None, "region": None} | (told or {})
        monkeypatch.setattr(chat, "classify", lambda q: chat.Route(intent=intent, topics=["walk"], question="질문", **told))
        r = web.post("/chat", json={"message": "질문", **body})
        assert r.status_code == 200
        return r.json()
    return go


@pytest.fixture
def ai_says(monkeypatch):
    """AI가 texts를 차례로 답했다고 친다."""
    def go(*texts):
        left = iter(texts)
        monkeypatch.setattr(chat, "client", lambda: Obj(responses=Obj(create=lambda **k: Obj(output_text=next(left)))))
    return go


@pytest.fixture
def hospitals(monkeypatch):
    """병원 API가 body를 돌려준다고 친다. 목록이면 진짜처럼 주소 조건에 맞는 것만 준다."""
    def go(body):
        def get(url, params, timeout):
            like, items = params["cond[ROAD_NM_ADDR::LIKE]"].replace("%", ".*"), (body.get("items") or {})
            if isinstance(items, dict) and isinstance(items.get("item"), list):
                items = {"item": [h for h in items["item"] if not h["ROAD_NM_ADDR"] or re.search(like, h["ROAD_NM_ADDR"])]}
            return Obj(raise_for_status=lambda: None, json=lambda: {"response": {"body": {"items": items}}})
        hospital._fetch.cache_clear()
        monkeypatch.setenv("HOSPITAL_API_KEY", "시험")
        monkeypatch.setattr(hospital.requests, "get", get)
    return go


def place(name, town, tel=""):
    return {"BPLC_NM": name, "ROAD_NM_ADDR": f"세종특별자치시 시험로 1 ({town})", "TELNO": tel}


# ---------- 채팅 ----------

def test_화면이_쓰는_이름이_모두_있다(ask):
    assert set(ask("other")) == {"reply", "intent", "fields", "missingFields", "cards", "sources"}


def test_건강_질문은_AI가_답을_쓰지_않고_고장이_나도_병원_안내가_나간다(ask, hospitals, monkeypatch):
    monkeypatch.setattr(chat, "client", broken)
    r = ask("health")
    assert r["reply"].startswith(chat.HEALTH) and r["missingFields"] == []  # missingFields가 있으면 화면이 안내를 지운다
    for body, found in (({}, 0), ({"items": {"item": place("가", "나성동")}}, 1)):  # 병원 조회 실패, 성공
        hospitals(body)
        r = ask("health", pet={"region": "세종 나성동"})
        assert r["reply"] == chat.HEALTH and len(r["cards"]) == found and r["missingFields"] == []


def test_아픈_이야기에_이어_먹일_것을_물으면_병원_말을_붙이되_갇히지_않는다(ask, monkeypatch):
    monkeypatch.setattr(chat, "search_care_docs", lambda question: [])
    monkeypatch.setattr(chat, "search_web", lambda *a: ("", []))
    sick = [{"role": "user", "content": "밥을 안 먹어"}, {"role": "assistant", "content": chat.HEALTH}]
    assert ask("care", message="간식은 얼마나 줘?", history=sick)["reply"] == chat.IF_SICK + chat.NOT_FOUND
    assert ask("care", message="산책 준비물은?", history=sick)["reply"] == chat.NOT_FOUND
    after = sick + [{"role": "user", "content": "간식은 얼마나 줘?"}, {"role": "assistant", "content": chat.IF_SICK + "조금만 줘요."}]
    assert ask("care", message="포도 먹여도 돼?", history=after)["reply"] == chat.NOT_FOUND
    assert len(chat.recent([chat.Turn(**t) for t in after])) == 2  # 지나간 아픈 이야기는 분류할 때도 빠진다


def test_AI가_고장_나도_병원에_전화하라고_한다(monkeypatch):
    monkeypatch.setattr(chat, "client", broken)
    r = web.post("/chat", json={"message": "강아지가 포도를 먹었어"})
    assert r.status_code == 200 and r.json()["reply"] == chat.DOWN and "전화" in chat.DOWN


def test_너무_긴_질문은_AI에_보내지_않는다(monkeypatch):
    monkeypatch.setattr(chat, "client", broken)
    assert web.post("/chat", json={"message": "가" * 501}).json()["reply"] == chat.TOO_LONG


def test_체크리스트는_모르는_정보만_묻고_몰라라고_하면_그만_묻는다(ask):
    assert ask("checklist")["missingFields"] == ["age", "breed", "region"]
    r = ask("checklist", {"breed": "푸들"}, pet={"age": "3개월"}, context="checklist")
    assert r["fields"] == {"breed": "푸들"} and r["missingFields"] == ["region"]
    assert ask("checklist", pet={"age": "3개월"}, context="checklist")["missingFields"] == []
    r = ask("checklist", {"age": "3개월"}, pet={"age": "3개월"}, context="checklist")  # AI가 앞에서 말한 나이를 또 뽑은 경우
    assert r["missingFields"] == [] and r["fields"] == {}


def test_병원을_찾다가_저장된_지역을_바꾸지_않는다(ask):
    assert ask("hospital")["missingFields"] == ["region"]
    assert ask("hospital", {"region": "나성동"})["fields"] == {"region": "세종 나성동"}
    assert ask("hospital", {"region": "부산", "age": "2살"}, pet={"region": "세종"})["fields"] == {"age": "2살"}


def test_법령과_돌봄_답에는_출처가_붙는다(ask, ai_says, monkeypatch):
    monkeypatch.setattr(law, "lookup", lambda topics: ("자료", [{"title": "법", "url": "https://law"}]))
    monkeypatch.setattr(chat, "search_care_docs", lambda question: [{"title": "돌봄", "url": "https://care", "content": "자료"}])
    for intent, title in (("law", "법"), ("care", "돌봄")):
        ai_says("답이에요.")
        r = ask(intent)
        assert r["reply"] == "답이에요." and r["sources"][0]["title"] == title


def test_자료에_없는_돌봄_질문과_날씨만_웹에서_찾는다(ask, monkeypatch):
    asked = []
    monkeypatch.setattr(law, "lookup", lambda topics: ("", []))
    monkeypatch.setattr(chat, "search_care_docs", lambda question: [])
    monkeypatch.setattr(chat, "search_web", lambda question, rules, sites: asked.append(sites) or ("웹 답.", [{"title": "글", "url": "https://akc.org"}]))
    assert ask("care")["reply"].endswith("웹에서 찾았어요. 웹 답.") and ask("weather", pet={"region": "나성동"})["reply"] == "웹 답."
    assert "지역" in ask("weather")["reply"]
    for intent in ("health", "law", "hospital", "checklist", "animals", "other"):
        ask(intent)
    assert asked == [chat.PET_SITES, chat.WEATHER_SITES]


def test_웹_답은_허락한_사이트의_출처가_있을_때만_쓴다(monkeypatch):
    def search(text, *urls):
        said = Obj(output_text=text, output=[Obj(type="web_search_call"), Obj(type="message", content=[
            Obj(annotations=[Obj(type="url_citation", url=url, title="글") for url in urls])])])
        monkeypatch.setattr(chat, "client", lambda: Obj(with_options=lambda **k: Obj(responses=Obj(create=lambda **k: said))))
        return chat.search_web("질문", "규칙", ["akc.org"])
    good = "https://www.akc.org/nails"
    assert search(f"**3주**마다 깎아요. ([akc.org]({good}))", good) == ("3주마다 깎아요.", [{"title": "글", "url": good}])
    for text, urls in (("출처가 없어요.", []), ("다른 곳이에요.", ["https://blog.com/akc.org"]), ("흉내 낸 곳이에요.", ["https://evilakc.org/"]), ("NO_DATA", [good])):
        assert search(text, *urls) == ("", [])
    monkeypatch.setattr(chat, "client", broken)
    assert chat.search_web("질문", "규칙", ["akc.org"]) == ("", [])


@pytest.mark.parametrize("typed, region", [(" 나성동 ", "세종 나성동"), ("조치원", "세종 조치원"), ("세종 나성동", "세종 나성동"), ("하동군 금남면", "하동군 금남면"), (None, "")])
def test_세종시_동네_이름만_적어도_알아듣는다(typed, region):
    assert chat.Pet(region=typed).region == region


def test_자료에_없는_숫자나_한글이_아닌_글자를_찾아낸다():
    material = "법 제16조를 어기면 1차 20만원, 10퍼센트, 所有"
    for good in ("1차는 20만 원이에요. 10%예요.", "所有한 개"):
        assert not chat.made_up(good, material)
    for bad in ("1차는 50만원이에요.", "20만원を 내요.", "20만원이에요. eel"):
        assert chat.made_up(bad, material)


def test_지어낸_답은_한_번_다시_쓰게_하고_또_그러면_버린다(ai_says):
    ai_says("50만원이에요.", "**20만원**이에요.\n꼭 내세요.")
    assert chat.answer("질문", "20만원", ["출처"]) == ("20만원이에요. 꼭 내세요.", ["출처"])
    ai_says("50만원이에요.", "")
    assert chat.answer("질문", "20만원", ["출처"]) == (chat.UNSURE, ["출처"])


def test_자료로_답할_수_없으면_출처도_없다(ai_says):
    assert chat.answer("질문", "", ["출처"]) == (chat.NOT_FOUND, [])
    for text in ("NO_DATA", "식당에 들어가도 되는지는 알 수 없어요."):
        ai_says(text)
        assert chat.answer("질문", "자료", ["출처"]) == (chat.NOT_FOUND, [])


# ---------- 체크리스트 ----------

@pytest.mark.parametrize("age, n", [("3개월", 3), ("두 살", 24), ("12주", 2.8), ("45일", 1.5), ("1.5개월", 1.5), ("다섯살", 60), ("열한 달", 11), ("3..5개월", 5), ("5월 3일생", None), ("두세 달", 2), ("두 세달", 2), ("세 살", 36), ("", None), ("모름", None)])
def test_나이를_개월로_바꾼다(age, n):
    assert months(age) == (None if n is None else pytest.approx(n))


def test_체크리스트_규칙():
    def details(*pet):
        return {i["id"]: i["detail"] for i in make_checklist(*pet)[0]}
    assert set(details("", "", "")) == {"register", "tag", "leash", "food", "vet"}
    for breed in ("로트 와일러", "피트불"):
        assert set(details("1살", breed, "")) == {"register", "tag", "leash", "food", "vet", "permit", "muzzle"}
    assert "안고 나가면" in details("12주", "푸들", "")["leash"] and "안고 나가면" not in details("3개월", "푸들", "")["leash"]
    assert "생후 2개월부터" in details("45일", "푸들", "")["register"]
    assert "세종시는" in details("3개월", "푸들", "세종")["register"] and "세종시는" not in details("3개월", "푸들", "대전")["register"]


def test_체크리스트_주소():
    r = web.post("/checklist", json={"age": "3개월", "breed": "푸들", "region": "나성동", "completedIds": ["tag"]}).json()
    assert "세종시는" in r["items"][0]["detail"] and set(r["items"][0]) == {"id", "title", "detail"}
    urls = [s["url"] for s in r["sources"]]
    assert all(u.startswith("https://") for u in urls) and len(urls) == len(set(urls))


# ---------- 병원 ----------

def test_말한_동네를_먼저_보여_준다(hospitals):
    hospitals({"items": {"item": [place("가", "아름동"), place("나", "나성동", "044-1"), place("24시 다", "나성동"), place("라", "종촌동"), {"BPLC_NM": "마", "ROAD_NM_ADDR": None}]}})
    cards, note = hospital.find("세종 나성동")
    assert [c["name"] for c in cards] == ["나", "24시 다"] and cards[1]["phone"] == "전화번호 미제공"
    cards, note = hospital.find("세종 종촌동")  # 번호 있는 곳이 없는 동네
    assert [c["name"] for c in cards][:2] == ["라", "나"] and note.startswith("종촌동 병원은 전화번호가 없어서")
    cards, note = hospital.find("세종 고운동")
    assert len(cards) == 3 and note.startswith("고운동에서는 찾지 못해서")


def test_전화번호가_있는_곳을_먼저_보여_주고_가축_병원은_뺀다(hospitals):
    names = [("24시 번호없음", ""), ("바론산업동물병원", "044-1"), ("명 축산동물병원", "044-2"), ("한우동물병원", "044-3"), ("한우리동물병원", "044-4"), ("한결동물병원(출장전문)", "044-6"), ("고양이병원", "044-7"), ("24시 가", "044-5")]
    hospitals({"items": {"item": [place(name, "나성동", tel) for name, tel in names]}})
    assert [c["name"] for c in hospital.find("세종 나성동")[0]] == ["24시 가", "한우리동물병원", "24시 번호없음"]


def test_병원이_한_곳뿐이어도_읽고_빈_응답은_저장하지_않는다(hospitals):
    hospitals({"items": {"item": place("가", "나성동")}})
    assert len(hospital.find("세종")[0]) == 1
    hospitals({"items": ""})
    with pytest.raises(RuntimeError):
        hospital.find("세종")
    assert hospital._fetch.cache_info().currsize == 0


@pytest.mark.parametrize("region, city, words", [
    ("세종 나성동", "세종", ["나성동"]), ("세종시나성동", "세종", ["나성동"]), ("여주시 세종대왕면", "", ["여주시", "세종대왕면"]),
    ("서울시 강남구 역삼동 12-3", "서울", ["강남구", "역삼동"]), ("부산진구", "", ["부산진구"]), ("제주시", "", ["제주시"]), ("제주도 서귀포", "제주", ["서귀포"]),
    ("광주시", "광주", []), ("경기 광주시", "경기", ["광주시"]), ("전라남도 순천시", "전라남", ["순천시"]), ("전남광주통합특별시 북구", "전남광주", ["북구"])])
def test_지역을_시도와_나머지로_나눈다(region, city, words):
    assert hospital.split_region(region) == (city, words)


def test_전국에서_말한_지역의_병원만_찾는다(hospitals):
    rows = {"서울": "서울특별시 중구 시험로 1 (신당동)", "부산": "부산광역시 중구 시험로 1 (중앙동)", "수원": "경기도 수원시 영통구 시험로 1 (매탄동)",
            "수원로": "대전광역시 동구 수원로 1 (판암동)", "강동": "서울특별시 강동구 시험로 1 (길동)", "광주": "전남광주통합특별시 북구 시험로 1 (용봉동)",
            "목포": "전남광주통합특별시 목포시 시험로 1 (상동)", "안동": "경상북도 안동시 시험로 1 (옥동)", "김해": "경상남도 김해시 시험로 1 (안동)"}
    hospitals({"items": {"item": [{"BPLC_NM": n, "ROAD_NM_ADDR": a, "TELNO": "1"} for n, a in rows.items()]}})

    def names(*region):
        return [c["name"] for c in hospital.find(*region)[0]]
    assert names("수원") == names("경기도 수원시 영통구 매탄동") == ["수원"]  # 도로 이름이 수원로인 대전 병원은 빠진다
    assert names("동구") == ["수원로"] and names("안동") == ["안동"]  # 강동구, 김해시 안동은 빠진다
    assert names("광주") == ["광주"] and names("전남 목포") == ["목포"]
    assert names("중구") == [] and "시·도까지" in hospital.find("중구")[1]
    assert names("중구", "부산 해운대구") == names("부산 중구") == ["부산"]  # 저장된 지역이 있으면 그 도시로 본다
    assert "중구" not in hospital.find("서울")[1] and "시·군·구" in hospital.find("서울")[1]
    assert hospital.find("수원시 없는동")[1].startswith("없는동에서는 찾지 못해서 수원시")
    assert hospital.find("없는동네") == ([], hospital.NO_PLACE)


def test_번호_없는_병원만_있으면_번호_있는_곳도_보이고_급할_때는_그곳이_먼저다(ask, hospitals):
    rows = [(n, "고성군", "") for n in "가나다라"] + [("원주", "원주시", "033-1")]
    hospitals({"items": {"item": [{"BPLC_NM": n, "ROAD_NM_ADDR": f"강원특별자치도 {gu} 시험로 1", "TELNO": tel} for n, gu, tel in rows]}})
    assert [c["name"] for c in ask("hospital", pet={"region": "강원 고성군"})["cards"]] == ["가", "나", "원주"]
    assert [c["name"] for c in ask("health", pet={"region": "강원 고성군"})["cards"]] == ["원주", "가", "나"]


def test_지역을_더_자세히_말하면_저장된_지역을_바꾼다(ask, hospitals):
    hospitals({"items": {"item": [{"BPLC_NM": "가", "ROAD_NM_ADDR": "부산광역시 중구 시험로 1", "TELNO": "1"}]}})
    assert ask("hospital", told={"region": "부산 중구"}, pet={"region": "중구"})["fields"] == {"region": "부산 중구"}
    assert ask("hospital", told={"region": "부산 중구"}, pet={"region": "세종"})["fields"] == {}  # 여행지일 수 있다
    r = ask("health", pet={"region": "부산"})
    assert r["reply"].startswith(chat.HEALTH) and "시·군·구" in r["reply"] and hospital.CALL not in r["reply"] and r["cards"]


def test_병원_키가_없으면_아직_연결_전이라고_한다():
    assert hospital.find("세종") == ([], hospital.NOT_READY)


# ---------- 법령 ----------

@pytest.mark.parametrize("reply", [{"안내": "점검 중"}, {"조문": [{"내용": "안동시"}], "출처": "https://", "자치법규": {"이름": "안동시 동물보호 조례"}}])
def test_법제처의_이상한_응답과_다른_도시_조례는_저장하지_않는다(reply, monkeypatch):
    class Fake:
        def __init__(self, url): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *error): pass
        async def call_tool(self, tool, args): return Obj(is_error=False, content=[Obj(text=json.dumps(reply))])
    monkeypatch.setattr(law, "Client", Fake)
    monkeypatch.setattr(law, "_cache", {})
    with pytest.raises(RuntimeError):
        anyio.run(law._fetch, [law._article(law.SEJONG, 4)])
    assert law._cache == {}


def test_과태료_표에서_필요한_줄만_읽는다():
    table = "│ 가. 법 제15조를 어겨  │ 법 제101조 │ 20 │ 40 │ 60 │\n│ 등록하지 않은 경우 │ │ │ │ │\n│ 나. 법 제16조를 어긴 경우 │ 법 제101조 │ 5 │ 7 │ 10 │"
    d = {"부과기준_별표": {"별표": [{"해당_행": [{"내용": table}]}]}}
    assert law._fines(d, 15) == ["가. 법 제15조를 어겨등록하지 않은 경우: 1차 20만원, 2차 40만원, 3차 이상 60만원"]
    assert law._fines({}, 15) == []


@pytest.mark.parametrize("broken, kept", [(["제21조제1항"], False), (["제21조제1항", "제21조제3항"], True)])
def test_과태료_상한액은_금액표에_다_있을_때만_뺀다(broken, kept, monkeypatch):
    table = "│ 가. 법 제21조제1항을 어긴 경우 │ 법 제101조 │ 100 │ 200 │ 300 │"
    monkeypatch.setattr(law, "TOPICS", {"danger": {"arts": [], "duty": [21], "note": ""}})
    monkeypatch.setattr(law, "_cache", {law._penalty(21): {
        "부과기준_별표": {"별표": [{"해당_행": [{"내용": table}]}]},
        "벌칙조문": [{"조문": "제101조(과태료)", "원문": "300만원 이하의 과태료", "위반하면_이_조문": broken}]}})
    material, _ = law.lookup(["danger"])
    assert "1차 100만원" in material and ("300만원 이하" in material) == kept


def test_지나간_아픈_이야기만_분류할_때_뺀다():
    def talk(*texts):
        return [chat.Turn(role=r, content=c) for r, c in zip(("user", "assistant") * 3, texts)]
    grape = ("포도 먹어도 돼?", "포도는 주면 안 돼요.")
    assert chat.recent(talk("밥을 안 먹어", chat.HEALTH, *grape)) == talk(*grape)
    for now in (talk(*grape, "토해", chat.HEALTH), talk("토해", chat.HEALTH, "세종", "가기 전에 전화로 진료 여부를 확인하세요."), talk(*grape), []):
        assert chat.recent(now) == now  # 아직 아픈 이야기 중이거나 아픈 이야기가 없으면 그대로
