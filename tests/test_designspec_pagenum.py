from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'packs/designspec/scripts/designspec-pagenum.py'
DOC = ('<html><head><style>.page{}</style></head><body>'
       '<div class="page cover">표지</div><div class="page revision">이력</div>'
       '<div class="page brk" id="s1">화면</div></body></html>')


class PageNumberTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / 'prototype/.baseline').mkdir(parents=True)
        self.live = self.root / 'prototype/[USER] 화면설계서.designspec.html'
        self.live.write_text(DOC, encoding='utf-8')

    def tearDown(self):
        self.tmp.cleanup()

    def run_tool(self, *args):
        return subprocess.run(['python3', str(SCRIPT), *args], cwd=self.root, capture_output=True, text=True)

    def test_check_fails_before_and_passes_after(self):
        self.assertEqual(self.run_tool('--check').returncode, 1)
        self.assertEqual(self.run_tool(str(self.live)).returncode, 0)
        text = self.live.read_text(encoding='utf-8')
        self.assertIn('<div class="page cover"><div class="pgno">p. 1 / 3</div>표지', text)
        self.assertIn('<div class="page brk" id="s1"><div class="pgno">p. 3 / 3</div>', text)
        self.assertEqual(self.run_tool('--check').returncode, 0)

    def test_idempotent(self):
        self.run_tool(str(self.live))
        first = self.live.read_text(encoding='utf-8')
        self.run_tool(str(self.live))
        self.assertEqual(self.live.read_text(encoding='utf-8'), first)
        self.assertEqual(first.count('<style id="ds-pgno">'), 1)

    def test_renumbers_after_page_added(self):
        self.run_tool(str(self.live))
        text = self.live.read_text(encoding='utf-8').replace('</body>', '<div class="page">새 쪽</div></body>')
        self.live.write_text(text, encoding='utf-8')
        self.assertEqual(self.run_tool('--check').returncode, 1)
        self.run_tool(str(self.live))
        self.assertIn('p. 4 / 4', self.live.read_text(encoding='utf-8'))
        self.assertEqual(self.run_tool('--check').returncode, 0)

    def test_frozen_baseline_template_untouched(self):
        targets = [self.root / 'prototype/[USER] 화면설계서_v1.0.html',
                   self.root / 'prototype/.baseline/[USER] 화면설계서.designspec.html',
                   self.root / 'prototype/_template.designspec.html']
        for target in targets:
            target.write_text(DOC, encoding='utf-8')
            self.assertEqual(self.run_tool(str(target)).returncode, 1)
            self.assertEqual(target.read_text(encoding='utf-8'), DOC)

    def test_default_check_skips_template_and_baseline(self):
        (self.root / 'prototype/_template.designspec.html').write_text(DOC, encoding='utf-8')
        (self.root / 'prototype/.baseline/[USER] 화면설계서.designspec.html').write_text(DOC, encoding='utf-8')
        self.run_tool(str(self.live))
        result = self.run_tool('--check')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.count('PASS'), 1)

    def test_commented_example_pages_not_counted(self):
        example = '<!--\n[PAGE 1]\n<div class="page brk">예시</div>\n-->'
        self.live.write_text(DOC.replace('</body>', example + '<div class="page">끝</div></body>'), encoding='utf-8')
        self.assertEqual(self.run_tool(str(self.live)).returncode, 0)
        text = self.live.read_text(encoding='utf-8')
        self.assertIn(example, text)
        self.assertIn('<div class="page"><div class="pgno">p. 4 / 4</div>끝', text)
        self.assertEqual(self.run_tool('--check').returncode, 0)
        self.run_tool(str(self.live))
        self.assertEqual(self.live.read_text(encoding='utf-8'), text)

    def test_existing_pageno_kept_and_renumbered(self):
        own = ('<html><head><style>.pageno{position:absolute}</style></head><body>'
               '<div class="page cover"><div class="pageno">1 / 2</div>표지</div>'
               '<div class="page"><div class="pageno">2 / 2</div>본문</div></body></html>')
        self.live.write_text(own, encoding='utf-8')
        self.assertEqual(self.run_tool('--check').returncode, 0)
        self.run_tool(str(self.live))
        self.assertEqual(self.live.read_text(encoding='utf-8'), own)
        self.live.write_text(own.replace('</body>', '<div class="page">새 쪽</div></body>'), encoding='utf-8')
        self.assertEqual(self.run_tool('--check').returncode, 1)
        self.run_tool(str(self.live))
        text = self.live.read_text(encoding='utf-8')
        self.assertIn('<div class="page"><div class="pageno">3 / 3</div>새 쪽', text)
        self.assertIn('<div class="pageno">1 / 3</div>표지', text)
        self.assertNotIn('pgno', text)
        self.assertEqual(self.run_tool('--check').returncode, 0)

    def test_no_pages_is_error(self):
        self.live.write_text('<html><head></head><body></body></html>', encoding='utf-8')
        self.assertEqual(self.run_tool(str(self.live)).returncode, 1)


if __name__ == '__main__':
    unittest.main()
