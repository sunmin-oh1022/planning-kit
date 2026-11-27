"""결정 로그는 core 기본 문서이고, 게시 기록은 게시할 때만 생긴다."""
from datetime import datetime
from pathlib import Path
import os
import runpy
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
INSTALLER = Path(os.environ.get('KIT_TEST_INSTALLER', ROOT / 'tools/kit-install'))
PUBLISH_LOG = runpy.run_path(str(ROOT / 'packs/confluence-sync/scripts/publish_log.py'))


def run_cli(*args):
    result = subprocess.run(['python3', str(INSTALLER), *map(str, args)], capture_output=True, text=True)
    if result.returncode != 0:
        raise AssertionError(result.stdout + result.stderr)
    return result.stdout


class DecisionsInCoreTest(unittest.TestCase):
    def test_every_track_installs_decisions_without_pack(self):
        for track in ('lite', 'standard', 'large'):
            with self.subTest(track=track), tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp)
                run_cli('core', p, '--track', track)
                self.assertTrue((p / 'docs/DECISIONS.md').is_file())
                self.assertFalse((p / 'docs/PUBLISH-LOG.md').exists(), '게시 기록은 게시할 때만 생긴다')

    def test_decision_log_pack_keeps_written_decisions(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            run_cli('core', p)
            decisions = p / 'docs/DECISIONS.md'
            decisions.write_text(decisions.read_text(encoding='utf-8') + '| DEC-001 | 실제 결정 | ✅ |\n', encoding='utf-8')
            before = decisions.read_bytes()
            run_cli('pack', 'decision-log', p)
            self.assertEqual(decisions.read_bytes(), before)
            self.assertTrue((p / '.claude/skills/decision-sync/SKILL.md').is_file())
            run_cli('uninstall', 'decision-log', p)
            self.assertEqual(decisions.read_bytes(), before)


class PublishLogTest(unittest.TestCase):
    def test_first_publish_creates_log_and_rows_accumulate(self):
        append = PUBLISH_LOG['append']
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            log = append(p, 'docs/PRD.md', 'Confluence', 'https://wiki/pages/viewpage.action?pageId=1', 'PRD v3',
                         when=datetime(2026, 11, 27, 14, 5))
            append(p, 'docs/screens/', 'Notion', '', '화면 | 묶음', when=datetime(2026, 11, 28, 9, 0))
            text = log.read_text(encoding='utf-8')
            self.assertEqual(log, p / 'docs/PUBLISH-LOG.md')
            self.assertIn('| 게시 일시 | 문서 | 게시처 | 링크 | 메모 |', text)
            self.assertIn('| 2026-11-27 14:05 | `docs/PRD.md` | Confluence | https://wiki/pages/viewpage.action?pageId=1 | PRD v3 |', text)
            self.assertIn('| 2026-11-28 09:00 | `docs/screens/` | Notion |  | 화면 \\| 묶음 |', text)
            self.assertEqual(text.count('| 게시 일시 |'), 1)


if __name__ == '__main__':
    unittest.main()
