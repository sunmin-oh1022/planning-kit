import fs from 'node:fs/promises';
import {createBundle,loadBundle,checkFreshness} from './core.mjs';
import {prepareRequest} from './prepare.mjs';
try {
 const [command,input,output]=process.argv.slice(2);
 if(command==='prepare'&&input&&output)console.log(JSON.stringify(await prepareRequest(JSON.parse(await fs.readFile(input,'utf8')),output)));
 else if(command==='create'&&input&&output){const r=await createBundle(JSON.parse(await fs.readFile(input,'utf8')),output);console.log(JSON.stringify({id:r.id,requirements:r.coverage.length,findings:r.findings.length,output}));}
 else if(command==='check'&&input)console.log(JSON.stringify(await checkFreshness(await loadBundle(input)),null,2));
 else if(command==='verify'&&input){const r=await loadBundle(input);console.log(JSON.stringify({valid:true,id:r.result.id}));}
 else throw Error('사용: node cli.mjs prepare selection.json 새요청.json | create request.json 새폴더 | verify 보고폴더 | check 보고폴더');
}catch(e){console.error(e.message);process.exitCode=1;}
