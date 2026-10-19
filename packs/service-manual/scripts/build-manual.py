#!/usr/bin/env python3
"""Build an evidence-linked offline manual. Python standard library only."""
import argparse, hashlib, html, json, shutil
from pathlib import Path

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def local(root, name):
 p=(root/name).resolve()
 if not p.is_relative_to(root.resolve()): raise ValueError('Path outside config folder: '+name)
 return p

def validate(c, root):
 errors=[]; ids=set(); covered=set()
 for field in ('service','console','version'):
  if not c.get(field): errors.append('Missing '+field)
 if not c.get('pages'): errors.append('No pages')
 for p in c.get('pages',[]):
  pid=p.get('id','')
  if not pid or any(x not in 'abcdefghijklmnopqrstuvwxyz0123456789-' for x in pid) or pid in ids: errors.append('Invalid/duplicate page id: '+pid)
  ids.add(pid)
  if not p.get('title') or not p.get('path'): errors.append(pid+': missing title/path')
  steps=p.get('steps',[]); nums={str(x['number']) for x in steps}
  if len(nums)!=len(steps): errors.append(pid+': duplicate step number')
  for step in steps:
   if not all(step.get(k) for k in ('title','action','result')): errors.append(pid+': incomplete action/result')
  for shot in p.get('screenshots',[]):
   image=local(root,shot['image']); source=local(root,shot['source'])
   if not image.is_file() or not source.is_file(): errors.append(pid+': missing screenshot/source'); continue
   if shot.get('source_sha256')!=digest(source): errors.append(pid+': stale source evidence')
   if shot.get('image_sha256')!=digest(image): errors.append(pid+': stale image evidence')
   if not shot.get('capture_id'): errors.append(pid+': missing capture provenance')
   for mark in shot.get('marks',[]):
    if str(mark['number']) not in nums: errors.append(pid+': mark without explanation')
    if any(not 0<=mark[k]<=1 for k in ('x','y','w','h')) or mark['x']+mark['w']>1.001 or mark['y']+mark['h']>1.001: errors.append(pid+': invalid mark bounds')
  if not p.get('screenshots'): errors.append(pid+': no real screenshot')
  covered.update(p.get('covers',[]))
 inventory=c.get('inventory',[])
 if not inventory: errors.append('No component/event inventory')
 item_ids=[x['id'] for x in inventory]
 if len(set(item_ids))!=len(item_ids): errors.append('Duplicate inventory IDs')
 for item in inventory:
  if not item.get('source') or not item.get('selector'): errors.append(item['id']+': missing source/selector')
  elif not local(root,item['source']).is_file(): errors.append(item['id']+': missing inventory source')
  if item['id'] not in covered and not item.get('exclusion_reason'): errors.append('Uncovered: '+item['id'])
 for cid in covered-set(item_ids): errors.append('Unknown coverage ID: '+cid)
 return errors

