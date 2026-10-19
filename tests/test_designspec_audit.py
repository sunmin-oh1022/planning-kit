import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'packs/designspec/scripts/check-designspec.py'
spec = importlib.util.spec_from_file_location('audit', SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class AuditTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.put('prototype.html', '<dialog id="popup"></dialog>')
        self.put('screen.md', '\n'.join('<a id="%s"></a>\nDefined policy' % k for k in module.FIELDS + ('policy',)))
        self.put('live.html', '<section id="mockup">Popup</section><table><tr id="revision"><td>v1.1</td></tr></table>')
        self.put('frozen.html', (self.root/'live.html').read_text())
        self.put('review.md', '<a id="review"></a>\nBrowser test and bidirectional source/spec/mockup review completed.')
        self.put('release.pdf', '%PDF-test')
        ev = {'ref':'review.md#review','sha256':module.digest(self.root/'review.md'),'method':'browser and source comparison','checkedAt':'2026-09-29'}
        self.data = {'schemaVersion':1,'scope':{'targets':['popup default state'],'method':'browser','excluded':[],'review':ev},'sources':['prototype.html'], 'inputHashes':{},
                     'popups':[{'key':'popup:default','prototype':'prototype.html#popup','spec':'screen.md#entry','mockup':'live.html#mockup',
                     'definition':{k:'screen.md#'+k for k in module.FIELDS},'implementation':{'status':'observed','environment':'prototype local','version':'v1.1','evidence':ev},'openQuestions':[],
                     'behaviors':{k:{'status':'pass','policy':'screen.md#policy','evidence':ev} for k in module.BEHAVIORS}}],
                     'release':{'version':'v1.1','source':'live.html','frozen':'frozen.html','pdf':'release.pdf','receipt':'receipt.json','revision':'live.html#revision','revisionReview':ev}}
        self.refresh()

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, path, text):
        (self.root/path).write_text(text)

    def refresh(self):
        self.data['inputHashes']={p:module.digest(self.root/p) for p in ('prototype.html','screen.md','live.html')}
        self.put('receipt.json', json.dumps({'schemaVersion':1,'version':'v1.1','inputs':{'live.html':module.digest(self.root/'live.html')}, **{k:{'path':p,'sha256':module.digest(self.root/p)} for k,p in [('source','live.html'),('pdf','release.pdf')]}}))

    def audit(self, release=False):
        return module.Audit(self.root,release).run(self.data)

    def test_complete_release(self):
        self.assertEqual(self.audit(True), [])

    def test_unmapped_popup(self):
        self.put('prototype.html','<dialog id="popup"></dialog><div role="dialog" id="forgotten"></div>')
        self.assertTrue(any('대조 목록' in f['message'] for f in self.audit()))

    def test_missing_mockup(self):
        self.data['popups'][0]['mockup']='live.html#missing'
        self.assertTrue(any(f['where'].endswith('.mockup') for f in self.audit()))

    def test_required_spec_field_missing(self):
        del self.data['popups'][0]['definition']['validation']
        self.assertTrue(any(f['where'].endswith('.validation') for f in self.audit()))

    def test_duplicate_key(self):
        self.data['popups'].append(copy.deepcopy(self.data['popups'][0]))
        self.assertTrue(any('키 누락 또는 중복' in f['message'] for f in self.audit()))

    def test_duplicate_anchor(self):
        self.put('prototype.html','<dialog id="popup"></dialog><dialog id="popup"></dialog>')
        self.assertTrue(any('앵커 없음 또는 중복' in f['message'] for f in self.audit()))

    def test_examples_are_not_spec(self):
        self.put('screen.md','```markdown\n<a id="entry"></a>\n```')
        self.assertTrue(any(f['where'].endswith('.entry') for f in self.audit()))

    def test_stale_observation(self):
        self.put('prototype.html','<dialog id="popup">changed</dialog>')
        self.assertTrue(any('입력 변경' in f['message'] for f in self.audit()))

    def test_stale_evidence(self):
        self.put('review.md','<a id="review"></a>Changed result')
        self.assertTrue(any('근거 파일이 변경' in f['message'] for f in self.audit()))

    def test_unverified_implementation(self):
        self.data['popups'][0]['implementation']['status']='unverified'
        self.assertTrue(any('현행 구현 미확인' in f['message'] for f in self.audit()))

    def test_failed_behavior(self):
        self.data['popups'][0]['behaviors']['focus']['status']='fail'
        self.assertTrue(any(f['kind']=='mismatch' and f['where'].endswith('.focus') for f in self.audit()))

    def test_na_requires_policy_and_reason(self):
        b=self.data['popups'][0]['behaviors']['focus']
        b.update(status='na',reason='Nonmodal notification policy')
        self.assertEqual(self.audit(),[])
        del b['reason']
        self.assertTrue(self.audit())

    def test_unknown_popup_not_counted_as_pass(self):
        self.put('prototype.html','<dialog></dialog>')
        self.assertTrue(any('ID 없음' in f['message'] for f in self.audit()))

    def test_revision_version_exact(self):
        self.put('live.html','<section id="mockup"></section><tr id="revision"><td>v1.10</td></tr>')
        self.assertTrue(any('개정이력 행 없음' in f['message'] for f in self.audit(True)))

    def test_next_version_daily_not_release_error(self):
        self.put('live.html','<section id="mockup">new version</section>')
        self.refresh()
        self.assertEqual(self.audit(),[])
        self.assertTrue(any('동결본 불일치' in f['message'] for f in self.audit(True)))

    def test_stale_pdf(self):
        self.put('release.pdf','%PDF-other')
        self.assertTrue(any(f['where']=='release.pdf' for f in self.audit(True)))

    def test_outside_path(self):
        self.data['sources']=['../secret.html']
        with self.assertRaises(ValueError): self.audit()

    def test_checker_does_not_write(self):
        before={p.name:p.read_bytes() for p in self.root.iterdir()}
        self.audit(True)
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.root.iterdir()})

    def test_missing_manifest_daily_vs_release(self):
        for release,code in [(False,0),(True,1)]:
            result=subprocess.run(['python3',str(SCRIPT),'--root',str(self.root),*(['--release'] if release else [])],capture_output=True)
            self.assertEqual(result.returncode,code)
            self.assertIn('검사 목록 없음',result.stdout.decode())

    def test_invalid_input_reported(self):
        self.put('bad.json','{"schemaVersion":1,"scope":null}')
        result=subprocess.run(['python3',str(SCRIPT),'--root',str(self.root),'--manifest','bad.json','--release','--json'],capture_output=True)
        self.assertEqual(result.returncode,1)
        self.assertEqual(json.loads(result.stdout)['status'],'needs-review')


if __name__=='__main__': unittest.main()
