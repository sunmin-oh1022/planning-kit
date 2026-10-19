from pathlib import Path
import json
import subprocess
import tempfile
import unittest

SCRIPT=Path(__file__).resolve().parents[1]/'packs/designspec/scripts/build-designspec.py'

class BuildTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        (self.root/'prototype').mkdir()
        (self.root/'prototype/page.html').write_text('<html>popup</html>')
        (self.root/'prototype/style.css').write_text('body {color:black}')
        (self.root/'prototype/build-pdf.sh').write_text('printf "%s" "%PDF-fixture" > "$2"\n')
    def tearDown(self):self.tmp.cleanup()
    def run_build(self):
        return subprocess.run(['python3',str(SCRIPT),'--source','prototype/page.html','--pdf','prototype/new.pdf','--version','v1.1'],cwd=self.root,capture_output=True,text=True)
    def test_receipt_and_assets(self):
        self.assertEqual(self.run_build().returncode,0)
        data=json.loads((self.root/'prototype/new.pdf.build.json').read_text())
        self.assertIn('prototype/style.css',data['inputs'])
        self.assertEqual(data['source']['path'],'prototype/page.html')
    def test_existing_pdf_preserved(self):
        (self.root/'prototype/new.pdf').write_bytes(b'old')
        self.assertNotEqual(self.run_build().returncode,0)
        self.assertEqual((self.root/'prototype/new.pdf').read_bytes(),b'old')
    def test_renderer_failure_no_receipt(self):
        (self.root/'prototype/build-pdf.sh').write_text('exit 1\n')
        self.assertNotEqual(self.run_build().returncode,0)
        self.assertFalse((self.root/'prototype/new.pdf.build.json').exists())
    def test_invalid_pdf_no_receipt(self):
        (self.root/'prototype/build-pdf.sh').write_text('printf invalid > "$2"\n')
        self.assertNotEqual(self.run_build().returncode,0)
        self.assertFalse((self.root/'prototype/new.pdf').exists())
    def test_renderer_scratch_stays_isolated(self):
        (self.root/'prototype/build-pdf.sh').write_text('touch "$(dirname "$1")/scratch"\nprintf "%s" "%PDF-fixture" > "$2"\n')
        self.assertEqual(self.run_build().returncode,0)
        self.assertFalse((self.root/'prototype/scratch').exists())
    def test_source_mutation_rejects_receipt(self):
        (self.root/'prototype/build-pdf.sh').write_text('printf changed > prototype/page.html\nprintf "%s" "%PDF-fixture" > "$2"\n')
        self.assertNotEqual(self.run_build().returncode,0)
        self.assertFalse((self.root/'prototype/new.pdf.build.json').exists())

if __name__=='__main__':unittest.main()