def build(config, out):
 c=json.loads(config.read_text()); root=config.parent; errors=validate(c,root)
 if errors: raise ValueError('\n'.join(errors))
 if out.exists(): raise ValueError('Output exists; choose a new review directory')
 out.mkdir(parents=True); (out/'assets').mkdir()
 kit=Path(__file__).resolve().parent.parent/'manual-kit'
 for name in ('manual.css','manual.js'): shutil.copy2(kit/name,out/name)
 e=lambda s:html.escape(str(s),quote=True)
 footer=lambda n:f'<footer>{e(c["service"])} · {e(c["console"])}<span>{n:02} / {len(c["pages"])+2:02}</span></footer>'
 header=f'<div class="brand">{e(c.get("brand_label", c["service"] + " / " + c["console"]))}</div>'
 summary=c.get("cover_summary") or " · ".join(dict.fromkeys(p.get("group","이용 안내") for p in c["pages"]))
 parts=[f'<section class="page cover" id="cover">{header}<div class="cover-body"><p class="kicker">{e(c["service"])}</p><h1>{e(c["console"])} 이용 가이드</h1><div class="cover-rule"></div><p class="cover-summary">{e(summary)}</p></div>{footer(1)}</section>']
 links=''.join(f'<a href="#{e(p["id"])}">{i:02}　{e(p["title"])}</a>' for i,p in enumerate(c['pages'],1))
 parts.append(f'<section class="page" id="contents">{header}<h1>목차</h1><div class="toc">{links}</div>{footer(2)}</section>')
 groups={}
 for i,p in enumerate(c['pages'],3):
  groups.setdefault(p.get('group','이용 안내'),[]).append(p)
  shots=[]
  for j,shot in enumerate(p['screenshots']):
   src=local(root,shot['image']); dest=f'assets/{p["id"]}-{j}{src.suffix}';shutil.copy2(src,out/dest)
   marks=e(json.dumps(shot.get('marks',[])))
   shots.append(f'<figure data-marks="{marks}"><img src="{dest}" alt="{e(p["title"])} 화면"><div class="marks"></div></figure>')
  steps=''.join(f'<article><b class="number">{e(s["number"])}</b><div><h3>{e(s["title"])}</h3><p>{e(s["action"])}</p><p>{e(s["result"])}</p>'+ (f'<p>{e(s["next"])}</p>' if s.get('next') else '')+''.join(f'<aside>{e(x)}</aside>' for x in s.get('exceptions',[]))+'</div></article>' for s in p.get('steps',[]))
  notes=''.join(f'<aside>{e(x)}</aside>' for x in p.get('notes',[]))
  parts.append(f'<section class="page instruction" id="{e(p["id"])}">{header}<h1>{e(p["title"])}</h1><div class="path">메뉴 위치　{e(p["path"])}</div><div class="body"><div class="visual count-{len(shots)}">'+ '<div class="arrow">↓ 이어서 확인</div>'.join(shots)+f'</div><div class="copy">{steps}{notes}</div></div>{footer(i)}</section>')
 nav=''.join('<section class="nav-group"><h2><span class="group-number">'+f'{i:02}'+'</span>'+e(g)+'</h2><div>'+''.join(f'<a href="#{e(p["id"])}">{e(p["title"])}<span aria-hidden="true">↗</span></a>' for p in ps)+'</div></section>' for i,(g,ps) in enumerate(groups.items(),1))
 theme=c.get('theme',{}); settings={'badge':theme.get('badge','#d92d20'),'panel':theme.get('panel','#fafafb'),'badge-size':str(theme.get('badge_size',22))+'px'}
 # Validate values rather than interpolating arbitrary CSS.
 import re
 if not all(re.fullmatch(r'#[0-9a-fA-F]{6}',settings[k]) for k in ('badge','panel')) or not isinstance(theme.get('badge_size',22),int) or not 16<=theme.get('badge_size',22)<=40: raise ValueError('Invalid theme')
 selection_url=c.get('manual_selection_url','#contents')
 from urllib.parse import urlsplit
 if urlsplit(selection_url).scheme or selection_url.startswith('//') or any(ch in selection_url for ch in '\n\r'): raise ValueError('Manual selection URL must be relative or a fragment')
 selection=f'<a class="manual-select" href="{e(selection_url)}">매뉴얼 선택</a>'
 css=':root{'+''.join('--'+k+':'+v+';' for k,v in settings.items())+'}'
 (out/'theme.css').write_text(css)
 (out/'index.html').write_text('<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+e(c['console'])+' 이용 가이드</title><link rel="stylesheet" href="manual.css"><link rel="stylesheet" href="theme.css"><body><div class="toolbar">'+selection+'<a href="#contents">목차</a><label for="search">검색</label><input type="search" id="search" placeholder="버튼·기능 검색"><span id="result" role="status"></span><button onclick="window.print()">인쇄 / PDF 저장</button></div><main>'+parts[0]+'<nav aria-label="이용 항목">'+nav+'</nav>'+''.join(parts[1:])+'</main><script src="manual.js"></script></body></html>')
 (out/'build.json').write_text(json.dumps({'version':c['version'],'config_sha256':digest(config),'sources':[{k:s[k] for k in ('source','source_sha256','image','image_sha256','capture_id')} for p in c['pages'] for s in p['screenshots']],'pages':len(c['pages'])+2,'coverage':'Declared inventory only; human review required','files':{str(f.relative_to(out)):digest(f) for f in out.rglob('*') if f.is_file()}},ensure_ascii=False,indent=2))
 return len(parts)

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('config',type=Path);ap.add_argument('--out',type=Path);ap.add_argument('--check',action='store_true');a=ap.parse_args()
 try:
  if a.check:
   errors=validate(json.loads(a.config.read_text()),a.config.parent)
   if errors: raise ValueError('\n'.join(errors))
   print('Declared inventory/evidence: PASS (not visual or exhaustive verification)')
  else:
   if not a.out: ap.error('--out required')
   print('Built',build(a.config,a.out),'pages')
 except (ValueError,KeyError,OSError,TypeError) as ex: ap.exit(1,str(ex)+'\n')
