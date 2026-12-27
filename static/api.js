const MOCK=false, BASE='';
async function api(path,data){
     if(path==='/animals'){let r=await fetch('/animals?'+new URLSearchParams(data));if(!r.ok)throw Error();return r.json()}
 if(!MOCK){let get=path==='/animals',r=await fetch(BASE+path+(get?'?'+new URLSearchParams(data):''),get?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});if(!r.ok)throw Error();return r.json()}
 await new Promise(r=>setTimeout(r,450));let day=n=>new Date(Date.now()+86400000*n+32400000).toISOString().slice(0,10);
 if(path==='/animals'){let ok=data.region.includes('세종')&&data.breed.includes('푸들')&&data.lostDate<=day(0);return {animals:ok?[{photo:'sample.jpg',breed:'푸들',foundDate:day(0),place:'세종 나성동',shelter:'예시 보호센터',deadline:day(5),url:'https://www.animal.go.kr/'}]:[],totalCount:+ok,hasMore:false}}
 let sources=[{title:'국가동물보호정보시스템',url:'https://www.animal.go.kr/'}];
 if(path==='/checklist')return {items:['접종 기록 확인하기','동물등록 알아보기','산책용품 준비하기'].map((title,id)=>({id,title,detail:['접종 수첩을 준비해 동물병원에 다음 일정을 문의하세요.',data.region+' 관할 지자체에 등록 절차를 문의하세요.','몸에 맞는 하네스와 리드줄, 배변 봉투를 준비하세요.'][id]})),total:3,remaining:3-data.completedIds.length,sources};
 let {message:m,pet:p}=data;if(m==='오류 테스트')throw Error();let fields={},cards=[],missingFields=[],intent='info',reply='';
 if(/병원/.test(m)||(data.context==='hospital'&&!/체크리스트|산책|등록|펫티켓/.test(m))){intent='hospital';let region=m.replace(/근처|동물병원|병원|찾기/g,'').trim();if(region==='근처'||region==='동물')region='';region=region||p.region||(data.context==='hospital'?m:'');if(!region)missingFields=['region'];else {fields.region=region;reply=region+' 주변 병원 예시입니다. 방문 전 진료 시간을 확인하세요.';cards=[{name:'예시 동물병원',address:region+' ○○로 00',hours:'09:00–18:00',phone:'전화번호 미제공'}]}}
 else if(/산책|준비물/.test(m))reply='목줄이나 하네스의 핏을 확인하고 물과 배변 봉투를 챙겨 주세요. 처음에는 조용한 곳에서 짧게 시작해 보세요.';
 else if(/등록|펫티켓|법|외출|엘리베이터/.test(m))reply=/등록/.test(m)?'등록 대상과 신청 절차는 국가동물보호정보시스템에서 확인해 주세요.':'공용 공간에 들어가기 전 줄을 짧게 잡고, 다른 이용자와 거리를 두세요. 구체적인 규정은 공식 안내를 확인해 주세요.';
 else {intent='checklist';let s=m;for(let [k,re] of Object.entries({age:/\d+\s*(개월|살|세|년|주)/,breed:/[가-힣]*(푸들|말티즈|시바견|진돗개|비숑|리트리버|치와와|믹스견|포메라니안|웰시코기|요크셔테리어|시추|닥스훈트)/,region:/(서울|세종|부산|인천|대구|광주|대전|울산|제주|경기|강원|충북|충남|전북|전남|경북|경남|[가-힣]{2,}(시|군|구|동))([특별자치광역시도]*)/})){let v=s.match(re)?.[0];if(v){fields[k]=v;s=s.replace(v,'')}}let rest=s.split(/[,\s]+/).filter(Boolean);let keys=['age','breed','region'].filter(k=>!fields[k]&&!p[k]);if(!/체크리스트/.test(m)&&(data.context==='checklist'||fields.age)&&rest.length===keys.length&&rest.every(x=>x.length<12))keys.forEach((k,i)=>fields[k]=rest[i]);missingFields=keys.filter(k=>!fields[k]);if(!Object.keys(fields).length&&!missingFields.length&&!/체크|할 일|준비|처음/.test(m)){intent='info';reply='데모에서는 체크리스트, 산책, 등록, 병원, 분실 질문을 지원해요.'}}
 return {reply,intent,fields,missingFields,cards,sources}
}
