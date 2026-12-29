"""법제처 MCP에서 조문을 가져와 AI에게 줄 자료로 만든다. 어떤 조문을 볼지는 AI가 아니라 TOPICS가 정한다."""
import json
import re
from urllib.parse import quote

import anyio
from mcp import Client

URL = "https://www.law.go.kr/lawmcp"  # 키가 필요 없다
LAW, DECREE, RULE = "동물보호법", "동물보호법 시행령", "동물보호법 시행규칙"
SEJONG = "세종특별자치시 동물보호 조례"

# about: AI가 질문의 주제를 고를 때 보는 설명
# arts: 그 주제에서 읽을 조문
# duty: 어겼을 때의 과태료와 처벌도 찾아볼 동물보호법 조문
# note: AI가 자주 틀리는 곳에 붙인 해설. 법이 바뀌면 틀릴 수 있으니 숫자는 적지 않는다
TOPICS = {
    "register": {
        "about": "동물등록 의무·대상(고양이나 다른 동물도 하는지)·기한·방법·장소·미등록 과태료, 세종시 신청처와 수수료 감면, 유기견을 입양했을 때 등록비 감면",
        "arts": [(LAW, 15), (DECREE, 4), (DECREE, 10), (DECREE, 12), (SEJONG, 4), (SEJONG, 5), (SEJONG, 16)], "duty": [15],
        "note": "등록 의무는 개에게만 있고 고양이나 다른 동물에게는 없다. 기한을 물으면 두 경우를 다 말한다: 데려온 날부터 세는 경우, 데려온 날에 등록 월령이 안 돼서 그 월령이 된 날부터 세는 경우. '등록 월령'이라고 하지 말고 조문에 적힌 개월 수로 말한다. "
                "강아지 나이만 듣고 남은 날을 계산하지 않는다. 등록은 몸속에 넣는 내장형이나 몸에 다는 외장형 무선식별장치로 한다. 목걸이로 등록해도 되냐고 물으면, 외장형 무선식별장치가 든 목걸이는 되고 이름과 연락처만 적은 인식표는 안 된다고 한다. "
                "수수료가 얼마인지 물으면 금액은 등록대행자에게 확인하라고 한다. 감면은 해당하는 사유를 감면이 큰 것부터 모두 말하고, 여러 마리 감면은 이미 등록해 둔 마릿수가 기준을 채운 사람이 더 등록할 때만 되므로 둘째는 해당하지 않는다고 한다. 의무, 기한, 과태료는 전국이 같다. 신청처, 제외 지역, 수수료 감면만 세종시 조례이므로 그때만 '세종시는'이라고 밝힌다. 세종시의 면에 살면, 그 면에 등록대행자가 있으면 등록해야 하고 없으면 의무가 없으니 시청에 확인하라고 한다. 사는 곳을 모르면 세종시 기준으로 답하고, 다른 지역이면 그 세 가지는 그 지역 시·군·구에 확인하라고 한다."},
    "report": {
        "about": "분실 신고, 이사·전화번호·소유자 변경, 사망 신고",
        "arts": [(LAW, 15), (DECREE, 11)], "duty": [15],
        "note": "분실 신고와 변경 신고는 기한이 서로 다르다. 전입신고를 하면 주소 변경신고를 한 것으로 본다. "
                "인터넷 신고를 물으면, 소유자가 바뀐 경우와 무선식별장치를 바꾸는 경우는 인터넷으로 안 되고 시·군·구에 신고서를 낸다고 한다."},
    "walk": {
        "about": "외출할 때 목줄·인식표·배설물, 어린 강아지를 안고 외출, 엘리베이터 등 공용공간, 개가 사람을 물었을 때 처벌",
        "arts": [(LAW, 16), (RULE, 11), (RULE, 12)], "duty": [16],
        "note": "인식표를 물으면 이름과 소유자 연락처를 적고, 등록한 개는 동물등록번호도 적는다고 한다. 엘리베이터 같은 공용공간을 물으면 줄을 잡고 있는 것만으로는 부족하다고 한다. "
                "자동줄을 물으면, 기준보다 긴 줄도 개와 사람 사이의 길이를 기준 안으로 유지하면 된다고 한다(농림축산식품부 설명). "
                "개모차나 이동가방을 물으면, 개가 빠져나올 수 없게 잠그는 것이면 줄을 하지 않아도 된다고 한다. 소변을 물으면, 길이나 전봇대에 싼 것은 치울 의무가 없다고 한다. "
                "개가 사람을 문 경우의 징역과 벌금은 보호자가 목줄 같은 안전조치나 관리 의무를 어겼을 때만 해당한다. 그 조건을 꼭 함께 말하고, 징역과 벌금 중 하나만 말하지 않는다."},
    "danger": {
        "about": "맹견 종류, 입마개·사육허가·보험·교육·출입금지와 어겼을 때 처벌. 맹견이 아닌 개도 입마개나 책임보험이 꼭 필요한지 묻는 것도 포함",
        "arts": [(LAW, 18), (LAW, 21), (LAW, 22), (LAW, 23), (RULE, 2)], "duty": [18, 21, 22, 23],
        "note": "맹견은 시행규칙 제2조에 적힌 견종과 그 잡종, 그리고 시·도지사가 맹견으로 지정한 개뿐이다. 진돗개처럼 거기에 없는 견종을 물으면, 맹견이 아니어서 입마개, 사육허가, 보험 의무가 없다고 답한다. 견종을 말하지 않고 물으면 맹견에게만 있는 의무라고 답한다. "
                "나이가 어려 입마개를 안 해도 되는 맹견도 목줄은 다른 개처럼 해야 한다. "
                "맹견은 목줄이나 입마개를 해도 어린이공원, 어린이놀이시설, 유치원 같은 출입금지 장소에는 들어갈 수 없다."},
    "trade": {
        "about": "강아지 분양·구입·판매, 계약서와 건강 기록, 판매자가 동물등록 의무를 알려 줘야 하는지, 택배 등 전달 방법, 팔 수 있는 나이, 판매업 허가, 산 강아지가 곧 죽거나 아플 때 환불",
        "arts": [(LAW, 12), (LAW, 69), (LAW, 78), (RULE, 49)], "duty": [12, 69, 78],
        "note": "판매업자는 예방접종 기록과 건강 상태가 적힌 계약서를 주어야 한다(시행규칙 별표 12). 산 강아지가 곧 죽거나 아프면 그 계약서의 교환·환급 조항을 먼저 확인하라고 한다."},
    "apartment": {
        "about": "아파트 등 공동주택에서 개를 키울 때 관리사무소의 동의와 관리규약. 집주인의 동의나 전월세 계약은 여기에 없다",
        "arts": [("공동주택관리법 시행령", 19)], "duty": [],
        "note": "개를 키우는 것 자체가 아니라, 사육으로 공동생활에 피해를 줄 때 관리주체의 동의가 필요하다. 자세한 규칙은 아파트 관리규약에 있다. "
                "못 키우게 할 수 있는지는 단정하지 말고 관리규약을 확인하라고 한다. 오피스텔은 이 규정에 들지 않으니 그 건물의 관리규약을 확인하라고 한다."},
    "rescue": {
        "about": "길에서 유기견을 발견했을 때 신고, 구조동물 공고 기간과 소유권, 사정이 생겨 더 키울 수 없는 개를 지방자치단체에 맡기기",
        "arts": [(LAW, 39), (LAW, 40), (LAW, 43), (LAW, 44)], "duty": [],
        "note": "주인을 기다리는 기간을 물으면 공고 기간과, 소유권이 지방자치단체로 넘어가는 때를 함께 말한다. "
                "유기견을 보고 신고할 의무는 수의사나 동물보호센터 직원 같은 사람에게만 있고, 보통 사람은 신고할 수 있을 뿐이다. "
                "더 키울 수 없다고 하면, 지방자치단체에 인수를 신청할 수 있지만 거부될 수도 있으니 먼저 시·군·구에 문의하라고 한다."},
    "abuse": {
        "about": "유기·학대 금지와 처벌, 학대를 봤을 때 신고",
        "arts": [(LAW, 10), (LAW, 39)], "duty": [10],
        "note": "맹견을 유기했을 때와 맹견이 아닌 개를 유기했을 때 처벌이 다르다. 맹견을 물은 것이 아니면 맹견이 아닌 개의 처벌만 말한다. 벌금과 징역은 위반 횟수로 나뉘지 않는다."},
}

