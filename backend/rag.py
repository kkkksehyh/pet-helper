"""돌봄 자료 검색. 데이터·RAG 담당의 검색이 완성될 때까지 쓰는 임시 코드로, 낱말이 맞는 글을 돌려준다.

바꿔 끼울 때는 이 모양만 지키면 된다. 맞는 글이 없으면 []를 돌려준다.
search_care_docs(질문) -> [{"title": 제목, "url": "https://..." 주소, "content": 본문}, ...]
"""
EASYLAW = "https://www.easylaw.go.kr/CSP/csp1/lifeLawDetail/getLifeLawDetail.do?csmfldSeq=1809"
DOCS = [  # (찾을 낱말, 제목, 주소, 본문)
    (("먹", "음식", "사료", "간식", "포도", "초콜릿", "양파", "마늘", "우유"),
     "농촌진흥청 반려견 밥 주기", "https://www.korea.kr/briefing/pressReleaseView.do?newsId=156117438",
     "양파와 마늘은 적혈구를 손상시켜 빈혈을 일으킬 수 있고, 초콜릿은 중독증을 일으킬 수 있다. "
     "포도와 건포도는 아주 적은 양으로도 급성신부전을 일으킬 수 있다. "
     "우유, 돼지고기, 햄, 소시지는 비만이나 췌장염의 원인이 될 수 있다. "
     "간식은 하루 필요 열량의 10%를 넘지 않게 하고 그만큼 사료를 줄인다."),
    (("입양", "데려", "분양", "준비", "처음"),
     "찾기 쉬운 생활법령 반려동물 입양", EASYLAW + "&itrfldNo=1&itritmNo=1&itrrlNo=1",
     "입양 전에는 가족 모두가 동의했는지, 10~15년 이상 끝까지 돌볼 각오가 있는지, 치료비 같은 비용을 감당할 수 있는지, "
     "이미 키우는 동물과 잘 지낼 수 있는지 확인한다. 동물보호센터나 허가받은 동물판매업자에게서 데려온다. "
     "판매업자에게서 데려올 때는 예방접종 기록과 건강 상태가 적힌 계약서를 받는다."),
    (("산책", "외출", "준비물"),
     "찾기 쉬운 생활법령 반려견 외출", EASYLAW + "&itrfldNo=2&itritmNo=2&itrrlNo=1",
     "외출할 때는 목줄 또는 가슴줄, 인식표, 배변봉투를 준비한다. 목줄과 가슴줄은 2미터 이하여야 한다. "
     "3개월이 안 된 강아지를 직접 안고 나갈 때는 줄을 하지 않아도 된다."),
]


def search_care_docs(question, top_k=3):
    found = [(sum(w in question for w in words), title, url, text) for words, title, url, text in DOCS]
    return [{"title": title, "url": url, "content": text} for n, title, url, text in sorted(found, reverse=True)[:top_k] if n]
