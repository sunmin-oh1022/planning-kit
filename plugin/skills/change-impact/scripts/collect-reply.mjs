import fs from 'node:fs/promises';
import {collectReply} from './development-report.mjs';
try{
 const [input,output,...extra]=process.argv.slice(2);
 if(!input||!output||extra.length)throw Error('사용: node <skill>/scripts/collect-reply.mjs 입력.json 새답변.json');
 const stat=await fs.stat(input);if(stat.size>1024*1024)throw Error('입력은 1MiB 이하입니다');
 const result=await collectReply(JSON.parse(await fs.readFile(input,'utf8')),output);
 console.log(JSON.stringify({status:'collected_not_executed',caseId:result.caseId,files:result.developmentEvidence.files.length}));
}catch(e){console.error(e.message);process.exitCode=1;}
