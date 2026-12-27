"""세종시 동물병원 찾기. 행정안전부 동물병원 조회서비스를 쓴다: https://www.data.go.kr/data/15154952/openapi.do"""
import os
import re
from functools import lru_cache

import requests

URL = "https://apis.data.go.kr/1741000/animal_hospitals/info"
FARM = ("산업동물", "축산", "한우동물")  # 이름으로 보아 가축을 보는 병원. "한우리동물병원" 같은 이름은 빼지 않게 "한우"만 쓰지 않는다
NOT_READY = "동물병원 정보가 아직 연결되지 않았어요. 급하면 지도 앱에서 '동물병원'을 검색해 전화하세요."


def in_sejong(region):
    return re.search(r"세종(?!대왕|대?로)", region)  # 여주시 세종대왕면, 서울 세종대로는 세종시가 아니다


def find(region, limit=3):
    """지역을 받아 (병원 카드 목록, 안내 문장)을 돌려준다."""
    if not in_sejong(region):  # shortcut: 세종시만, 다른 지역이 필요하면 이 조건을 지우고 _sejong()의 주소 조건을 지역마다 바꾸기
        return [], "지금은 세종시 동물병원만 안내할 수 있어요."
    if not os.getenv("HOSPITAL_API_KEY"):
        return [], NOT_READY
    town = [w for w in re.findall(r"[가-힣]{2,}", region) if "세종" not in w]
    near = [h for h in _sejong() if any(w in h["ROAD_NM_ADDR"] for w in town)]
    note = "가기 전에 전화로 진료 여부를 확인하세요."
    if town and not near:
        note = f"{town[-1]}에서는 찾지 못해서 세종시 다른 병원을 보여 드려요. " + note
    elif near and not near[0].get("TELNO"):  # 번호 있는 곳이 앞에 오므로, 첫 곳에 없으면 모두 없다
        note = f"{town[-1]} 병원은 전화번호가 없어서 다른 동네 병원도 함께 보여 드려요. " + note
        near += [h for h in _sejong() if h not in near]
    return [{"name": h["BPLC_NM"], "address": h["ROAD_NM_ADDR"], "hours": "진료시간은 전화로 확인하세요",
             "phone": h.get("TELNO") or "전화번호 미제공"} for h in (near or _sejong())[:limit]], note


@lru_cache  # 하루 500번까지만 부를 수 있어서 처음 한 번만 받아 둔다. 실패하면 저장되지 않는다
def _sejong():
    r = requests.get(URL, params={
        "serviceKey": os.environ["HOSPITAL_API_KEY"], "pageNo": 1, "numOfRows": 100, "returnType": "json",
        "cond[ROAD_NM_ADDR::LIKE]": "세종특별자치시", "cond[SALS_STTS_CD::EQ]": "01"}, timeout=5)  # 01: 영업 중
    r.raise_for_status()
    rows = (r.json()["response"]["body"].get("items") or {}).get("item") or []
    rows = [rows] if isinstance(rows, dict) else rows  # 한 곳뿐이면 목록이 아니라 하나만 온다
    rows = [h for h in rows if h.get("ROAD_NM_ADDR") and not any(w in h["BPLC_NM"] for w in FARM)]
    if not rows:
        raise RuntimeError("세종시 동물병원 0곳")  # 조건이나 키가 잘못된 것이라 저장하지 않는다
    return sorted(rows, key=lambda h: (not h.get("TELNO"), "24" not in h["BPLC_NM"]))  # 전화번호가 있는 곳, 이름에 24가 있는 곳 순서
