import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "plugin/skills/planning-baseline/scripts/build_baseline.py"


class PlanningBaselineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        docs = self.root / "docs"
        docs.mkdir()
        (docs / "PRD.md").write_text(
            "# 샘플 서비스\n\n## 범위\n\n회원 업무를 지원한다.\n",
            encoding="utf-8",
        )
        (docs / "REQ.md").write_text(
            "# 요건\n\n### REQ-001 — 회원 조회\n\n사용자는 회원을 조회한다.\n",
            encoding="utf-8",
        )
        (docs / "FEAT.md").write_text(
            "# 기능 목록\n\n| ID | 기능 | 근거 |\n| --- | --- | --- |\n| FEAT-001 | 회원을 조회한다 | REQ-001 |\n",
            encoding="utf-8",
        )
        (docs / "DECISIONS.md").write_text(
            "# 결정\n\n| ID | 안건 |\n| --- | --- |\n| DEC-001 | 검색 범위 |\n",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    def run_cmd(self, *args, check=True):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *map(str, args)],
            text=True,
            capture_output=True,
            check=check,
        )

    def build(self, version="v0.1", summary="최초 통합", check=True):
        return self.run_cmd(
            "build",
            self.root,
            "--version",
            version,
            "--date",
            "2026-10-26",
            "--summary",
            summary,
            "--author",
            "tester",
            check=check,
        )

    def test_initial_build_creates_version_latest_changelog_and_manifest(self):
        result = self.build()
        payload = json.loads(result.stdout.splitlines()[-1])
        version = self.root / payload["output"]
        latest = version
        manifest = self.root / payload["manifest"]
        self.assertTrue(version.is_file())
        self.assertNotIn("latest", payload)
        self.assertEqual(len(list((self.root / "docs").glob("*.html"))), 1)
        self.assertEqual(version.read_bytes(), latest.read_bytes())
        self.assertTrue((self.root / "docs/BASELINE-CHANGELOG.md").is_file())
        data = json.loads(manifest.read_text(encoding="utf-8"))
        self.assertEqual(data["counts"]["documents"], 4)
        self.assertEqual(data["counts"]["requirements"], 1)
        self.assertEqual(data["counts"]["features"], 1)
        html = version.read_text(encoding="utf-8")
        self.assertIn("샘플 서비스 통합 기획 기준서", html)
        self.assertEqual(data["counts"]["questions"], 0)

    def test_new_version_records_modified_source(self):
        self.build()
        req = self.root / "docs/REQ.md"
        req.write_text(req.read_text(encoding="utf-8") + "\n### REQ-002 — 회원 등록\n", encoding="utf-8")
        self.build("v0.2", "회원 등록 요건 추가")
        manifest = json.loads(
            (self.root / "docs/통합기획기준서_v0.2.manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(manifest["previous_version"], "v0.1")
        self.assertEqual(manifest["changes"]["modified"], ["docs/REQ.md"])
        self.assertTrue((self.root / "docs/통합기획기준서_v0.1.html").is_file())

    def test_same_version_is_idempotent_when_sources_are_unchanged(self):
        self.build()
        version = self.root / "docs/통합기획기준서_v0.1.html"
        manifest = self.root / "docs/통합기획기준서_v0.1.manifest.json"
        before = (version.read_bytes(), manifest.read_bytes())
        self.build()
        self.assertEqual(before, (version.read_bytes(), manifest.read_bytes()))

    def test_same_version_updates_after_source_change(self):
        self.build()
        version = self.root / "docs/통합기획기준서_v0.1.html"
        before = version.read_bytes()
        (self.root / "docs/REQ.md").write_text("# changed\n", encoding="utf-8")
        result = self.build(check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotEqual(version.read_bytes(), before)
        self.assertEqual(len(list((self.root / "docs").glob("*.html"))), 1)

    def test_verify_detects_source_drift(self):
        self.build()
        self.run_cmd("verify", self.root, "--version", "v0.1")
        (self.root / "docs/PRD.md").write_text("# changed\n", encoding="utf-8")
        result = self.run_cmd("verify", self.root, "--version", "v0.1", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("원문 변경", result.stderr)

    def test_fenced_examples_do_not_inflate_counts(self):
        for name, example in [('REQ.md', '### REQ-999 — 예시'), ('FEAT.md', '| FEAT-999 | 예시 | REQ-999 |'), ('DECISIONS.md', '| DEC-999 | 예시 |')]:
            p = self.root / 'docs' / name
            p.write_text(p.read_text() + '\n```markdown\n' + example + '\n```\n~~~text\n' + example + '\n~~~\n')
        self.build()
        data = json.loads((self.root / 'docs/통합기획기준서_v0.1.manifest.json').read_text())
        self.assertEqual(data['counts']['requirements'], 1)
        self.assertEqual(data['counts']['features'], 1)
        self.assertEqual(data['counts']['decisions'], 1)

    def test_reference_presentation_contract(self):
        planning = self.root / ".planning"
        planning.mkdir()
        (planning / "baseline.json").write_text(json.dumps({"title": "검토 기준서", "designspec_version": "v2.1"}))
        self.build()
        page = (self.root / "docs/통합기획기준서_v0.1.html").read_text()
        self.assertIn("<strong>검토 기준서 [v0.1]</strong>", page)
        self.assertIn("PLANNING REFERENCE", page)
        self.assertIn("작성일 2026-10-26 · 설계서 v2.1 기준", page)
        self.assertIn('placeholder="검색"', page)
        spec = importlib.util.spec_from_file_location("presentation", SCRIPT.parent / "baseline_presentation.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.validate_presentation(page, "v0.1", "2026-10-26", "v2.1", title="검토 기준서")
        with self.assertRaises(ValueError):
            module.validate_presentation(page.replace("PLANNING REFERENCE", "PLANNING BASELINE"), "v0.1", "2026-10-26", "v2.1", title="검토 기준서")

    def test_default_version_stays_current(self):
        self.build("v0.2")
        self.run_cmd("build", self.root, "--date", "2026-11-02", "--summary", "수정")
        self.assertEqual([p.name for p in (self.root / "docs").glob("*.html")], ["통합기획기준서_v0.2.html"])

    def test_frozen_build_rejects_without_mutating_outputs(self):
        self.run_cmd("build", self.root, "--date", "2026-11-02", "--summary", "동결", "--freeze")
        paths = list((self.root / "docs").glob("통합*")) + [self.root / "docs/BASELINE-CHANGELOG.md"]
        before = {p: p.read_bytes() for p in paths}
        (self.root / "docs/REQ.md").write_text("# changed\n")
        result = self.build(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("동결", result.stderr)
        self.assertEqual(before, {p: p.read_bytes() for p in paths})
        self.build("v0.2")
        self.assertEqual(before[paths[0]], paths[0].read_bytes())

    def test_menu_labels_keep_source_search_and_status(self):
        planning = self.root / ".planning"
        planning.mkdir()
        (planning / "baseline.json").write_text(json.dumps({"menu_labels": {"REQ": "요구사항", "docs/FEAT.md": "이전 기능"}}))
        (self.root / "docs/FEAT.md").write_text("# FEAT — 기능 목록 (폐기)\n")
        self.build()
        page = (self.root / "docs/통합기획기준서_v0.1.html").read_text()
        nav = page.split('<nav class="toc"')[1].split('</nav>')[0]
        self.assertIn('>요구사항</a>', nav)
        self.assertIn('>이전 기능 (폐기)</a>', nav)
        self.assertIn('req 요건 요구사항', nav)
        self.assertNotIn('FEAT —', nav.split('>이전 기능')[1])
        self.assertIn('#', page)

    def test_config_cannot_escape_project(self):
        planning = self.root / ".planning"
        planning.mkdir()
        (planning / "baseline.json").write_text(
            json.dumps({"groups": [{"label": "bad", "files": ["../secret.md"]}]}),
            encoding="utf-8",
        )
        result = self.build(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("프로젝트 밖", result.stderr)


if __name__ == "__main__":
    unittest.main()
