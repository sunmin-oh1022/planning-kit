"""구조 선언(.planning/kit.json 의 layout) — 계약 판독 · kit-install 보존 · 도메인 우선 도구 지원.

도메인 우선 픽스처는 01_AML 구조를 줄인 것이다: 두 도메인(STR·KYC)이 같은 번호의 REQ 를 갖고,
앞 접두사 없는 외부 원본 번호(REQ-001)와 날짜가 붙은 파일명(KYC-REQ-MERGE-2026-11-17)이 섞여 있다.
"""
import json
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "core" / "scripts"))
import kit_layout  # noqa: E402

KIT_INSTALL = ROOT / "tools" / "kit-install"
BASELINE = ROOT / "plugin/skills/planning-baseline/scripts/build_baseline.py"
DOMAIN_FIRST = {
    "version": 1,
    "id": {"order": "domain-first"},
    "domains": {"root": "docs/{DOMAIN}"},
    "prototypeRoots": ["mocks/"],
    "referenceOnly": ["docs/evidence/"],
}


def req_block(rid, title, ac=True):
    body = f"### {rid} — {title}\n- status: draft · priority: should · milestone: mvp · owner: unassigned\n- labels: #x\n"
    if ac:
        body += "- 수용: 요청이 오는 경우, 시스템은 결과를 보여야 한다.\n"
    return body + "\n"


class ContractTest(unittest.TestCase):
    def test_valid_domain_first(self):
        layout, errors = kit_layout.validate(DOMAIN_FIRST)
        self.assertEqual(errors, [])
        self.assertEqual(layout["id"]["order"], "domain-first")
        self.assertEqual(layout["domains"]["root"], "docs/{DOMAIN}")

    def test_invalid_declaration_falls_back_whole(self):
        bad = {**DOMAIN_FIRST, "domains": {"root": "docs/x{DOMAIN}"}}
        layout, errors = kit_layout.validate(bad)
        self.assertTrue(errors)
        # 일부 필드만 골라 쓰지 않는다 — 맞는 id.order 도 기본값으로 돌아간다
        self.assertEqual(layout, kit_layout.DEFAULT_LAYOUT)

    def test_path_rules(self):
        for value in ("../x", "/abs", "a//b", "a\\b", " a"):
            _, errors = kit_layout.validate({**DOMAIN_FIRST, "referenceOnly": [value]})
            self.assertTrue(errors, value)

    def test_version_and_order_required(self):
        self.assertTrue(kit_layout.validate({"id": {"order": "type-first"}})[1])
        self.assertTrue(kit_layout.validate({"version": True, "id": {"order": "type-first"}})[1])
        self.assertTrue(kit_layout.validate({"version": 2, "id": {"order": "type-first"}})[1])
        self.assertTrue(kit_layout.validate({"version": 1})[1])

    def test_domain_first_id_grammar(self):
        import re
        layout, _ = kit_layout.validate(DOMAIN_FIRST)
        found = re.findall(kit_layout.id_pattern("REQ", layout),
                           "STR-REQ-001, KYC-REQ-001 REQ-001 STR-REQ-AUTH-0001 KYC-REQ-MERGE-2026-11-17")
        self.assertEqual(found, ["STR-REQ-001", "KYC-REQ-001", "STR-REQ-AUTH-0001"])

    def test_plugin_copy_is_identical(self):
        a = (ROOT / "core/scripts/kit_layout.py").read_bytes()
        b = (ROOT / "plugin/skills/planning-baseline/scripts/kit_layout.py").read_bytes()
        self.assertEqual(a, b, "기준서 스킬의 kit_layout.py 사본이 core 와 다르다 — core 것을 복사한다")


