import fs from 'node:fs/promises';
import path from 'node:path';
import {PROFILE,readSafe,hash,analyze} from './core.mjs';

// Prepare evidence inputs only. Semantic findings must be authored separately.
export async function prepareRequest(selection, output) {
 const request={profile:PROFILE,title:selection.title,analyst:selection.analyst,planningStatus:selection.planningStatus,previous:null,limits:selection.limits,findings:[]};
 if(selection.previous===undefined)throw Error('previous를 명시하세요. 이전 기준이 없으면 null입니다');
 const contents=new Map(),budget={bytes:0};
 for(const role of ['current','previous','implementation']) {
  const source=selection[role];if(role==='previous'&&source===null)continue;
  if(!source||!path.isAbsolute(source.root||'')||!Array.isArray(source.files)||!source.files.length||source.files.length>100)throw Error('입력 경로·파일 목록 확인 필요');
  const root=await fs.realpath(source.root),files=[],seen=new Set();
  for(const file of source.files) {
   if(typeof file!=='string'||seen.has(file))throw Error('파일 경로는 중복 없는 문자열 목록이어야 합니다');seen.add(file);
   const raw=await readSafe(root,file,budget);
   new TextDecoder('utf-8',{fatal:true}).decode(raw);
   if(raw.includes(0))throw Error('텍스트 파일만 지원합니다');
   files.push({path:file,sha256:hash(raw)});contents.set(`${role}/${file}`,raw);
  }
  request[role]={root,files,...(role==='implementation'?{}:{requirements:source.requirements})};
 }
 const result=analyze(request,contents);
 const resolved=path.resolve(output),dest=path.join(await fs.realpath(path.dirname(resolved)),path.basename(resolved));
 for(const role of ['current','previous','implementation']) {
  const source=request[role];if(!source)continue;
  const rel=path.relative(source.root,dest);
  if(rel!== '..'&&!rel.startsWith(`..${path.sep}`))throw Error('출력은 입력 저장소 밖이어야 합니다');
  for(const file of source.files)if(hash(await readSafe(source.root,file.path))!==file.sha256)throw Error('입력 준비 중 원본 변경');
 }
 await fs.writeFile(dest,JSON.stringify(request,null,2)+'\n',{flag:'wx'});
 return {status:'prepared_not_analyzed',output:dest,requirements:result.coverage.length,files:contents.size,previousAvailable:result.previousAvailable,findings:0,closureEligible:false};
}
