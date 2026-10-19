from pathlib import Path
import json
import os
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
INSTALLER = Path(os.environ.get('KIT_TEST_INSTALLER', ROOT / 'tools/kit-install'))

class UninstallTest(unittest.TestCase):
    def run_cli(self, *args):
        result = subprocess.run(['python3', str(INSTALLER), *map(str, args)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_each_pack_remove_repeat_and_reinstall(self):
        for pack in sorted((INSTALLER.parent.parent / 'packs').iterdir()):
            if not (pack / 'pack.yaml').exists():
                continue
            with self.subTest(pack=pack.name), tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp)
                self.run_cli('core', p)
                self.run_cli('pack', pack.name, p)
                docs = {f.relative_to(p): f.read_bytes() for f in (p/'docs').rglob('*') if f.is_file()}
                self.run_cli('uninstall', pack.name, p)
                self.assertNotIn(pack.name, json.loads((p/'.planning/kit.json').read_text())['packs'])
                self.assertNotIn(f'pack:{pack.name} begin', (p/'CLAUDE.md').read_text())
                for name, data in docs.items():
                    self.assertEqual((p/name).read_bytes(), data)
                self.run_cli('uninstall', pack.name, p)
                self.run_cli('pack', pack.name, p)
                self.assertIn(pack.name, json.loads((p/'.planning/kit.json').read_text())['packs'])

    def test_remove_hooks_preserves_custom_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            self.run_cli('core', p)
            self.run_cli('pack', 'automation-hooks', p)
            settings=p/'.claude/settings.json'
            data=json.loads(settings.read_text())
            data['permissions']={'allow':['Read']}
            data['hooks']['UserHook']=[{'command':'custom'}]
            data['hooks']['PreToolUse']=[{'command':'custom-pre'}]
            settings.write_text(json.dumps(data))
            self.run_cli('uninstall','automation-hooks',p)
            self.assertEqual(json.loads(settings.read_text()), {
                'permissions':{'allow':['Read']},
                'hooks':{'UserHook':[{'command':'custom'}], 'PreToolUse':[{'command':'custom-pre'}]}
            })

if __name__ == '__main__': unittest.main()
