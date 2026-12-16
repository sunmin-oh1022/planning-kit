#!/usr/bin/env python3
"""Bundle a built manual (index.html + css/js/assets) into ONE self-contained HTML file.

For handing the manual to people by mail/messenger/shared drive, where a folder of files breaks.
The build output is only read; the bundle must not already exist. Python standard library only.

  python3 scripts/bundle-manual.py outputs/manual-review-01 "deliver/[USER] 콘솔 이용 가이드.html"

The bundle is a copy: rebuild and re-bundle after every content change.
Internal review notes (REVIEW.md, build.json, inventory) are not included.
"""
import argparse, base64, mimetypes, re
from pathlib import Path


def inside(base, ref):
    p = (base / ref).resolve()
    if not p.is_relative_to(base.resolve()) or not p.is_file():
        raise ValueError('Missing or outside reference: ' + ref)
    return p


def bundle(build_dir, dest):
    build_dir = Path(build_dir)
    if dest.exists():
        raise ValueError('Bundle exists; choose a new file name')
    html = (build_dir / 'index.html').read_text(encoding='utf-8')
    counts = {}

    def css(m):
        counts['css'] = counts.get('css', 0) + 1
        return '<style>' + inside(build_dir, m.group(1)).read_text(encoding='utf-8') + '</style>'

    def js(m):
        counts['js'] = counts.get('js', 0) + 1
        return '<script>' + inside(build_dir, m.group(1)).read_text(encoding='utf-8') + '</script>'

    def img(m):
        counts['img'] = counts.get('img', 0) + 1
        p = inside(build_dir, m.group(1))
        mime = mimetypes.guess_type(p.name)[0] or 'application/octet-stream'
        return f'src="data:{mime};base64,{base64.b64encode(p.read_bytes()).decode()}"'

    html = re.sub(r'<link rel="stylesheet" href="(?![a-z]+:|//)([^"]+)">', css, html)
    html = re.sub(r'<script src="(?![a-z]+:|//)([^"]+)"></script>', js, html)
    html = re.sub(r'src="(?![a-z]+:|//|#)([^"]+)"', img, html)
    left = re.findall(r'(?:href|src)="(?![a-z]+:|//|#)([^"]+\.(?:css|js|png|jpe?g|webp|svg|gif))"', html)
    if left:
        raise ValueError('Unbundled local references: ' + ', '.join(sorted(set(left))))
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding='utf-8')
    return counts


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('build_dir', type=Path)
    ap.add_argument('dest', type=Path)
    a = ap.parse_args()
    try:
        counts = bundle(a.build_dir, a.dest)
        print(f'Bundled {a.dest} · css {counts.get("css", 0)} · js {counts.get("js", 0)} · images {counts.get("img", 0)} · {a.dest.stat().st_size / 1e6:.1f}MB')
    except (ValueError, OSError) as ex:
        ap.exit(1, str(ex) + '\n')
