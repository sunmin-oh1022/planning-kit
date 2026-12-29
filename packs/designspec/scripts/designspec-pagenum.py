#!/usr/bin/env python3
"""화면설계서 쪽 번호 — 모든 쪽 오른쪽 아래에 'p. N / 전체'. Standard library only.

규칙: rules/methodology/designspec.md '쪽 번호'
- 쪽은 `<div class="page …">` 하나다. 표지를 포함해 첫 쪽이 1이다. HTML 주석 안의 쪽(예시 블록)은 세지 않는다.
- 문서가 이미 `<div class="pageno">N / 전체</div>` 로 쪽 번호를 쓰고 있으면 그 형식을 그대로 두고 번호만 다시 매긴다
  (두 번 찍히지 않게). 확인도 그것을 쪽 번호로 인정한다.
- 다시 실행해도 결과가 같다(이미 있는 쪽 번호·CSS 는 지우고 다시 넣는다).
- 동결본(`_vX.Y.html`)·`.baseline/`·`_template` 은 고치지 않는다.

  python3 scripts/designspec-pagenum.py FILE…          # 넣기(쪽을 넣거나 뺀 뒤 다시 실행)
  python3 scripts/designspec-pagenum.py --check FILE…  # 확인만. 빠졌거나 어긋나면 종료 1
  python3 scripts/designspec-pagenum.py --check        # prototype/ 아래 라이브 화면설계서 전부
"""
import argparse
from pathlib import Path
import re
import sys

PAGE_OPEN = re.compile(r'<div class="page(?:\s[^"]*)?"[^>]*>')
PGNO = re.compile(r'<div class="pgno">p\. (\d+) / (\d+)</div>')
OWN = re.compile(r'<div class="pageno">\s*(\d+)\s*/\s*(\d+)\s*</div>')  # 프로젝트가 손으로 넣어 쓰던 형식
STYLE_ID = '<style id="ds-pgno">'
CSS = (STYLE_ID + '.page{position:relative}.page>.pgno{position:absolute;right:11mm;bottom:3mm;'
       'font-size:9px;line-height:1;color:#777;letter-spacing:.3px}</style>')
COMMENT = re.compile(r'<!--.*?-->', re.S)
FROZEN = re.compile(r'_v\d+\.\d+(?:\.\d+)?\.html$')


def strip(html):
    html = re.sub(r'<div class="pgno">[^<]*</div>', '', html)
    return re.sub(re.escape(STYLE_ID) + r'[^<]*</style>\n?', '', html)


def visible(html):
    return COMMENT.sub('', html)


def add_page_numbers(html):
    own = bool(OWN.search(visible(html)))
    html = OWN.sub('', strip(html)) if own else strip(html)
    total = len(PAGE_OPEN.findall(visible(html)))
    if not total:
        raise ValueError('쪽(<div class="page">)이 없음')
    if '</head>' not in visible(html):
        raise ValueError('</head> 없음')
    count = iter(range(1, total + 1))
    if own:
        number = lambda m: f'{m.group(0)}<div class="pageno">{next(count)} / {total}</div>'
    else:
        number = lambda m: f'{m.group(0)}<div class="pgno">p. {next(count)} / {total}</div>'
    # 주석 구간은 그대로 두고 그 사이 본문에만 번호를 넣는다
    parts, last = [], 0
    for c in COMMENT.finditer(html):
        parts += [PAGE_OPEN.sub(number, html[last:c.start()]), c.group(0)]
        last = c.end()
    parts.append(PAGE_OPEN.sub(number, html[last:]))
    out = ''.join(parts)
    return out if own else out.replace('</head>', CSS + '\n</head>', 1)


def check(html):
    html = visible(html)
    total = len(PAGE_OPEN.findall(html))
    own = OWN.findall(html)
    nums = own or PGNO.findall(html)
    ok = (total > 0 and len(nums) == total and (bool(own) or STYLE_ID in html)
          and not (own and PGNO.search(html))
          and all(int(n) == i + 1 and int(t) == total for i, (n, t) in enumerate(nums)))
    return ok, total, len(nums)


def protected(path):
    name = path.name
    if '.baseline' in path.parts:
        return '.baseline 은 release-cut 으로만 갱신'
    if FROZEN.search(name):
        return '버전 동결본은 불변'
    if name.startswith('_template'):
        return '양식은 쪽을 복제해 쓰므로 번호를 넣지 않음'
    return None


def live_specs(root):
    return sorted(p for p in (root / 'prototype').rglob('*.designspec.html')
                  if '.baseline' not in p.parts and not p.name.startswith('_template'))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--check', action='store_true', help='고치지 않고 확인만')
    parser.add_argument('files', nargs='*', type=Path)
    args = parser.parse_args()
    files = args.files or (live_specs(Path.cwd()) if args.check else [])
    if not files:
        if args.check:
            print('라이브 화면설계서 없음 — 확인할 것이 없습니다')
            return 0
        parser.error('쪽 번호를 넣을 파일을 지정하세요')
    fail = 0
    for path in files:
        if not path.is_file():
            print(f'FAIL: {path} — 파일 없음')
            fail = 1
            continue
        html = path.read_text(encoding='utf-8')
        if args.check:
            ok, total, numbered = check(html)
            print(f"{'PASS' if ok else 'FAIL'}: {path} — 쪽 {total}, 번호 {numbered}")
            fail |= 0 if ok else 1
            continue
        reason = protected(path)
        if reason:
            print(f'SKIP: {path} — {reason}')
            fail = 1
            continue
        try:
            out = add_page_numbers(html)
        except ValueError as exc:
            print(f'FAIL: {path} — {exc}')
            fail = 1
            continue
        if out != html:
            path.write_text(out, encoding='utf-8')
        print(f'쪽 번호: {path} — {check(out)[1]}쪽')
    return fail


if __name__ == '__main__':
    sys.exit(main())