NEED = {"get_article": {"본문", "출처"}, "get_ordinance": {"조문", "출처"}, "get_penalties": {"벌칙조문"}}
_cache = {}  # shortcut: 서버를 껐다 켜야 바뀐 법이 반영됨, 오래 켜 둘 서비스가 되면 하루마다 비우기


def lookup(topics):
    """주제 목록을 받아 (AI에게 줄 자료, 화면에 보일 출처 목록)을 돌려준다."""
    arts = list(dict.fromkeys(a for t in topics for a in TOPICS[t]["arts"]))
    duties = list(dict.fromkeys(no for t in topics for no in TOPICS[t]["duty"]))
    new = [c for c in [_article(*a) for a in arts] + [_penalty(no) for no in duties] if c not in _cache]
    if new:
        anyio.run(_fetch, new)

    body = [f"[해설] {TOPICS[t]['note']}" for t in topics if TOPICS[t]["note"]]
    sources = {}  # 주소: 제목 (같은 주소는 한 번만)
    for name, no in arts:
        d = _cache[_article(name, no)]
        body.append(f"[{name} 제{no}조]\n{_text(d)}")
        sources[d["출처"]] = name if name == SEJONG else f"{name} 제{no}조"
    for no in duties:
        d = _cache[_penalty(no)]
        rows = _fines(d, no)
        if rows:
            body.append("[과태료 부과기준]\n" + "\n".join(rows))
            sources[_table_url(d)] = f"{DECREE} 별표 4 과태료"
        for p in d["벌칙조문"]:
            # 횟수별 금액표가 있으면 상한액은 빼서 섞이지 않게 한다. 긴 표는 잘려서 오니, 표에 없는 위반이 있으면 남긴다
            if rows and "과태료" in p["조문"] and all(any(a in r for r in rows) for a in p.get("위반하면_이_조문") or []):
                continue
            body.append("[처벌] " + p["원문"])
            article = p["조문"].split("(")[0]
            sources[f"https://www.law.go.kr/법령/{LAW}/{article}"] = f"{LAW} {article}"
    return "\n\n".join(body), [{"title": t, "url": quote(u, safe=":/?=&%")} for u, t in sources.items()]


