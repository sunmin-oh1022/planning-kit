#!/usr/bin/env python3
"""Read-only, opt-in popup/release audit. Standard library only."""
import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys

FIELDS = ('entry', 'fields', 'buttons', 'validation', 'result', 'states')
BEHAVIORS = ('scroll', 'close', 'focus', 'duplicateSubmit', 'errorInput')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Elements(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.ids = {}
        self.popups = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        ident = attrs.get('id')
        if ident:
            self.ids[ident] = self.ids.get(ident, 0) + 1
        if tag == 'dialog' or attrs.get('role') in ('dialog', 'alertdialog') or 'data-popup-key' in attrs:
            self.popups.append((ident, self.getpos()[0]))


class Audit:
    def __init__(self, root, release=False):
        self.root = root.resolve()
        self.release = release
        self.findings = []

    def issue(self, kind, where, message):
        self.findings.append({'kind': kind, 'where': where, 'message': message})

    def path(self, value):
        if not isinstance(value, str) or not value:
            raise ValueError('프로젝트 상대 경로 필요')
        p = (self.root / value).resolve()
        if Path(value).is_absolute() or not p.is_relative_to(self.root):
            raise ValueError('프로젝트 외부 경로는 지원하지 않음')
        return p

    def ref(self, value, where):
        if not isinstance(value, str) or '#' not in value:
            self.issue('undefined', where, '파일#앵커 근거 필요')
            return
        filename, anchor = value.rsplit('#', 1)
        p = self.path(filename)
        if not p.is_file():
            self.issue('mismatch', where, f'참조 파일 없음: {filename}')
            return
        text = p.read_text(encoding='utf-8')
        # HTML uses real IDs; Markdown uses explicit HTML anchors, outside fenced examples.
        if p.suffix.lower() == '.md':
            text = re.sub(r'(?ms)^\s*(`{3,}|~{3,}).*?^\s*\1\s*$', '', text)
        count = Elements(text).ids.get(anchor, 0)
        if not anchor or count != 1:
            self.issue('mismatch', where, f'앵커 없음 또는 중복: {value} ({count})')

    def evidence(self, record, where):
        if not isinstance(record, dict) or not record:
            self.issue('unverified', where, '검사 근거 없음')
            return
        self.ref(record.get('ref'), where)
        filename = record.get('ref', '').split('#')[0]
        if filename:
            p = self.path(filename)
            if p.is_file() and record.get('sha256') != digest(p):
                self.issue('unverified', where, '검사 근거 파일이 변경됨 또는 해시 없음')
        if not record.get('method') or not record.get('checkedAt'):
            self.issue('unverified', where, '검사 방법·시점 없음')

    def run(self, data):
        if data.get('schemaVersion') != 1:
            raise ValueError('schemaVersion은 1이어야 함')
        scope = data.get('scope', {})
        for key in ('targets', 'method', 'excluded'):
            if key not in scope or (key != 'excluded' and not scope[key]):
                self.issue('unverified', 'scope', f'검사 범위 {key} 누락')
        self.evidence(scope.get('review'), 'scope.review')
        sources = data.get('sources', [])
        if not sources:
            self.issue('unverified', 'sources', '검사할 프로토타입 파일 미지정')
        discovered = set()
        for filename in sources:
            p = self.path(filename)
            if not p.is_file():
                self.issue('unverified', filename, '프로토타입을 읽을 수 없음')
                continue
            for anchor, line in Elements(p.read_text(encoding='utf-8')).popups:
                if anchor:
                    discovered.add(f'{filename}#{anchor}')
                else:
                    self.issue('unverified', f'{filename}:{line}', '팝업 후보에 ID 없음 — 수동 대응 필요')
        hashes = data.get('inputHashes', {})
        required = set(sources)
        for popup in data.get('popups', []):
            for field in ('prototype', 'spec', 'mockup'):
                ref = popup.get(field)
                if isinstance(ref, str):
                    required.add(ref.split('#')[0])
            for ref in popup.get('definition', {}).values():
                if isinstance(ref, str):
                    required.add(ref.split('#')[0])
            for behavior in popup.get('behaviors', {}).values():
                ref = behavior.get('policy')
                if isinstance(ref, str):
                    required.add(ref.split('#')[0])
        for filename in required:
            p = self.path(filename)
            if p.is_file() and hashes.get(filename) != digest(p):
                self.issue('unverified', filename, '조사 이후 입력 변경 또는 입력 해시 없음')
        entries = data.get('popups', [])
        keys, mapped = set(), set()
        for item in entries:
            key = item.get('key')
            if not isinstance(key, str) or not key or key in keys:
                self.issue('mismatch', 'popups', '팝업 키 누락 또는 중복')
            keys.add(key)
            for name in ('prototype', 'spec', 'mockup'):
                self.ref(item.get(name), f'{key}.{name}')
            proto = item.get('prototype', '')
            if proto.split('#')[0] not in sources:
                self.issue('mismatch', str(key), '팝업 프로토타입이 sources 범위 밖')
            mapped.add(proto)
            for field in FIELDS:
                # Evidence points to SCR sections, not duplicated policy values.
                self.ref(item.get('definition', {}).get(field), f'{key}.{field}')
            obs = item.get('implementation', {})
            if obs.get('status') not in ('observed', 'unverified'):
                self.issue('undefined', str(key), '구현 확인 상태 필요')
            if obs.get('status') != 'observed':
                self.issue('unverified', str(key), '현행 구현 미확인')
            else:
                self.evidence(obs.get('evidence'), f'{key}.implementation')
                if not obs.get('environment') or not obs.get('version'):
                    self.issue('unverified', str(key), '구현 확인 환경·버전 없음')
            if item.get('openQuestions'):
                self.issue('undefined', str(key), '확인 필요 사항이 남아 있음')
            for name in BEHAVIORS:
                record = item.get('behaviors', {}).get(name, {})
                status = record.get('status')
                if status == 'na' and record.get('reason'):
                    self.ref(record.get('policy'), f'{key}.{name}.policy')
                elif status == 'pass':
                    self.ref(record.get('policy'), f'{key}.{name}.policy')
                    self.evidence(record.get('evidence'), f'{key}.{name}')
                elif status == 'fail':
                    self.issue('mismatch', f'{key}.{name}', '정의된 동작과 불일치')
                else:
                    self.issue('unverified', f'{key}.{name}', '동작 미확인 또는 N/A 근거 없음')
        for missing in sorted(discovered - mapped):
            self.issue('mismatch', missing, '프로토타입 팝업이 대조 목록에 없음')
        if self.release:
            self.check_release(data.get('release', {}))
        return self.findings

    def check_release(self, release):
        if not release:
            self.issue('unverified', 'release', '배포 대상 미지정')
            return
        version = release.get('version', '')
        if not re.fullmatch(r'v\d+\.\d+(?:\.\d+)?', version):
            self.issue('undefined', 'release.version', '정확한 배포 버전 필요')
        self.evidence(release.get('revisionReview'), 'release.revisionReview')
        revision = release.get('revision', '')
        self.ref(revision, 'release.revision')
        # Version must be on the identified revision row, not merely elsewhere on the cover.
        if '#' in revision:
            filename, anchor = revision.rsplit('#', 1)
            p = self.path(filename)
            if p.is_file():
                text = p.read_text(encoding='utf-8')
                row = re.search(r'<tr\b[^>]*\bid=["\']' + re.escape(anchor) + r'["\'][^>]*>(.*?)</tr>', text, re.S | re.I)
                if not row or not re.search(r'(?<![\w.])' + re.escape(version) + r'(?![\w.])', row.group(1)):
                    self.issue('mismatch', revision, '대상 버전 개정이력 행 없음')
        paths = {}
        for name in ('source', 'frozen', 'pdf', 'receipt'):
            p = self.path(release.get(name))
            paths[name] = p
            if not p.is_file():
                self.issue('mismatch', str(p), f'배포 {name} 파일 없음')
        if not all(p.is_file() for p in paths.values()):
            return
        if digest(paths['source']) != digest(paths['frozen']):
            self.issue('mismatch', 'release', '배포 시점 원본과 동결본 불일치')
        receipt = json.loads(paths['receipt'].read_text(encoding='utf-8'))
        if receipt.get('schemaVersion') != 1 or receipt.get('version') != version:
            self.issue('mismatch', 'release.receipt', '빌드 기록 버전 불일치')
        inputs = receipt.get('inputs', {})
        if not inputs:
            self.issue('unverified', 'release.receipt', '빌드 입력 자산 기록 없음')
        for filename, expected in inputs.items():
            p = self.path(filename)
            if not p.is_file() or digest(p) != expected:
                self.issue('mismatch', filename, '빌드 입력 자산 변경 또는 누락')
        for name in ('source', 'pdf'):
            record = receipt.get(name, {})
            if record.get('path') != release[name] or record.get('sha256') != digest(paths[name]):
                self.issue('mismatch', 'release.' + name, '빌드 이후 변경됨 또는 빌드 경로 불일치')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path.cwd())
    parser.add_argument('--manifest', default='docs/designspec-audit.json')
    parser.add_argument('--release', action='store_true', help='명시한 배포 시점의 파일만 엄격 검사')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    audit = Audit(args.root, args.release)
    try:
        manifest = audit.path(args.manifest)
        if not manifest.exists():
            audit.issue('unverified', args.manifest, '검사 목록 없음 — 기존 문서는 변경하지 않음')
        else:
            audit.run(json.loads(manifest.read_text(encoding='utf-8')))
    except (OSError, ValueError, TypeError, AttributeError, KeyError) as e:
        audit.issue('unverified', args.manifest, f'검사 입력 오류: {e}')
    result = {'mode': 'release' if args.release else 'daily', 'findings': audit.findings,
              'status': 'needs-review' if audit.findings else 'checked-scope-only'}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        labels = {'mismatch': '불일치', 'undefined': '정의 누락', 'unverified': '검사 불가'}
        for issue in audit.findings:
            print(f"[{labels[issue['kind']]}] {issue['where']}: {issue['message']}")
        print(f"DESIGNSPEC AUDIT: {result['status']} ({len(audit.findings)}) — 선언된 범위만 검사")
    return int(args.release and bool(audit.findings))


if __name__ == '__main__':
    sys.exit(main())
