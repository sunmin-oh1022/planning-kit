"""Integration: install old payload, customize project, upgrade without changing authored files."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import zipfile
import sys

REPO=Path(__file__).resolve().parents[1]
old=Path(sys.argv[1])
work=Path(sys.argv[2]);work.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(old) as z:z.extractall(work/'old')
old_installer=work/'old/kit/tools/kit-install'
new_installer=Path(sys.argv[3]) if len(sys.argv)>3 else REPO/'tools/kit-install'
packs=('designspec','spec-verify','decision-log','ux-review','automation-hooks','confluence-sync')
def run(*args):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True)
 if p.returncode:raise RuntimeError(p.stdout+p.stderr)
 return p.stdout
for track in ('lite','standard','large'):
 project=work/('fresh-'+track)
 run('python3',new_installer,'core',project,'--track',track)
 for pack in packs:run('python3',new_installer,'pack',pack,project)
 out=run('bash',project/'scripts/check-docs.sh')
 assert 'ALL GREEN' in out,out
 assert (project/'scripts/check-designspec.py').is_file()
 assert not (project/'docs/designspec-audit.json').exists()
 assert (project/'CLAUDE.md').read_text().count('<!-- pack:designspec begin -->')==2
 print('PASS fresh',track)
project=work/'existing'
run('python3',old_installer,'core',project,'--track','standard')
for pack in packs:run('python3',old_installer,'pack',pack,project)
custom={
 'docs/screens/SCR-001.md':'# SCR-001 — 회원 등록\n\n확정된 프로젝트 팝업 정의. ESC 닫기 금지.\n',
 'docs/POL.md':'# 정책\n\n### POL-001\nESC로 닫지 않는다.\n',
 'docs/REQ.md':'# 요구사항\n\n### REQ-001 — 회원 등록\n- status: approved\n',
 'docs/REVIEW.md':'# 기존 검토 기록\n확정 정책 유지\n',
 'prototype/existing.designspec.html':'<html>기존 확정 설계서</html>',
 'prototype/existing_v1.0.html':'<html>배포 동결본</html>',
 'prototype/existing_v1.0.pdf':'%PDF-existing',
 'prototype/.baseline/existing.designspec.html':'<html>기존 baseline</html>',
 'rules/ux/common.md':(project/'rules/ux/common.md').read_text()+'\n사용자 고유 규칙\n',
 'scripts/check-project.sh':(project/'scripts/check-project.sh').read_text()+'\n# custom user check\n',
}
for file,text in custom.items():
 p=project/file;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
settings=project/'.claude/settings.json'
settings.write_text(json.dumps({'hooks':{'customUserHook':[{'command':'preserve-me'}]},'projectSetting':True}))
protected={p.relative_to(project).as_posix():p.read_bytes() for p in project.rglob('*') if p.is_file() and (p.is_relative_to(project/'docs') or p.is_relative_to(project/'prototype') or p.name in ('CLAUDE.md','HISTORY.md','DEVLOG.md','ROADMAP.md','SHARE.md') or p.relative_to(project).as_posix() in custom)}
protected['.claude/settings.json']=(project/'.claude/settings.json').read_bytes()
# Kit templates/renderers are mechanisms; only authored prototype files are immutable.
protected={k:v for k,v in protected.items() if not k.startswith('prototype/') or k in custom}
run('python3',new_installer,'core',project)
for pack in packs:run('python3',new_installer,'pack',pack,project)
changed=[k for k,v in protected.items() if (project/k).read_bytes()!=v]
assert not changed,changed
old_rule=(work/'old/kit/core/rules/ux/common.md').read_bytes()
new_rule=(new_installer.parent.parent/'core/rules/ux/common.md').read_bytes()
assert (project/'rules/ux/common.md.kit-new').exists() == (old_rule != new_rule)
assert not (project/'docs/designspec-audit.json').exists()
# A repeat upgrade also preserves all authored bytes.
run('python3',new_installer,'core',project)
for pack in packs:run('python3',new_installer,'pack',pack,project)
assert not [k for k,v in protected.items() if (project/k).read_bytes()!=v]
print('PASS existing authored files preserved:',len(protected),'including repeat upgrade and rule conflict')
(work/'results.json').write_text(json.dumps({'freshTracks':['lite','standard','large'],'preservedFiles':len(protected),'existing':str(project),'fresh':str(work/'fresh-standard')},indent=2))
