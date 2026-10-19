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
  self.assertLess(html.index('id="cover"'),html.index('<nav '));self.assertLess(html.index('<nav '),html.index('id="contents"'));self.assertEqual(html.count('class="group-number"'),2);self.assertEqual(html.count('aria-hidden="true">↗'),2)
  for text in ['ACME &amp; SERVICE','설명 &lt;요약&gt;','class="cover-rule"','href="../index.html"']:self.assertIn(text,html)
 def test_optional_design_defaults(self):
  for key in ['brand_label','cover_summary','manual_selection_url']:self.c.pop(key,None)
  cfg=self.root/'config.json';cfg.write_text(json.dumps(self.c));m.build(cfg,self.root/'out');html=(self.root/'out/index.html').read_text()
  self.assertIn('class="manual-select" href="#contents"',html);self.assertIn('class="cover-summary">사용자 관리',html)
 def test_selection_url_rejects_active_scheme(self):
  self.c['manual_selection_url']='javascript:alert(1)';cfg=self.root/'config.json';cfg.write_text(json.dumps(self.c));self.assertRaises(ValueError,m.build,cfg,self.root/'out')
if __name__=='__main__':unittest.main()
