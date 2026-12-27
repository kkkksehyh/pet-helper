"""할 일 체크리스트. AI 없이 규칙으로만 만든다. id는 화면이 체크 표시를 저장하는 이름이라 바꾸면 안 된다."""
import re
from urllib.parse import quote

from backend.hospital import in_sejong

FOOD = ("농촌진흥청 반려견 밥 주기", "https://www.korea.kr/briefing/pressReleaseView.do?newsId=156117438")
SEJONG = ("세종특별자치시 동물보호 조례", "https://www.law.go.kr/LSW/ordinInfoP.do?ordinSeq=2019355")
# 맹견 (시행규칙 제2조). 사람마다 다르게 적어서 흔한 표기를 함께 넣는다
DANGER = ("도사", "핏불", "피트불", "스태퍼드", "스태포드", "스테퍼드", "스테포드", "스탠퍼드", "스탠포드", "로트와일러", "로트와이러", "로드와일러", "로트바일러")
NUMBERS = {"한": 1, "두": 2, "세": 3, "네": 4, "다섯": 5, "여섯": 6, "일곱": 7, "여덟": 8, "아홉": 9, "열": 10, "열한": 11, "열두": 12}


def make_checklist(age, breed, region):
    """(할 일 목록, 출처 목록)을 돌려준다."""
    m = months(age)
    danger = any(d in breed.replace(" ", "") for d in DANGER)
    items, sources = [], {}

    def add(id, title, detail, *links):
        items.append({"id": id, "title": title, "detail": detail})
        sources.update({url: name for name, url in links})

    if m is not None and m < 2:
        register = "생후 2개월부터 등록 의무가 생겨요. 2개월이 된 날부터 30일 안에 신청하세요."
    else:
        register = "2개월 이상인 개는 등록해야 해요. 데려온 날 또는 2개월이 된 날부터 30일 안에 신청하세요."
    links = [law("동물보호법 시행령", 4), law("동물보호법 시행령", 10)]
    if in_sejong(region):
        register += " 세종시는 동물병원 같은 등록대행자에게 신청하고, 유기견 입양이나 중성화를 했다면 수수료 감면을 물어보세요."
        if not danger:
            register += " 등록대행자가 없는 면 지역은 등록 의무가 없어요."
        links.append(SEJONG)
    add("register", "동물등록 신청하기", register, *links)

    add("tag", "인식표 달기", "외출할 때는 이름과 보호자 연락처를 적은 인식표가 필요해요. 등록을 마쳤다면 동물등록번호도 적으세요.",
        law("동물보호법", 16), law("동물보호법 시행규칙", 12))

    leash = "목줄이나 가슴줄은 2미터 이하로 준비하고, 배설물은 바로 치우세요."
    if m is not None and m < 3:
        leash += " 3개월이 안 된 강아지는 직접 안고 나가면 줄이 없어도 돼요."
    add("leash", "2미터 이하 줄과 배변봉투 준비하기", leash, law("동물보호법", 16), law("동물보호법 시행규칙", 11))

    add("food", "위험한 음식 치우기", "양파, 마늘, 초콜릿, 포도는 강아지가 닿지 않는 곳에 두세요.", FOOD)
    add("vet", "다닐 동물병원 정하고 접종 일정 묻기", "접종 시기는 아이마다 달라요. 병원에서 일정을 받아 적어 두세요.")

    if danger:
        add("permit", "맹견사육허가 받기",
            "맹견은 등록, 책임보험, 중성화를 하고 기질평가를 거쳐 허가를 받아야 해요. 8개월이 안 돼 수술이 어려우면 나중에 하고 증명서류를 낼 수 있어요.",
            law("동물보호법", 18), law("동물보호법", 23))
        add("muzzle", "입마개 준비하기", "3개월 이상인 맹견은 외출할 때 목줄과 입마개 같은 안전장치가 필요해요.", law("동물보호법", 21))
    return items, [{"title": name, "url": url} for url, name in sources.items()]


def months(age):
    """'3개월', '두 살', '12주', '45일'을 개월 수로 바꾼다. 모르면 None."""
    names = "|".join(sorted(NUMBERS, key=len, reverse=True))  # "열한"을 "열"로 읽지 않게 긴 것부터
    m = re.search(rf"(\d+(?:\.\d+)?|{names})(?:\s*(?:{names}))?\s*(개월|달|주|일|살|세|년)", age)  # "두세 달"은 2로 본다
    if not m or re.search(r"\d\s*월", age):  # "5월 3일생" 같은 생일은 나이가 아니다
        return None
    number = NUMBERS.get(m[1]) or float(m[1])
    return number * {"일": 1 / 30, "주": 7 / 30, "개월": 1, "달": 1}.get(m[2], 12)


def law(name, no):
    return f"{name} 제{no}조", quote(f"https://www.law.go.kr/법령/{name}/제{no}조", safe=":/")
