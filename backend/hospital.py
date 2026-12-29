"""동물병원 찾기(전국). 행정안전부 동물병원 조회서비스를 쓴다: https://www.data.go.kr/data/15154952/openapi.do"""
import os
import re
from functools import lru_cache
from itertools import takewhile

import requests

URL = "https://apis.data.go.kr/1741000/animal_hospitals/info"
# 이름으로 보아 강아지를 보지 않는 병원. "한우리동물병원" 같은 이름은 빼지 않게 "한우"만 쓰지 않는다
NOT_DOGS = ("산업동물", "가축", "축산", "축협", "한우동물", "양돈", "낙농", "양계", "가금", "수산", "마사회", "말전문", "출장", "연구")
NOT_READY = "동물병원 정보가 아직 연결되지 않았어요. 급하면 지도 앱에서 '동물병원'을 검색해 전화하세요."
NO_PLACE = "어느 지역인지 찾지 못했어요. '경기 수원시'처럼 시·도와 시·군·구를 알려 주시면 동물병원을 찾아 드릴게요."
CALL = "가기 전에 전화로 진료 여부를 확인하세요."
# 병원 자료의 주소에 적힌 시·도 이름. 광주와 전남은 한 이름으로 합쳐져 있어서, "광주"만 말하면 구가 있는 주소만 찾는다
CITIES = {"서울": "서울특별시", "부산": "부산광역시", "대구": "대구광역시", "인천": "인천광역시", "대전": "대전광역시", "울산": "울산광역시",
          "세종": "세종특별자치시", "경기": "경기도", "강원": "강원특별자치도", "제주": "제주특별자치도",
          "충북": "충청북도", "충남": "충청남도", "전북": "전북특별자치도", "경북": "경상북도", "경남": "경상남도",
          "충청북": "충청북도", "충청남": "충청남도", "전라북": "전북특별자치도", "경상북": "경상북도", "경상남": "경상남도",
          "전남광주": "전남광주통합특별시", "전남": "전남광주통합특별시", "전라남": "전남광주통합특별시", "광주": "전남광주통합특별시%구 "}
CITY = re.compile(rf"(?!제주시)({'|'.join(CITIES)})(?:(?:특별자치시|특별자치도|통합특별시|특별시|광역시|시|도)\s*|\s+|$)(.*)")


def in_sejong(region):
    return re.search(r"세종(?!대왕|대?로)", region)  # 여주시 세종대왕면, 서울 세종대로는 세종시가 아니다


def split_region(region):
    """'경기도 수원시 매탄동' -> ('경기', ['수원시', '매탄동']). 시·도를 말하지 않았으면 앞이 빈칸이다."""
    m = CITY.match(region.strip())
    city, rest = m.groups() if m else ("", region)
    return city, re.findall(r"(?<!\S)[가-힣][가-힣0-9]+", rest)


