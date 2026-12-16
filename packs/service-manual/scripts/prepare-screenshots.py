#!/usr/bin/env python3
"""Prepare provided screenshots (captured by people on a real server) for build-manual.py.

Use this when you cannot run capture-manual.cjs: the screens live on a dev/production server
and someone else took the screenshots. The tool masks personal data, crops each screen,
converts badge positions to 0~1 marks and writes a NEW config with screenshot evidence.
Originals are only read. Requires Pillow (pip install pillow); build-manual.py stays stdlib-only.

  python3 scripts/prepare-screenshots.py --audit manual-work/screenshots
  python3 scripts/prepare-screenshots.py manual-work/config.json manual-work/screenshot-plan.json prepared.json

Plan coordinates are in layout pixels (1x). Set "scale" to the capture's device pixel ratio
(2 for Retina). See manual-kit/screenshot-plan.example.json.
"""
import argparse, hashlib, json, sys
from pathlib import Path

IMAGE_SUFFIXES = {'.png', '.jpg', '.jpeg', '.webp'}


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def local(root, name):
    p = (root / name).resolve()
    if not p.is_relative_to(root.resolve()):
        raise ValueError('Path outside config folder: ' + name)
    return p


def box4(v, what):
    if not (isinstance(v, list) and len(v) == 4 and all(isinstance(x, (int, float)) for x in v) and v[0] < v[2] and v[1] < v[3]):
        raise ValueError(f'{what}: box must be [x1, y1, x2, y2] with x1<x2, y1<y2')
    return v


def inside(inner, outer):
    return outer[0] <= inner[0] and outer[1] <= inner[1] and inner[2] <= outer[2] and inner[3] <= outer[3]


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def check_job(job, scale, size):
    """Return errors for one job. size = source image (w, h) in device pixels."""
    errors, name = [], job.get('page', '?') + ':' + job.get('image', '?')
    try:
        crop = box4(job.get('crop'), name + ' crop')
    except ValueError as ex:
        return [str(ex)]
    if crop[0] < 0 or crop[1] < 0 or crop[2] * scale > size[0] + 0.5 or crop[3] * scale > size[1] + 0.5:
        errors.append(f'{name}: crop outside source image ({size[0] / scale:g}x{size[1] / scale:g} at scale {scale:g})')
    for r in job.get('redact', []):
        try:
            box4(r, name + ' redact')
        except ValueError as ex:
            errors.append(str(ex)); continue
        if not overlaps(r, crop):
            errors.append(f'{name}: redact box {r} does not touch the crop (wrong coordinates?)')
    numbers = []
    for m in job.get('marks', []):
        numbers.append(m.get('number'))
        if 'box' in m:
            try:
                b = box4(m['box'], f'{name} mark {m.get("number")}')
            except ValueError as ex:
                errors.append(str(ex)); continue
        elif isinstance(m.get('point'), list) and len(m['point']) == 2:
            b = [m['point'][0], m['point'][1], m['point'][0], m['point'][1]]
        else:
            errors.append(f'{name}: mark {m.get("number")} needs box [x1,y1,x2,y2] or point [x,y]'); continue
        if not inside(b, crop):
            errors.append(f'{name}: mark {m.get("number")} is outside the crop')
    if numbers != list(range(1, len(numbers) + 1)):
        errors.append(f'{name}: mark numbers must be 1..n in order, got {numbers}')
    return errors


