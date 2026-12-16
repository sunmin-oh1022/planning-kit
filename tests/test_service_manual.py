import importlib.util,json,tempfile,unittest,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('manual',ROOT/'packs/service-manual/scripts/build-manual.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class ManualTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);(self.root/'source.html').write_text('<button>초대</button>');(self.root/'screen.png').write_bytes(b'fixture')
  self.c=json.loads((ROOT/'packs/service-manual/manual-kit/config.example.json').read_text());self.c['pages'][0]['screenshots']=[{'source':'source.html','image':'screen.png','source_sha256':m.digest(self.root/'source.html'),'image_sha256':m.digest(self.root/'screen.png'),'capture_id':'test','marks':[{'number':1,'x':.1,'y':.1,'w':.3,'h':.2}]}]
 def tearDown(self):self.tmp.cleanup()
 def test_valid_declared_coverage(self):self.assertEqual(m.validate(self.c,self.root),[])
 def test_stale_source(self):
  (self.root/'source.html').write_text('changed');self.assertTrue(any('stale source' in x for x in m.validate(self.c,self.root)))
 def test_missing_event(self):
  self.c['pages'][0]['covers']=[];self.assertTrue(any('Uncovered' in x for x in m.validate(self.c,self.root)))
 def test_missing_explanation(self):
  self.c['pages'][0]['screenshots'][0]['marks'][0]['number']=2;self.assertTrue(any('without explanation' in x for x in m.validate(self.c,self.root)))
 def test_escape_and_output_preserved(self):
  self.c['service']='<script>alert(1)</script>';p=self.root/'config.json';p.write_text(json.dumps(self.c));out=self.root/'out';m.build(p,out);self.assertIn('&lt;script&gt;', (out/'index.html').read_text());self.assertRaises(ValueError,m.build,p,out)
 def test_path_escape(self):self.assertRaises(ValueError,m.local,self.root,'../outside')
 def test_reinstall_preserves_authored_content(self):
  dest=self.root/'project';cmd=[sys.executable,str(ROOT/'tools/kit-install')];subprocess.run(cmd+['core',str(dest)],check=True,capture_output=True);subprocess.run(cmd+['pack','service-manual',str(dest)],check=True,capture_output=True)
  doc=dest/'docs/PRD.md';doc.write_text('user-authored');work=dest/'manual-work';work.mkdir();(work/'config.json').write_text('user-config');subprocess.run(cmd+['pack','service-manual',str(dest)],check=True,capture_output=True);self.assertEqual(doc.read_text(),'user-authored');self.assertEqual((work/'config.json').read_text(),'user-config');self.assertEqual((dest/'CLAUDE.md').read_text().count('`service-manual` —'),1)
 def test_cover_and_navigation_config(self):
  import copy
  page=copy.deepcopy(self.c['pages'][0]);page.update(id='settings',group='설정',title='설정 관리');self.c['pages'].append(page)
  self.c.update(brand_label='ACME & SERVICE',cover_summary='설명 <요약>',manual_selection_url='../index.html')
  cfg=self.root/'config.json';cfg.write_text(json.dumps(self.c));m.build(cfg,self.root/'out');html=(self.root/'out/index.html').read_text()
  self.assertLess(html.index('id="cover"'),html.index('<nav '));self.assertIn('<nav id="contents"',html);self.assertNotIn('<h1>목차</h1>',html);self.assertEqual(html.count('id="contents"'),1);self.assertIn('02 / 03',html);self.assertIn('03 / 03',html);self.assertEqual(html.count('class="group-number"'),2);self.assertNotIn('↗',html)
  for text in ['ACME &amp; SERVICE','설명 &lt;요약&gt;','class="cover-rule"','href="../index.html"']:self.assertIn(text,html)
 def test_optional_design_defaults(self):
  for key in ['brand_label','cover_summary','manual_selection_url']:self.c.pop(key,None)
  cfg=self.root/'config.json';cfg.write_text(json.dumps(self.c));m.build(cfg,self.root/'out');html=(self.root/'out/index.html').read_text()
  self.assertIn('class="manual-select" href="#contents"',html);self.assertIn('class="cover-summary">사용자 관리',html)
 def test_selection_url_rejects_active_scheme(self):
  self.c['manual_selection_url']='javascript:alert(1)';cfg=self.root/'config.json';cfg.write_text(json.dumps(self.c));self.assertRaises(ValueError,m.build,cfg,self.root/'out')
 def render(self):
  cfg=self.root/'config.json';cfg.write_text(json.dumps(self.c));m.build(cfg,self.root/'out');return (self.root/'out/index.html').read_text()
 def test_explanation_requires_mark(self):
  self.c['pages'][0]['screenshots'][0]['marks']=[]
  self.assertTrue(any('without screenshot mark' in e for e in m.validate(self.c,self.root)))
 def test_plain_explanation_requires_reason(self):
  page=self.c['pages'][0];page['screenshots'][0]['marks']=[];page['steps'][0]['numbered']=False
  self.assertTrue(any('needs internal reason' in e for e in m.validate(self.c,self.root)))
  page['steps'][0]['unnumbered_reason']='Keyboard shortcut'
  self.assertEqual(m.validate(self.c,self.root),[]);html=self.render()
  self.assertIn('class="explanation"',html);self.assertNotIn('Keyboard shortcut',html)
 def test_plain_explanation_cannot_have_mark(self):
  step=self.c['pages'][0]['steps'][0];step.update(numbered=False,unnumbered_reason='Concept')
  self.assertTrue(any('mark points to unnumbered' in e for e in m.validate(self.c,self.root)))
 def test_duplicate_mark_rejected(self):
  marks=self.c['pages'][0]['screenshots'][0]['marks'];marks.append(dict(marks[0]))
  self.assertTrue(any('duplicate screenshot mark' in e for e in m.validate(self.c,self.root)))
 def test_consecutive_numbers_required(self):
  self.c['pages'][0]['steps'][0]['number']=3;self.c['pages'][0]['screenshots'][0]['marks'][0]['number']=3
  self.assertTrue(any('nonconsecutive' in e for e in m.validate(self.c,self.root)))
 def test_text_cover_omissions(self):
  self.c.update(cover_layout='text',cover_show_cta=False);html=self.render();cover=html.split('id="cover">')[1].split('</section>')[0]
  self.assertNotIn('cover-intro',cover);self.assertNotIn('cover-cta',cover);self.assertNotIn('<img',cover)
 def test_product_cover_uses_evidence(self):
  self.c.update(cover_layout='product',cover_page_id=self.c['pages'][0]['id']);self.render()
  self.assertEqual((self.root/'out/assets/cover-screen.png').read_bytes(),(self.root/'screen.png').read_bytes())
 def test_invalid_cover_reference(self):
  self.c.update(cover_layout='product',cover_page_id='missing')
  self.assertIn('Unknown cover page ID',m.validate(self.c,self.root))
 def test_layout_and_color_emphasis(self):
  page=self.c['pages'][0];page['layout']='balanced';page['steps'][0].update(emphasize_action=True,action='<script>example</script>');html=self.render()
  self.assertIn('layout-balanced',html);self.assertIn('class=text-emphasis',html);self.assertIn('&lt;script&gt;example',html);self.assertNotIn('<strong>',html)
 def test_rebuild_is_deterministic(self):
  self.c['pages'][0]['layout']='balanced';self.render();m.build(self.root/'config.json',self.root/'second')
  for file in (self.root/'out').rglob('*'):
   if file.is_file():self.assertEqual(file.read_bytes(),(self.root/'second'/file.relative_to(self.root/'out')).read_bytes())
 def test_product_cover_does_not_break_badges(self):
  subprocess.run(['node',str(ROOT/'tests/manual-runtime-smoke.cjs'),str(ROOT/'packs/service-manual/manual-kit/manual.js')],check=True,capture_output=True,text=True)
def load_script(name):
 s=importlib.util.spec_from_file_location(name.replace('-','_'),ROOT/'packs/service-manual/scripts'/f'{name}.py');mod=importlib.util.module_from_spec(s);s.loader.exec_module(mod);return mod
prep=load_script('prepare-screenshots');bund=load_script('bundle-manual')
try:
 from PIL import Image
except ImportError:
 Image=None
class ManualV11Tests(unittest.TestCase):
 """1.1.0: closing page, reserved ids, screenshot inventory, single-file bundle."""
 setUp=ManualTests.setUp;tearDown=ManualTests.tearDown;render=ManualTests.render
 def test_reserved_page_id(self):
  self.c['pages'][0]['id']='contents';self.assertTrue(any('Reserved page id' in e for e in m.validate(self.c,self.root)))
 def test_closing_page(self):
  self.c['closing']={'title':'감사합니다 <끝>','message':'문의는 담당자에게'};html=self.render()
  self.assertLess(html.rindex('id="members"'),html.index('id="closing"'));self.assertIn('감사합니다 &lt;끝&gt;',html);self.assertIn('03 / 03',html);self.assertIn('01 / 03',html) if 'text-cover' in html else self.assertIn('02 / 03',html)
  self.assertNotIn('href="#closing"',html)
 def test_closing_true_uses_default_title(self):
  self.c['closing']=True;self.assertIn('<h1>감사합니다</h1>',self.render())
 def test_closing_invalid(self):
  self.c['closing']={'title':' '};self.assertIn('Invalid closing page',m.validate(self.c,self.root))
 def test_no_closing_by_default(self):
  self.assertNotIn('id="closing"',self.render())
 def test_inventory_region_for_screenshot_evidence(self):
  item=self.c['inventory'][0];item.pop('selector');self.assertTrue(any('missing source/selector' in e for e in m.validate(self.c,self.root)))
  item['region']='상단 오른쪽 초대 버튼';self.assertEqual(m.validate(self.c,self.root),[])
 def test_bundle_single_file(self):
  self.render();dest=self.root/'deliver/guide.html';counts=bund.bundle(self.root/'out',dest);html=dest.read_text()
  self.assertEqual((counts['css'],counts['js'],counts['img']),(2,1,1));self.assertIn('src="data:image/png;base64,',html);self.assertNotIn('href="manual.css"',html);self.assertNotIn('src="assets/',html)
  self.assertRaises(ValueError,bund.bundle,self.root/'out',dest)
@unittest.skipIf(Image is None,'Pillow not installed')
class PrepareScreenshotTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);(self.root/'shots').mkdir()
  img=Image.new('RGB',(400,300),'white')
  for x in range(60,160):
   for y in range(40,80):img.putpixel((x,y),((x*37)%256,(y*53)%256,(x*y)%256))
  img.save(self.root/'shots/a.png');self.src_hash=m.digest(self.root/'shots/a.png')
  c=json.loads((ROOT/'packs/service-manual/manual-kit/config.example.json').read_text());c['inventory'][0]={'id':'invite','source':'shots/a.png','region':'초대 버튼'}
  (self.root/'config.json').write_text(json.dumps(c,ensure_ascii=False))
  self.plan={'scale':2,'jobs':[{'page':'members','source':'shots/a.png','image':'captures/members.png','crop':[20,10,180,140],'redact':[[30,20,80,40]],'marks':[{'number':1,'box':[100,50,140,70]}]}]}
 def tearDown(self):self.tmp.cleanup()
 def run_plan(self,out='prepared.json'):
  (self.root/'plan.json').write_text(json.dumps(self.plan));return prep.prepare(self.root/'config.json',self.root/'plan.json',Path(out))
 def test_prepare_crops_masks_and_marks(self):
  self.run_plan();c=json.loads((self.root/'prepared.json').read_text());shot=c['pages'][0]['screenshots'][0]
  self.assertEqual(shot['marks'],[{'number':1,'x':0.5,'y':0.3077,'w':0.25,'h':0.1538}]);self.assertEqual(shot['source_sha256'],self.src_hash);self.assertEqual(m.digest(self.root/'shots/a.png'),self.src_hash)
  colors=lambda im:len(im.getcolors(1<<20))
  with Image.open(self.root/'captures/members.png') as out,Image.open(self.root/'shots/a.png') as src:
   self.assertEqual(out.size,(320,260));self.assertLess(colors(out.crop((20,20,120,60))),colors(src.crop((60,40,160,80))))
  self.assertEqual(m.validate(c,self.root),[])
 def test_point_mark_and_max_width(self):
  self.plan['max_width']=160;self.plan['jobs'][0]['marks']=[{'number':1,'point':[100,75]}];self.run_plan()
  shot=json.loads((self.root/'prepared.json').read_text())['pages'][0]['screenshots'][0];self.assertEqual((shot['marks'][0]['w'],shot['marks'][0]['h']),(0,0));
  with Image.open(self.root/'captures/members.png') as out:self.assertEqual(out.size,(160,130))
 def test_rejects_bad_coordinates(self):
  job=self.plan['jobs'][0];job['marks'][0]['box']=[150,120,190,145];job['redact']=[[300,200,320,210]]
  with self.assertRaises(ValueError) as cm:self.run_plan()
  self.assertIn('outside the crop',str(cm.exception));self.assertIn('does not touch the crop',str(cm.exception));self.assertFalse((self.root/'captures/members.png').exists())
 def test_rejects_crop_beyond_source_and_bad_numbers(self):
  job=self.plan['jobs'][0];job['crop']=[0,0,250,140];job['marks'].append({'number':3,'point':[30,30]})
  with self.assertRaises(ValueError) as cm:self.run_plan()
  self.assertIn('crop outside source',str(cm.exception));self.assertIn('1..n',str(cm.exception))
 def test_never_overwrites(self):
  self.run_plan();self.assertRaises(ValueError,self.run_plan)
  self.assertRaises(ValueError,self.run_plan,'other.json')
 def test_audit_reports_duplicates_and_odd_width(self):
  import shutil,io,contextlib
  shutil.copy(self.root/'shots/a.png',self.root/'shots/b.png');Image.new('RGB',(120,80)).save(self.root/'shots/c_partial.png')
  buf=io.StringIO()
  with contextlib.redirect_stdout(buf):prep.audit(self.root/'shots')
  out=buf.getvalue();self.assertIn('same bytes as a.png',out);self.assertIn('c_partial.png',out.split('different width')[0].splitlines()[-1])
if __name__=='__main__':unittest.main()