def find(region, home="", limit=3):
    """지역을 받아 (병원 카드 목록, 안내 문장)을 돌려준다. 말한 곳에 없으면 한 단계씩 넓혀 찾는다.
    home은 저장된 지역: "중구"처럼 여러 도시에 있는 이름을 말했을 때 어느 도시인지 정하는 데만 쓴다."""
    if not os.getenv("HOSPITAL_API_KEY"):
        return [], NOT_READY
    city, words = split_region(region)
    used, near = words, _search(city, words)
    while used and not near:
        used = used[:-1]
        near = _search(city, used)
    if not near:
        if city:
            raise RuntimeError(f"{city} 동물병원 0곳")  # 시·도에 하나도 없을 수는 없으니 조건이나 키가 잘못된 것이다
        return [], NO_PLACE
    cities = sorted({h["ROAD_NM_ADDR"].split()[0] for h in near})
    if not city and len(cities) > 1:
        mine = CITIES.get(split_region(home)[0], "-").split("%")[0]
        near = [h for h in near if h["ROAD_NM_ADDR"].startswith(mine)]
        if not near:
            return [], f"같은 이름이 여러 지역에 있어요. '{cities[0]} {' '.join(used)}'처럼 시·도까지 알려 주시면 동물병원을 찾아 드릴게요."
    note = CALL
    if used != words:
        note = f"{words[-1]}에서는 찾지 못해서 {used[-1] if used else region.split()[0]} 다른 병원을 보여 드려요. " + note
    elif not words and city != "세종":
        note = f"{region.split()[0]} 어느 시·군·구인지 알려 주시면 더 가까운 곳을 찾아 드릴게요. " + note
    elif words and not near[0].get("TELNO"):  # 번호 있는 곳이 앞에 오므로, 첫 곳에 없으면 모두 없다
        more = [h for h in _search(city, words[:-1]) if h not in near]
        if more:
            note = f"{words[-1]} 병원은 전화번호가 없어서 다른 지역 병원도 함께 보여 드려요. " + note
            near = near[:limit - 1] + more  # 전화할 수 있는 곳이 적어도 하나는 보이게 자리를 남긴다
    return [{"name": h["BPLC_NM"], "address": h["ROAD_NM_ADDR"], "hours": "진료시간은 전화로 확인하세요",
             "phone": h.get("TELNO") or "전화번호 미제공"} for h in near[:limit]], note


def _search(city, words):
    """시·도와 지역 이름이 모두 맞는 병원. 도로나 건물 이름이 같을 뿐인 곳은 뺀다."""
    if not city and not words:
        return []
    if not words:
        address = CITIES[city]
    elif city:
        address = "%".join([CITIES[city].split("%")[0], *words])
    else:  # "동구"로 찾으면 강동구, 남동구가 100곳을 채워서 앞말까지 붙인다
        address = ("시 " if words[0].endswith("구") else "") + "%".join(words)
    try:
        rows = _fetch(address)
    except LookupError:
        return []
    for w in words:  # "안동"은 김해시 안동보다 안동시가 먼저다
        rows = [h for h in rows if _named(w, _area(h)[0], "시군구읍면")] or [h for h in rows if _named(w, _area(h)[1], "동")]
    return rows


def _area(h):
    """'경기도 수원시 영통구 매탄로 1 (매탄동, 가상가)' -> (['경기도', '수원시', '영통구'], ['매탄동', '가상가'])"""
    front, _, back = h["ROAD_NM_ADDR"].partition("(")
    return list(takewhile(lambda w: w[-1] in "시도군구읍면", front.split())), re.findall(r"[가-힣0-9]+", back)


def _named(word, names, ends):
    return any(word == n or n[-1] in ends and word == n[:-1] for n in names)


def _for_dogs(name):
    return not any(w in name for w in NOT_DOGS) and ("고양이" not in name or "강아지" in name)


@lru_cache(maxsize=300)  # 하루 500번까지만 부를 수 있어서 받은 지역은 저장해 둔다. 빈 응답은 예외라서 저장되지 않는다
def _fetch(address):
    # shortcut: 한 지역에서 100곳까지만 본다(API 한도). 병원을 3곳 넘게 보여 주게 되면 pageNo로 나눠 받기
    r = requests.get(URL, params={
        "serviceKey": os.environ["HOSPITAL_API_KEY"], "pageNo": 1, "numOfRows": 100, "returnType": "json",
        "cond[ROAD_NM_ADDR::LIKE]": address, "cond[SALS_STTS_CD::EQ]": "01"}, timeout=5)  # 01: 영업 중
    r.raise_for_status()
    rows = (r.json()["response"]["body"].get("items") or {}).get("item") or []
    rows = [rows] if isinstance(rows, dict) else rows  # 한 곳뿐이면 목록이 아니라 하나만 온다
    rows = [h for h in rows if h.get("ROAD_NM_ADDR") and _for_dogs(h["BPLC_NM"])]
    if not rows:
        raise LookupError(address)
    return sorted(rows, key=lambda h: (not h.get("TELNO"), "24" not in h["BPLC_NM"]))  # 전화번호가 있는 곳, 이름에 24가 있는 곳 순서
