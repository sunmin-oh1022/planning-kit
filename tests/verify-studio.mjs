// Planning Kit 산출물을 Studio Next 의 실제 판독기(core/scan.mjs)로 읽어 제품 계약(docs/PRODUCT-CONTRACT.md §3)을 확인한다.
// 2026-11-27 까지는 옛 Releasekit Studio(electron/releasekit.mjs)로 돌렸다. 그 앱은 더 이상 업데이트하지 않아 Studio Next 로 바꿨다.
//
// 사용: node tests/verify-studio.mjs <fixtures> <plugin-version> <studio-next-root>
//   <fixtures> 는 tests/verify-upgrade.py 의 작업 폴더(fresh-lite·fresh-standard·fresh-large·existing)다.
//
// Studio Next 는 kit.json 의 kitVersion 을 화면에 쓰지 않는다. 버전은 픽스처가 그 설치기로 만들어졌는지만 확인한다.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const [root, version, studio] = process.argv.slice(2);
if (!root || !version || !studio) throw new Error('usage: node tests/verify-studio.mjs <fixtures> <plugin-version> <studio-next-root>');
const { scanProject } = await import(pathToFileURL(path.join(studio, 'core/scan.mjs')));
const NOW = new Date('2026-11-27T12:00:00+09:00');
const failures = [];
const check = (label, fn) => {
  try {
    fn();
  } catch (error) {
    failures.push(`${label}: ${error.message.split('\n')[0]}`);
  }
};
const kitVersionOf = (dir) => JSON.parse(fs.readFileSync(path.join(dir, '.planning/kit.json'), 'utf8')).kitVersion;

// 1) 신규 세팅 — 빈 산출물·기본 문서·첫 할 일·코치 기록
for (const track of ['lite', 'standard', 'large']) {
  const dir = path.join(root, `fresh-${track}`);
  const label = `fresh ${track}`;
  check(`${label} 설치 버전`, () => assert.equal(kitVersionOf(dir), version));
  execFileSync('python3', [path.join(dir, 'scripts/coach-status.py'), '--project', dir, '--stage', 'requirements', '--next', '첫 요구사항 정리하자']);
  const snap = await scanProject(dir, { now: NOW });
  check(`${label} 구조`, () => assert.equal(snap.project.layout, 'type-first'));
  check(`${label} 경고 없음`, () => assert.deepEqual(snap.warnings.map((w) => w.message), []));
  // 계약 §3.3 — 예시·플레이스홀더는 0건으로 센다
  check(`${label} 산출물 0건(예시 제외)`, () => {
    const counted = snap.artifacts.map((a) => `${a.id}(${a.file})`);
    assert.deepEqual(counted, [], `예시를 산출물로 셈 — ${counted.join(', ')}`);
  });
  check(`${label} 요건 0건`, () => assert.equal(snap.requirements.length, 0));
  check(`${label} 빠진 기본 문서 없음`, () => assert.deepEqual(snap.domains.flatMap((d) => d.missingDocs), []));
  check(`${label} 첫 할 일은 첫 요건`, () => assert.ok(snap.actions[0]?.id.endsWith(':no-req'), snap.actions[0]?.id));
  // 계약 §3.2 — 코치 브리핑
  check(`${label} 코치 기록`, () => {
    assert.equal(snap.project.coach?.stage, 'requirements');
    assert.equal(snap.project.coach?.next, '첫 요구사항 정리하자');
  });
  console.log(`${failures.some((f) => f.startsWith(label)) ? 'FAIL' : 'PASS'} Studio Next ${label}`);
}

// 2) 업그레이드한 기존 프로젝트 — 사용자가 쓴 REQ·POL·SCR 를 그대로 센다
{
  const dir = path.join(root, 'existing');
  const snap = await scanProject(dir, { now: NOW });
  check('existing 설치 버전', () => assert.equal(kitVersionOf(dir), version));
  check('existing REQ·POL·SCR', () => {
    const ids = snap.artifacts.map((a) => a.id);
    for (const id of ['REQ-001', 'POL-001', 'SCR-001']) assert.ok(ids.includes(id), `${id} 없음`);
    assert.equal(snap.requirements.length, 1);
  });
  console.log(`${failures.some((f) => f.startsWith('existing')) ? 'FAIL' : 'PASS'} Studio Next upgraded authored REQ/POL/SCR`);
}

// 3) 구조 선언(layout, 계약 §3.1) — 요건을 아직 안 쓴 도메인 폴더도 선언대로 읽는다
{
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'verify-studio-layout-'));
  fs.cpSync(path.join(root, 'fresh-large'), dir, { recursive: true });
  const kit = JSON.parse(fs.readFileSync(path.join(dir, '.planning/kit.json'), 'utf8'));
  kit.layout = { version: 1, id: { order: 'domain-first' }, domains: { root: 'docs/{DOMAIN}' }, referenceOnly: ['docs/evidence/'] };
  fs.writeFileSync(path.join(dir, '.planning/kit.json'), JSON.stringify(kit, null, 2));
  fs.mkdirSync(path.join(dir, 'docs/STR'), { recursive: true });
  fs.mkdirSync(path.join(dir, 'docs/KYC'), { recursive: true });
  fs.writeFileSync(path.join(dir, 'docs/STR/REQ.md'), '# STR\n\n### STR-REQ-001 — 보고 대상 조회\n- status: draft\n');
  fs.writeFileSync(path.join(dir, 'docs/KYC/PRD.md'), '# KYC\n');
  const snap = await scanProject(dir, { now: NOW });
  check('layout 선언 출처', () => assert.equal(snap.project.layoutSource, 'kit'));
  check('layout 도메인', () => assert.deepEqual(snap.domains.map((d) => d.code), ['KYC', 'STR']));
  check('layout 요건', () => assert.deepEqual(snap.requirements.map((r) => r.id), ['STR-REQ-001']));
  fs.rmSync(dir, { recursive: true, force: true });
  console.log(`${failures.some((f) => f.startsWith('layout')) ? 'FAIL' : 'PASS'} Studio Next domain-first layout declaration`);
}

if (failures.length) {
  console.error(`\n계약과 다르게 읽은 곳 ${failures.length}건:`);
  for (const f of failures) console.error(`  ✗ ${f}`);
  process.exit(1);
}
console.log('\nPASS Studio Next 교차 검증');
