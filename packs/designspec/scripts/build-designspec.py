#!/usr/bin/env python3
"""Build a PDF and bind it to the exact input bytes; no document edits."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', required=True)
    p.add_argument('--pdf', required=True, help='새 출력 경로; 기존 배포 PDF는 덮어쓰지 않음')
    p.add_argument('--version', required=True)
    args = p.parse_args()
    root = Path.cwd().resolve()
    source, target = (root / args.source).resolve(), (root / args.pdf).resolve()
    if not all(x.is_relative_to(root) for x in (source, target)):
        p.error('프로젝트 내부 경로만 지원')
    if not re.fullmatch(r'v\d+\.\d+(?:\.\d+)?', args.version):
        p.error('버전은 vX.Y 또는 vX.Y.Z')
    receipt = Path(str(target) + '.build.json')
    if target.exists() or receipt.exists():
        p.error('출력/빌드 기록이 이미 존재함 — 새 후보 경로를 지정하세요')
    # The renderer resolves assets relative to the source folder. Bind all local input
    # files conservatively, so a CSS/image change cannot reuse an old PDF receipt.
    inputs = {p.relative_to(root).as_posix(): sha(p) for p in source.parent.rglob('*')
              if p.is_file() and p not in (target, receipt)}
    before = sha(source)
    target.parent.mkdir(parents=True, exist_ok=True)
    # Existing renderer creates scratch files next to input. Isolate the full input directory.
    import shutil
    with tempfile.TemporaryDirectory(prefix='designspec-build-') as tmp:
        work = Path(tmp)
        shutil.copytree(source.parent, work / 'input')
        rendered = work / 'input' / '_designspec_candidate.pdf'
        if rendered.exists():
            raise RuntimeError('입력 폴더에 빌드 임시 이름이 이미 존재함')
        subprocess.run(['bash', str(root / 'prototype/build-pdf.sh'),
                        str(work / 'input' / source.name), str(rendered)], check=True)
        if not rendered.is_file() or not rendered.read_bytes().startswith(b'%PDF-'):
            raise RuntimeError('유효한 PDF 출력 없음')
        if any(not (root / name).is_file() or sha(root / name) != value for name, value in inputs.items()):
            raise RuntimeError('빌드 중 소스 변경 — 배포 기록 생성 중단')
        data = {'schemaVersion': 1, 'version': args.version,
                'builtAt': datetime.now(timezone.utc).isoformat(), 'inputs': inputs,
                'source': {'path': source.relative_to(root).as_posix(), 'sha256': before},
                'pdf': {'path': target.relative_to(root).as_posix(), 'sha256': sha(rendered)}}
        # Exclusive creation also protects a target created while the renderer was running.
        with target.open('xb') as out:
            out.write(rendered.read_bytes())
        with receipt.open('x', encoding='utf-8') as out:
            json.dump(data, out, ensure_ascii=False, indent=2)
            out.write('\n')
    print(f'PDF: {target}\n빌드 기록: {receipt}')


if __name__ == '__main__':
    main()