def pixelate(img, box, block):
    from PIL import Image
    region = img.crop(box)
    w, h = region.size
    small = region.resize((max(1, w // block), max(1, h // block)), Image.BILINEAR)
    img.paste(small.resize((w, h), Image.NEAREST), box)


def prepare(config, plan_path, output):
    try:
        from PIL import Image
    except ImportError:
        raise ValueError('Pillow is required: pip install pillow')
    root = config.parent
    c = json.loads(config.read_text())
    plan = json.loads(plan_path.read_text())
    out_cfg = local(root, str(output))
    if out_cfg.exists():
        raise ValueError('Output config exists; choose a new name')
    scale = plan.get('scale', 1)
    max_width = plan.get('max_width')
    block = plan.get('mosaic_block', 10)
    pages = {p['id']: p for p in c.get('pages', [])}
    jobs = plan.get('jobs', [])
    if not jobs:
        raise ValueError('No jobs in plan')
    errors, opened, targets = [], {}, set()
    for job in jobs:
        if job.get('page') not in pages:
            errors.append('Unknown page: ' + str(job.get('page'))); continue
        src, dest = local(root, job['source']), local(root, job['image'])
        if not src.is_file():
            errors.append('Missing source: ' + job['source']); continue
        if dest.exists():
            errors.append('Image exists (originals and earlier outputs are never overwritten): ' + job['image'])
        if dest in targets:
            errors.append('Two jobs write the same image: ' + job['image'])
        targets.add(dest)
        if src not in opened:
            with Image.open(src) as im:
                opened[src] = im.size
        errors += check_job(job, scale, opened[src])
    if errors:
        raise ValueError('\n'.join(errors))
    for job in jobs:
        src, dest = local(root, job['source']), local(root, job['image'])
        before = digest(src)
        img = Image.open(src).convert('RGB')
        for r in job.get('redact', []):
            pixelate(img, tuple(round(v * scale) for v in r), block)
        x1, y1, x2, y2 = job['crop']
        shot = img.crop(tuple(round(v * scale) for v in job['crop']))
        if max_width and shot.width > max_width:
            shot = shot.resize((max_width, round(shot.height * max_width / shot.width)), Image.LANCZOS)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shot.save(dest, optimize=True)
        if digest(src) != before:
            raise ValueError('Source changed during preparation: ' + job['source'])
        w, h = x2 - x1, y2 - y1
        marks = []
        for m in job.get('marks', []):
            b = m['box'] if 'box' in m else [m['point'][0], m['point'][1], m['point'][0], m['point'][1]]
            marks.append({'number': m['number'], 'x': round((b[0] - x1) / w, 4), 'y': round((b[1] - y1) / h, 4),
                          'w': round((b[2] - b[0]) / w, 4), 'h': round((b[3] - b[1]) / h, 4)})
        pages[job['page']].setdefault('screenshots', []).append({
            'source': job['source'], 'image': job['image'], 'source_sha256': before, 'image_sha256': digest(dest),
            'capture_id': 'screenshot:' + before[:12], 'crop': job['crop'], 'redact': job.get('redact', []),
            'scale': scale, 'marks': marks})
        print(f"{job['page']}: {job['image']} {shot.width}x{shot.height} marks={len(marks)} redact={len(job.get('redact', []))}")
    out_cfg.write_text(json.dumps(c, ensure_ascii=False, indent=2) + '\n')
    return len(jobs)


def audit(folder):
    """Report duplicates and unusual sizes before writing the plan. Read-only."""
    try:
        from PIL import Image
    except ImportError:
        raise ValueError('Pillow is required: pip install pillow')
    files = sorted(p for p in Path(folder).rglob('*') if p.suffix.lower() in IMAGE_SUFFIXES)
    if not files:
        raise ValueError('No images in ' + str(folder))
    seen, sizes, rows = {}, {}, []
    for p in files:
        h = digest(p)
        with Image.open(p) as im:
            size = im.size
        sizes.setdefault(size[0], []).append(p)
        rows.append((p, size, h, seen.get(h)))
        seen.setdefault(h, p)
    common_width = max(sizes, key=lambda k: len(sizes[k]))
    print(f'{len(files)} images · most common width {common_width}px')
    for p, size, h, dup in rows:
        notes = []
        if dup:
            notes.append('same bytes as ' + dup.name)
        if size[0] != common_width:
            notes.append('different width — check it is not a partial/mis-cropped capture')
        print(f'{p.relative_to(folder)}\t{size[0]}x{size[1]}\t{h[:12]}' + ('\t' + '; '.join(notes) if notes else ''))
    return len(files)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('config', nargs='?', type=Path)
    ap.add_argument('plan', nargs='?', type=Path)
    ap.add_argument('output', nargs='?', type=Path, help='new config file name, relative to the config folder')
    ap.add_argument('--audit', type=Path, metavar='FOLDER', help='list duplicates and unusual sizes, then exit')
    a = ap.parse_args()
    try:
        if a.audit:
            audit(a.audit)
        elif a.config and a.plan and a.output:
            print('Prepared', prepare(a.config, a.plan, a.output), 'screenshots')
        else:
            ap.error('give config plan output, or --audit FOLDER')
    except (ValueError, KeyError, OSError, TypeError) as ex:
        ap.exit(1, str(ex) + '\n')