# ---------- 법제처 MCP 부르기: (도구 이름, 인자)를 저장 열쇠로도 쓴다 ----------

def _article(name, no):
    tool, key = ("get_ordinance", "query") if name == SEJONG else ("get_article", "law_name")
    return tool, ((key, name), ("no", no))


def _penalty(no):
    return "get_penalties", (("law_name", LAW), ("no", no))


async def _fetch(calls):
    with anyio.fail_after(25):  # 법제처가 느리면 그만 기다리고 안내 문구를 내보낸다
        async with Client(URL) as c:
            for tool, args in calls:
                r = await c.call_tool(tool, dict(args))
                d = {} if r.is_error else json.loads(r.content[0].text)
                name = d.get("법령명") or (d.get("자치법규") or {}).get("이름") or args[0][1]
                # 이름이 안 맞으면 법제처가 비슷한 이름의 다른 도시 조례를 준다. 잘못된 것을 저장하면 서버를 다시 켤 때까지 남는다
                if not NEED[tool] <= d.keys() or name != args[0][1]:
                    raise RuntimeError(f"법제처 응답 이상: {tool}")
                _cache[tool, args] = d


# ---------- 받은 내용을 글로 바꾸기 ----------

def _text(d):
    if "조문" in d and isinstance(d["조문"], list):  # 조례는 조문이 목록으로 온다
        return "\n".join(a["내용"] for a in d["조문"])
    lines = [d["본문"]]
    for hang in d.get("항") or []:
        lines.append(hang["내용"])
        for ho in hang.get("호") or []:
            lines.append(ho["내용"])
            lines += [mok["내용"] for mok in ho.get("목") or []]
    return "\n".join(x for x in lines if x)


def _fines(d, no):
    """과태료 별표의 표에서 제no조에 해당하는 줄만 '행위: 1차 20만원, ...'으로 바꾼다."""
    rows = []
    for table in (d.get("부과기준_별표") or {}).get("별표") or []:
        for part in table.get("해당_행", []):
            for line in part["내용"].splitlines():
                c = [x.strip() for x in line.split("│")[1:-1]]
                if len(c) == 5 and c[2].isdigit():
                    rows.append([c[0], f"1차 {c[2]}만원, 2차 {c[3]}만원, 3차 이상 {c[4]}만원"])
                elif len(c) == 5 and c[0] and rows:  # 긴 설명은 다음 줄로 이어진다
                    rows[-1][0] += c[0]
    return [f"{act}: {won}" for act, won in rows if re.search(rf"법\s*제{no}조", act)]


def _table_url(d):
    return next((x["출처"] for x in d["부과기준_별표"].get("찾은_곳") or [] if x.get("출처")), f"https://www.law.go.kr/법령/{DECREE}")