class KitInstallPreservesLayout(unittest.TestCase):
    def test_upgrade_keeps_layout_and_unknown_keys(self):
        mod = runpy.run_path(str(KIT_INSTALL))
        with tempfile.TemporaryDirectory() as d:
            dst = Path(d)
            (dst / ".planning").mkdir()
            f = dst / ".planning" / "kit.json"
            f.write_text(json.dumps({"kitVersion": "0.1.0", "packs": ["decision-log"],
                                     "layout": DOMAIN_FIRST, "futureKey": {"a": 1}}), encoding="utf-8")
            mod["_write_kit_manifest"](dst, add_pack="spec-verify", track="large")
            data = json.loads(f.read_text(encoding="utf-8"))
            self.assertEqual(data["layout"], DOMAIN_FIRST)
            self.assertEqual(data["futureKey"], {"a": 1})
            self.assertEqual(data["packs"], ["decision-log", "spec-verify"])
            self.assertEqual(data["track"], "large")


class DomainFirstProject(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp.name) / "proj"
        subprocess.run([sys.executable, str(KIT_INSTALL), "core", str(cls.root), "--track", "large"],
                       check=True, capture_output=True, text=True)
        kit = cls.root / ".planning" / "kit.json"
        data = json.loads(kit.read_text(encoding="utf-8"))
        data["layout"] = DOMAIN_FIRST
        kit.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        docs = cls.root / "docs"
        # 루트 REQ 는 도메인 문서로 보내는 이동 안내 — 외부 원본 번호만 남아 있다
        (docs / "REQ.md").write_text("# 요구사항 위치 변경\n\n원본 번호 REQ-001 은 [STR](STR/REQ.md) 로 옮겼다.\n",
                                     encoding="utf-8")
        for code, n in (("STR", 2), ("KYC", 1)):
            d = docs / code
            (d / "screens").mkdir(parents=True)
            body = f"# {code} 요건\n\n" + "".join(req_block(f"{code}-REQ-00{i}", f"{code} 요건 {i}") for i in range(1, n + 1))
            if code == "KYC":
                body += "### 통합 전 KYC-REQ-001 — 옛 기록\n\n대응표: KYC-REQ-MERGE-2026-11-17.md\n"
            (d / "REQ.md").write_text(body, encoding="utf-8")
            (d / "INDEX.md").write_text(f"# {code} 인덱스\n\n| ID | 제목 | 도메인 | 상태 | 우선순위 | 마일스톤 | 소유자 | 라벨 | 파일 |\n"
                                        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n", encoding="utf-8")
            (d / "TC.md").write_text(f"# TC\n\n| ID | 대상 |\n| --- | --- |\n| {code}-TC-001 | {code}-REQ-001 |\n",
                                     encoding="utf-8")
            (d / "screens" / f"{code}-SCR-001.md").write_text(f"# {code}-SCR-001\n", encoding="utf-8")
            (d / "DECISIONS.md").write_text(f"# 결정\n\n| ID | 안건 | 상태 |\n| --- | --- | --- |\n| {code}-DEC-001 | 범위 | 미결 |\n",
                                            encoding="utf-8")
        (docs / "STR" / "FEAT.md").write_text(
            "# STR 기능\n\n> 이 문서는 파생물이다 — 단일 진실은 REQ·POL·screens·DECISIONS.\n\n"
            "| ID | 기능 | 근거 |\n| --- | --- | --- |\n| STR-FEAT-001 | 조회 | STR-REQ-001 · STR-DEC-001 · STR-SCR-001 |\n",
            encoding="utf-8")
        (docs / "evidence").mkdir(exist_ok=True)
        (docs / "evidence" / "raw.md").write_text("| STR-REQ-099 | 근거 표 |\n", encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def sh(self, *args):
        return subprocess.run(["bash", *args], cwd=self.root, capture_output=True, text=True)

    def test_1_build_index_writes_domain_indexes(self):
        r = self.sh("scripts/build-index.sh", "--write")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        str_index = (self.root / "docs/STR/INDEX.md").read_text(encoding="utf-8")
        self.assertIn("| STR-REQ-002 |", str_index)
        self.assertIn("./REQ.md#str-req-001", str_index)  # 링크는 INDEX 위치 기준
        kyc_index = (self.root / "docs/KYC/INDEX.md").read_text(encoding="utf-8")
        self.assertEqual(kyc_index.count("| KYC-REQ-001 |"), 1)  # '통합 전' 머리글은 항목이 아니다
        again = self.sh("scripts/build-index.sh")
        self.assertIn("이미 본문과 일치", again.stdout)

    def test_2_check_docs_reads_domains(self):
        self.sh("scripts/build-index.sh", "--write")
        r = self.sh("scripts/check-docs.sh")
        out = r.stdout
        self.assertIn("구조 선언 — domain-first", out)
        self.assertIn("REQ 본문 ↔ docs/STR/INDEX.md 동기화", out)
        self.assertIn("REQ 본문 ↔ docs/KYC/INDEX.md 동기화", out)
        self.assertIn("TC 연결이 없는 REQ: STR-REQ-002", out)
        self.assertIn("[STR/FEAT] 참조 ID 3 종 전부 실재", out)
        self.assertNotIn("ID 포맷 규칙 위반", out)

    def test_3_check_docs_catches_domain_index_drift(self):
        idx = self.root / "docs/KYC/INDEX.md"
        before = idx.read_text(encoding="utf-8")
        try:
            idx.write_text(before + "| KYC-REQ-009 | 유령 | KYC | draft | - | - | - | - | - |\n", encoding="utf-8")
            out = self.sh("scripts/check-docs.sh").stdout
            self.assertIn("본문에 없는데 docs/KYC/INDEX.md 에만 있는 REQ ID: KYC-REQ-009", out)
        finally:
            idx.write_text(before, encoding="utf-8")

    def test_4_invalid_declaration_is_reported(self):
        kit = self.root / ".planning/kit.json"
        before = kit.read_text(encoding="utf-8")
        try:
            data = json.loads(before)
            data["layout"] = {**DOMAIN_FIRST, "id": {"order": "sideways"}}
            kit.write_text(json.dumps(data), encoding="utf-8")
            out = self.sh("scripts/check-docs.sh").stdout
            self.assertIn("구조 선언이 계약에 맞지 않아", out)
            r = self.sh("scripts/build-index.sh")
            self.assertEqual(r.returncode, 1)
        finally:
            kit.write_text(before, encoding="utf-8")

    def test_6_build_index_leaves_project_format_index(self):
        # 01_AML 의 RA 처럼 원문 링크·우선순위만 둔 목차는 프로젝트 양식이다 — 킷 표로 바꾸면 칸이 사라진다
        import shutil
        d = self.root / "docs" / "RA"
        d.mkdir(parents=True)
        (d / "REQ.md").write_text("# RA\n\n" + req_block("RA-REQ-001", "RA 메뉴"), encoding="utf-8")
        own = "# RA 목차\n\n| ID | 요구 | 우선순위 | 원문 |\n| --- | --- | --- | --- |\n| RA-REQ-001 | RA 메뉴 | 미기재 | [원문](https://example.com) |\n"
        (d / "INDEX.md").write_text(own, encoding="utf-8")
        try:
            r = self.sh("scripts/build-index.sh", "--write")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("건드리지 않았다", r.stdout)
            self.assertEqual((d / "INDEX.md").read_text(encoding="utf-8"), own)
        finally:
            shutil.rmtree(d)

    def test_5_baseline_counts_domain_first(self):
        r = subprocess.run([sys.executable, str(BASELINE), "build", str(self.root), "--version", "v0.1",
                            "--date", "2026-11-25", "--summary", "t", "--author", "t"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        counts = json.loads(r.stdout.strip().splitlines()[-1])["counts"]
        # STR-REQ-001·KYC-REQ-001 은 별개, 외부 원본 REQ-001 은 세지 않는다
        self.assertEqual(counts["requirements"], 3)
        self.assertEqual(counts["decisions"], 2)
        self.assertEqual(counts["screens"], 2)
        self.assertEqual(counts["features"], 1)


if __name__ == "__main__":
    unittest.main()
