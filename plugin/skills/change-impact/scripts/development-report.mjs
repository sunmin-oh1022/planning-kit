import fs from 'node:fs/promises';
import path from 'node:path';
import {hash,readSafe,relative} from './core.mjs';
const check=(ok,message)=>{if(!ok)throw Error(message);};
const text=v=>typeof v==='string'&&v.trim().length>0&&v.length<=12000;
export function validateDevelopmentEvidence(value){
 check(value?.profile==='selected-code-evidence/0.1'&&['client','server'].includes(value.component),'개발 근거 프로파일·담당 영역 확인 필요');
 check(text(value.root)&&path.isAbsolute(value.root)&&text(value.codeVersion)&&value.versionVerification==='declared'&&value.testExecution==='not_executed','코드 버전·실행 여부 확인 필요');
 check(Array.isArray(value.files)&&value.files.length>0&&value.files.length<=40,'선택 파일은 1~40개여야 합니다');
 const seen=new Set();let bytes=0;
 for(const f of value.files){relative(f.path);check(!seen.has(f.path),'중복 파일');seen.add(f.path);check(['code','test-log'].includes(f.kind)&&typeof f.text==='string'&&!f.text.includes('\0')&&hash(f.text)===f.sha256,'근거 파일 종류·해시 오류');bytes+=Buffer.byteLength(f.text);}
 check(value.files.some(f=>f.kind==='code'),'코드 파일이 필요합니다');check(bytes<=512*1024,'근거 사본 합계는 512KiB 이하입니다');return value;
}
export async function collectReply(input,output){
 const v=input.reply;
 check(v?.profile==='impact-reply/0.1','Studio에서 복사한 답변 양식이 필요합니다');
 for(const k of ['replyId','caseId','reportId','collectionHash','findingId','author','observation','work','risks','questions'])check(text(v[k]),`답변 ${k} 입력 필요`);
 const source=input.source;check(source&&path.isAbsolute(source.root)&&Array.isArray(source.files)&&source.files.length<=40,'수집 대상 확인 필요');
 const root=await fs.realpath(source.root),dest=path.join(await fs.realpath(path.dirname(path.resolve(output))),path.basename(output));
 const rel=path.relative(root,dest);check(rel==='..'||rel.startsWith('..'+path.sep)||path.isAbsolute(rel),'출력은 코드 저장소 밖의 새 파일이어야 합니다');
 const files=[];
 for(const file of source.files){const raw=await readSafe(root,file.path);check(raw.length<=512*1024,'선택 파일이 512KiB를 초과합니다');files.push({path:file.path,kind:file.kind,sha256:hash(raw),text:new TextDecoder('utf-8',{fatal:true}).decode(raw)});}
 const developmentEvidence=validateDevelopmentEvidence({profile:'selected-code-evidence/0.1',component:source.component,root,codeVersion:source.codeVersion,versionVerification:'declared',testExecution:'not_executed',files});
 for(const f of files)check(hash(await readSafe(root,f.path))===f.sha256,'수집 중 원본 변경');
 const result={...v,evidence:`${source.component} · 코드 버전(작성자 입력): ${source.codeVersion}\n${files.map(f=>`${f.kind}: ${f.path} [${f.sha256}]`).join('\n')}\n테스트는 실행하지 않았으며 로그는 첨부 사본입니다.`,developmentEvidence};
 await fs.writeFile(dest,JSON.stringify(result,null,2),{flag:'wx'});return result;
}
