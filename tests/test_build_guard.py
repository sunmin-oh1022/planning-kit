from pathlib import Path
import json
import os
import subprocess
import tempfile
import unittest

PACK = Path(__file__).resolve().parents[1] / 'packs/automation-hooks'
HOOK = PACK / '.claude/hooks/build-guard.py'
OWNER = PACK / 'scripts/build-owner.sh'
BUILD = 'bash prototype/build-all.sh v0.2'


class BuildGuardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / '.claude').mkdir()
        (self.root / 'scripts').mkdir()
        (self.root / 'scripts/build-owner.sh').write_text(OWNER.read_text(encoding='utf-8'), encoding='utf-8')

    def tearDown(self):
        self.tmp.cleanup()

    def hook(self, command, session='other', tool='Bash'):
        payload = {'tool_name': tool, 'tool_input': {'command': command}, 'session_id': session, 'cwd': str(self.root)}
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(self.root))
        return subprocess.run(['python3', str(HOOK)], input=json.dumps(payload), env=env, capture_output=True, text=True)

    def owner(self, *args, session='owner', pid=None):
        env = dict(os.environ, CLAUDE_CODE_SESSION_ID=session, CLAUDE_PID=str(pid or os.getpid()))
        env.pop('CLAUDE_CODE_HOST_SESSION_ID', None)
        return subprocess.run(['bash', 'scripts/build-owner.sh', *args], cwd=self.root, env=env, capture_output=True, text=True)

    def test_no_owner_allows_build(self):
        self.assertEqual(self.hook(BUILD).returncode, 0)

    def test_owner_blocks_other_session_only(self):
        self.assertEqual(self.owner('claim').returncode, 0)
        blocked = self.hook(BUILD)
        self.assertEqual(blocked.returncode, 2)
        self.assertIn('prototype/BUILD-QUEUE.md', blocked.stderr)
        self.assertEqual(self.hook(BUILD, session='owner').returncode, 0)

    def test_read_edit_and_check_are_allowed(self):
        self.owner('claim')
        self.assertEqual(self.hook('grep -n build prototype/build-all.sh').returncode, 0)
        self.assertEqual(self.hook('cat scripts/build-designspec.py').returncode, 0)
        self.assertEqual(self.hook('python3 scripts/build-designspec.py --check').returncode, 0)
        self.assertEqual(self.hook('python3 scripts/build-designspec.py --check && ' + BUILD).returncode, 2)

    def test_dead_owner_does_not_block(self):
        gone = subprocess.Popen(['true'])
        gone.wait()
        self.owner('claim', pid=gone.pid)
        self.assertEqual(self.hook(BUILD).returncode, 0)

    def test_project_patterns_and_queue_from_config(self):
        (self.root / '.claude/build-guard.json').write_text(json.dumps(
            {'block': [r'\bpython3?\s+\S*scripts/build-proto\.py'], 'queue': 'mocks/QUEUE.md'}), encoding='utf-8')
        self.owner('claim')
        blocked = self.hook('python3 scripts/build-proto.py')
        self.assertEqual(blocked.returncode, 2)
        self.assertIn('mocks/QUEUE.md', blocked.stderr)
        self.assertEqual(self.hook(BUILD).returncode, 0)
        self.assertIn('mocks/QUEUE.md', self.owner('status').stdout)

    def test_broken_input_or_config_never_blocks(self):
        self.owner('claim')
        (self.root / '.claude/build-guard.json').write_text('{broken', encoding='utf-8')
        self.assertEqual(self.hook(BUILD).returncode, 2)  # 설정이 깨지면 기본값으로 지킨다
        broken = subprocess.run(['python3', str(HOOK)], input='not json', capture_output=True, text=True)
        self.assertEqual(broken.returncode, 0)

    def test_claim_release_rules(self):
        self.assertIn('없음', self.owner('status').stdout)
        self.assertEqual(self.owner('claim').returncode, 0)
        self.assertEqual(self.owner('claim', session='second').returncode, 1)
        self.assertEqual(self.owner('release', session='second').returncode, 1)
        self.assertEqual(self.owner('release', '--force', session='second').returncode, 0)
        self.assertFalse((self.root / '.claude/build-owner').exists())

    def test_claim_needs_session(self):
        env = {k: v for k, v in os.environ.items() if k not in ('CLAUDE_CODE_SESSION_ID', 'CLAUDE_PID')}
        result = subprocess.run(['bash', 'scripts/build-owner.sh', 'claim'], cwd=self.root, env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertFalse((self.root / '.claude/build-owner').exists())

    def test_queue_count(self):
        (self.root / 'prototype').mkdir()
        (self.root / 'prototype/BUILD-QUEUE.md').write_text('# 빌드 대기열\n\n## a\n- x\n\n## b\n- y\n', encoding='utf-8')
        self.assertIn('2건', self.owner('status').stdout)


if __name__ == '__main__':
    unittest.main()
