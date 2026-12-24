# 연동 명세 (제안)
api.js에서 MOCK=false, BASE='https://본인서버주소' (끝 슬래시 제외). Pages는 정적 호스팅이므로 별도 HTTPS 백엔드에서 Pages 출처에 대한 CORS를 허용하세요. 키는 서버에서만 관리합니다. 실제 모드에서는 대화 및 프로필 텍스트가 전송되므로 사용자 안내를 수정하세요. 사진은 전송하지 않습니다.

|주소|요청|성공 응답 JSON|
|---|---|---|
|POST /chat|{message:string, history:[{role,content}], pet:{name?,age?,breed?,region?}, context:string}|{reply:string,intent:string,fields:{age?,breed?,region?},missingFields:string[],cards:[{name,address,hours,phone}],sources:[{title,url}]}|
|POST /checklist|{name?,age,breed,region,completedIds:string[]}|{items:[{id,title,detail}],total:number,remaining:number,sources:[{title,url}]}|
|GET /animals|쿼리 lostDate=YYYY-MM-DD&region=세종&breed=푸들&page=1|{animals:[{photo,breed,foundDate,place,shelter,deadline,url}],totalCount:number,hasMore:boolean}|

POST는 application/json. intent는 info, hospital, checklist. fields는 새로 확인한 값만, 누락 항목은 missingFields 배열에 age,breed,region 중 필요한 키만 반환. 빈 배열도 생략하지 않습니다. 체크 id는 고정 문자열 권장. 날짜는 YYYY-MM-DD 한국 기준, 사진과 링크는 HTTPS. 첫 페이지 표시만 지원. 실패 시 HTTP 4xx/5xx → 재시도 버튼. 결과 없음은 200과 빈 배열.
