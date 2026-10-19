import fs from 'node:fs/promises';
import path from 'node:path';
import {createHash,randomUUID} from 'node:crypto';
import {execFileSync} from 'node:child_process';
export const PROFILE='change-impact/0.1';
export const hash=value=>createHash('sha256').update(value).digest('hex');
const check=(ok,message)=>{if(!ok)throw Error(message);};
const text=value=>typeof value==='string'&&value.trim().length>0&&value.length<=12000;
const digest=value=>typeof value==='string'&&/^[a-f0-9]{64}$/.test(value);
export function relative(value){check(text(value)&&!path.isAbsolute(value)&&!value.includes('\\')&&!value.includes('\0')&&value.split('/').every(p=>p&&p!=='.'&&p!=='..'),'허용되지 않은 상대 경로');return value;}
export async function readSafe(root,rel,budget={bytes:0}){
 relative(rel);let cursor=root;
 for(const part of rel.split('/')){cursor=path.join(cursor,part);check(!(await fs.lstat(cursor)).isSymbolicLink(),'심볼릭 링크는 입력할 수 없습니다');}
 const stat=await fs.stat(cursor);check(stat.isFile()&&stat.size<=4*1024*1024,'파일 크기/종류 확인 필요');
 budget.bytes+=stat.size;check(budget.bytes<=32*1024*1024,'입력 묶음 크기 초과');
 const raw=await fs.readFile(cursor);check(raw.length===stat.size,'읽는 도중 파일 변경');return raw;
}
export function requirements(raw){
 const lines=raw.split(/\r?\n/),out=[];
 for(let i=0;i<lines.length;i++){
  const m=lines[i].match(/^###\s+(REQ-[A-Za-z0-9-]+)\s*[—–-]\s*(.+)$/);if(!m)continue;
  let end=i+1;while(end<lines.length&&!/^#{1,3}\s/.test(lines[end]))end++;
  check(!out.some(r=>r.id===m[1]),'기획 항목 ID 중복');
  const body=lines.slice(i,end).join('\n').trim();out.push({id:m[1],title:m[2],body,start:i+1,end});
 }
 check(out.length>0&&out.length<=500,'REQ 항목이 없거나 지원 범위를 초과했습니다');return out;
}
function specs(request){
 check(request?.profile===PROFILE&&text(request.title)&&text(request.analyst),'분석 요청 규격/제목/분석자 확인 필요');
 check(['draft','published'].includes(request.planningStatus),'기획 상태 확인 필요');
 check(request.previous===null||typeof request.previous==='object','이전 기획은 객체 또는 null이어야 합니다');
 const out=[];
 for(const role of ['current','previous','implementation']){
  const spec=request[role];if(role==='previous'&&spec===null)continue;
  check(spec&&path.isAbsolute(spec.root||'')&&Array.isArray(spec.files)&&spec.files.length>0&&spec.files.length<=100,'입력 경로와 파일 목록 확인 필요');
  const seen=new Set();
  for(const f of spec.files){relative(f.path);check(!seen.has(f.path)&&digest(f.sha256),'중복 파일 또는 해시 누락');seen.add(f.path);out.push({role,path:f.path,root:spec.root,sha256:f.sha256,key:`${role}/${f.path}`});}
  if(role!=='implementation')check(seen.has(spec.requirements),'요구사항 문서가 선택 파일에 없습니다');
 }
 return out;
}
export function analyze(request,contents){
 const inputs=specs(request),byKey=new Map(inputs.map(i=>[i.key,i]));
 check(Array.isArray(request.limits)&&request.limits.every(text),'분석 제외 범위 확인 필요');
 for(const input of inputs)check(contents.has(input.key)&&hash(contents.get(input.key))===input.sha256,`선택 원본이 바뀌었습니다: ${input.key}`);
 const current=requirements(contents.get(`current/${request.current.requirements}`).toString('utf8'));
 const previous=request.previous?requirements(contents.get(`previous/${request.previous.requirements}`).toString('utf8')):null;
 const old=new Map((previous||[]).map(r=>[r.id,r])),now=new Map(current.map(r=>[r.id,r]));
 const changes=previous?[...new Set([...old.keys(),...now.keys()])].flatMap(id=>{
  const a=old.get(id),b=now.get(id);if(a?.body===b?.body)return [];
  return [{id,kind:!a?'added':!b?'removed':'modified',before:a?.body||null,after:b?.body||null}];
 }):[];
 const validIds=new Set([...now.keys(),...old.keys()]);
 check(Array.isArray(request.findings)&&request.findings.length<=200,'분석 항목 목록 확인 필요');
 const ids=new Set();
 const findings=request.findings.map(f=>{
  check(f&&text(f.id)&&!ids.has(f.id),'분석 ID 중복/누락');ids.add(f.id);
  check(Array.isArray(f.requirementIds)&&f.requirementIds.length>0&&new Set(f.requirementIds).size===f.requirementIds.length&&f.requirementIds.every(id=>validIds.has(id)),'분석의 요구사항 연결 오류');
  for(const k of ['title','currentBehavior','neededWork','owner','question'])check(text(f[k]),`분석 설명 누락: ${k}`);
  check(['difference','needs_confirmation'].includes(f.assessment),'지원하지 않는 판정');
  check(Array.isArray(f.citations)&&f.citations.length>0&&f.citations.length<=30,'근거 누락');
  const citations=f.citations.map(c=>{
   const input=byKey.get(c.source);check(input&&Number.isInteger(c.start)&&Number.isInteger(c.end)&&c.start>0&&c.end>=c.start&&c.end-c.start<40&&text(c.quote),'근거 위치 오류');
   const lines=contents.get(c.source).toString('utf8').split(/\r?\n/);check(c.end<=lines.length&&lines.slice(c.start-1,c.end).join('\n').includes(c.quote),'인용문이 해당 코드/문서 줄에 없습니다');
   return {...c,sha256:input.sha256};
  });
  check(citations.some(c=>c.source.startsWith('implementation/')),'개발 근거 누락');
  for(const id of f.requirementIds){
   const r=now.get(id)||old.get(id),role=now.has(id)?'current':'previous',spec=request[role];
   check(citations.some(c=>c.source===`${role}/${spec.requirements}`&&c.start>=r.start&&c.end<=r.end),'요구사항 본문 근거 누락: '+id);
  }
  check(Array.isArray(f.risks)&&f.risks.length>0&&f.risks.length<=20,'영향 후보 누락');
  for(const r of f.risks){
   check(text(r.surface)&&text(r.effect)&&text(r.reason)&&Array.isArray(r.citationIndexes)&&r.citationIndexes.length>0&&r.citationIndexes.every(i=>Number.isInteger(i)&&i>=0&&i<citations.length),'영향 경로 근거 누락');
  }
  check(Array.isArray(f.retest)&&f.retest.length>0&&f.retest.every(text),'재검증 항목 누락');
  return {...f,citations,risks:f.risks.map(r=>({...r,certainty:'candidate'})),agreement:'unconfirmed'};
 });
 const coverage=current.map(r=>({id:r.id,title:r.title,requirement:r.body,change:previous?(changes.find(c=>c.id===r.id)?.kind||'unchanged'):'unknown',findings:findings.filter(f=>f.requirementIds.includes(r.id)).map(f=>f.id)}));
 return {profile:PROFILE,title:request.title,analyst:request.analyst,planningStatus:request.planningStatus,previousAvailable:!!previous,changes,coverage,findings,limits:request.limits||[],closureEligible:false,method:'analyst_review_with_verified_citations'};
}
function gitState(root){
 try{const git=process.env.RELEASEKIT_GIT||'git',opts={cwd:root,encoding:'utf8',stdio:['ignore','pipe','pipe'],timeout:10000,maxBuffer:4*1024*1024};
  return {head:execFileSync(git,['rev-parse','HEAD'],opts).trim(),dirty:execFileSync(git,['status','--porcelain','--untracked-files=normal'],opts).trim().length>0};
 }catch{return {head:null,dirty:null};}
}
export function requestMarkdown(result){
 const out=[`# 개발 전 영향 검토 요청 — ${result.title}`,'','승인·개발 착수 지시가 아닌 검토 요청 초안입니다. 외부 전달하지 않았습니다.',`분석: ${result.id||'생성 중'} · 분석자: ${result.analyst}`,result.previousAvailable?'이전→현재 기획 문구 변경을 포함합니다.':'이전 기획 없음: 신규 변경 목록이 아닌 현재 기획 대비 차이입니다.',''];
 out.push('## 받으신 개발 담당자가 할 일','1. 아래 코드 근거와 현재 개발 버전을 대조하고 분석 내용이 맞는지 확인해 주세요.','2. 실제 수정 범위와 예상 영향, 추가 확인이 필요한 기획 질문을 항목별로 답변해 주세요.','3. 기획 담당자와 반영 범위·담당·검수 기준을 합의한 뒤 구현 작업으로 전환해 주세요. 이 요청만으로 개발 착수가 확정되지는 않습니다.','','## 회신 방법','이 요청을 전달한 기획 담당자에게 기존 전달 채널로 아래 답변 양식을 보내 주세요. 별도 회신 주소나 기한은 지정되어 있지 않습니다.','기획 담당자는 Studio의 같은 분석 결과에서 해당 항목을 선택하고, 개발 답변은 개발 검토 의견, 처리 방향은 기획 판단으로 기록합니다. 답변은 자동 수집되지 않습니다.','근거 경로는 분석 사본 안의 경로입니다. 접근할 수 없다면 요청자에게 해당 기획·코드 사본 또는 저장소 접근 정보를 요청하세요.','','## 합의 후 다음 작업','합의한 범위로 구현·테스트하고 변경 코드 버전, 수행한 테스트와 결과, 미확인 사항을 회신해 주세요. 기획 담당자는 검수 결과를 기록하고 변경된 코드로 다시 분석합니다. 새 분석에서는 이전 기록에 후속 확인을 남깁니다.','예상 영향·미확인 항목을 자동으로 해결 완료나 공동 승인으로 처리하지 않습니다.','');
 for(const f of result.findings){out.push(`## ${f.title}`,`검토 항목 ID: ${f.id}`,`대상: ${f.requirementIds.join(', ')} · 확인 담당 영역: ${f.owner}`,`현재 코드: ${f.currentBehavior}`,`필요 작업: ${f.neededWork}`,...f.risks.map(r=>`예상 영향(미확정): ${r.surface} — ${r.effect} / 경로: ${r.reason}`),`확인 질문: ${f.question}`,...f.retest.map(t=>`- 재검증: ${t}`),...f.citations.map(c=>`- 근거: ${c.source}:${c.start}-${c.end} [${c.sha256}]`),'');}
 out.push('## 항목별 답변 양식',`- 분석 ID: ${result.id||'생성 중'}`, '- 검토 항목 ID / 요구사항 ID: [위 항목의 ID]', '- 답변자 / 담당 영역 / 확인한 코드 버전: [작성]', '- 분석 확인: [동의 / 정정 필요 / 확인 불가] 및 코드 근거', '- 필요한 수정 작업과 제외 범위: [작성]', '- 영향받는 기능과 추가 테스트: [작성]', '- 기획에서 결정할 질문: [작성 또는 없음]', '- 후속 작업 / 담당 / 예상 일정: [협의할 내용 작성]', '- 구현 후 회신: [변경 코드 버전·테스트 결과·미확인 사항]', '', '항목마다 양식을 복사해 작성해 주세요. 확인하지 않은 내용은 확인 불가로 남깁니다.', '', '## 근거가 부족한 기획 항목',...result.coverage.filter(c=>!c.findings.length).map(c=>`- ${c.id} ${c.title}: 영향 없음이 아니라 추가 분석 필요`));
 return out.join('\n');
}
export async function createBundle(request,output){
 const inputs=specs(request),resolved=path.resolve(output);
 const dest=path.join(await fs.realpath(path.dirname(resolved)),path.basename(resolved));
 for(const s of [request.current,request.previous,request.implementation].filter(Boolean)){
  const root=await fs.realpath(s.root);s.root=root;const rel=path.relative(root,dest);check(rel.startsWith('..'+path.sep)||rel==='..','출력은 입력 저장소 밖이어야 합니다');
 }
 const contents=new Map(),budget={bytes:0};
 for(const i of inputs)contents.set(i.key,await readSafe(i.root,i.path,budget));
 const result=analyze(request,contents);
 check(Array.isArray(result.limits)&&result.limits.every(text),'분석 제외 범위 확인 필요');
 result.id=randomUUID();result.createdAt=new Date().toISOString();result.repositories={};
 for(const role of ['current','previous','implementation'])if(request[role])result.repositories[role]=gitState(request[role].root);
 // Refuse a mixed snapshot if a source changes while collecting/reviewing it.
 for(const i of specs(request))check(hash(await readSafe(i.root,i.path))===i.sha256,'분석 중 원본이 변경되었습니다');
 await fs.mkdir(dest,{recursive:false});
 const artifacts=[];
 async function write(name,raw){await fs.mkdir(path.dirname(path.join(dest,name)),{recursive:true});await fs.writeFile(path.join(dest,name),raw,{flag:'wx'});artifacts.push({path:name,sha256:hash(raw)});}
 await write('request.json',JSON.stringify(request,null,2));
 for(const [name,raw]of contents)await write(`sources/${name}`,raw);
 await write('analysis.json',JSON.stringify(result,null,2));await write('review-request.md',requestMarkdown(result));
 const marker={profile:PROFILE,status:'completed',artifacts};await fs.writeFile(path.join(dest,'collection.json'),JSON.stringify(marker,null,2),{flag:'wx'});
 return result;
}
export async function loadBundle(directory,expectedHash){
 const root=await fs.realpath(directory),budget={bytes:0},raw=await readSafe(root,'collection.json',budget);
 if(expectedHash)check(hash(raw)===expectedHash,'등록된 보고 해시와 다릅니다');
 const marker=JSON.parse(raw);check(marker.profile===PROFILE&&marker.status==='completed'&&Array.isArray(marker.artifacts)&&marker.artifacts.length<=310,'완료 보고 규격 오류');
 const data=new Map();for(const a of marker.artifacts){relative(a.path);check(digest(a.sha256)&&!data.has(a.path)&&a.path!=='collection.json','artifact 오류');const bytes=await readSafe(root,a.path,budget);check(hash(bytes)===a.sha256,'보고 자료가 변경되었습니다');data.set(a.path,bytes);}
 check(['request.json','analysis.json','review-request.md'].every(k=>data.has(k)),'필수 자료 누락');
 const request=JSON.parse(data.get('request.json')),result=JSON.parse(data.get('analysis.json')),contents=new Map();
 for(const i of specs(request)){check(data.has(`sources/${i.key}`),'선택 원본 누락');contents.set(i.key,data.get(`sources/${i.key}`));}
 const computed=analyze(request,contents);
 for(const [k,v]of Object.entries(computed))check(JSON.stringify(result[k])===JSON.stringify(v),'보고와 입력 근거의 판정 불일치');
 check(text(result.id)&&text(result.createdAt)&&result.repositories&&typeof result.repositories==='object','실행 정보 누락');
 for(const role of ['current','previous','implementation'])if(request[role])check(result.repositories[role]&&[null,true,false].includes(result.repositories[role].dirty)&&(result.repositories[role].head===null||/^[a-f0-9]{40,64}$/.test(result.repositories[role].head)),'형상 정보 오류');
 check(data.get('review-request.md').toString()===requestMarkdown(result),'검토 요청서가 분석과 다릅니다');
 return {result,request,directory:root,collectionHash:hash(raw)};
}
export async function checkFreshness(bundle){
 const files=[];for(const i of specs(bundle.request)){let status;try{status=hash(await readSafe(i.root,i.path))===i.sha256?'current':'stale';}catch{status='unknown';}files.push({source:i.key,status});}
 const repositories=[];
 for(const role of ['current','previous','implementation'])if(bundle.request[role]){
  const now=gitState(bundle.request[role].root),old=bundle.result.repositories[role];repositories.push({role,status:!now.head||!old.head?'unknown':now.head!==old.head||now.dirty!==old.dirty?'stale':'current'});
 }
 const states=[...files,...repositories].map(f=>f.status);
 return {checkedAt:new Date().toISOString(),status:states.includes('stale')?'stale':states.includes('unknown')?'unknown':'current',files,repositories,scope:'선택 파일의 현재 바이트와 저장소 HEAD·dirty 상태. 선택하지 않은 코드 내용은 검사하지 않음'};
}
