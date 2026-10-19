import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';
const studio=process.argv[4];
if (!studio) throw new Error('usage: node tests/verify-studio.mjs <fixtures> <plugin-version> <studio-root>');
const {scanProject}=await import(pathToFileURL(`${studio}/electron/releasekit.mjs`));
const {readCoachStatus}=await import(pathToFileURL(`${studio}/electron/coach-status.mjs`));
import {execFileSync} from 'node:child_process';
const root=process.argv[2];
const version=process.argv[3]||'1.0.1';
for(const track of ['lite','standard','large']) {
 const dir=`${root}/fresh-${track}`;
 const s=await scanProject(dir);
 assert.equal(s.projectKit.kitVersion,version);
 for(const key of ['requirements','policies','screens','flows','tests']) assert.equal(s.summary[key],0,`${track} ${key}`);
 assert(s.feats.every(x=>x.count===0));
 execFileSync('python3',[`${dir}/scripts/coach-status.py`,'--project',dir,'--stage','requirements','--next','첫 요구사항 정리하자']);
 const c=await readCoachStatus(dir);
 assert(c.usable);assert.equal(c.plugin.version,version);
 console.log(`PASS Studio fresh ${track}: zero artifacts, manifest and coach status`);
}
const old=await scanProject(`${root}/existing`);
assert.equal(old.projectKit.kitVersion,version);
assert.equal(old.summary.requirements,1);
assert.equal(old.summary.policies,1);
assert.equal(old.summary.screens,1);
console.log('PASS Studio upgraded authored REQ/POL/SCR preserved and counted');
