"""CODE-01: freeze explicit files from a clean local Git commit. No code execution."""
import argparse
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import tempfile


class InputError(Exception):
    def __init__(self, code, location):
        self.code, self.location = code, location
        super().__init__(f'{code}: {location}')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git(repo, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_OPTIONAL_LOCKS='0', GIT_NO_REPLACE_OBJECTS='1',
               GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0')
    try:
        result = subprocess.run(['git', '-C', str(repo), *args], env=env,
                                capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        raise InputError('git_unavailable', 'repo') from None
    if result.returncode:
        raise InputError('git_error', args[0])
    return result.stdout


def state(repo):
    head = git(repo, 'rev-parse', '--verify', 'HEAD^{commit}').decode().strip()
    dirty = git(repo, '-c', 'core.fsmonitor=false', 'status', '--porcelain=v1',
                '-z', '--untracked-files=all', '--ignore-submodules=none')
    if dirty:
        raise InputError('dirty_worktree', 'repo')
    return head


def read(path, location):
    try:
        return Path(path).read_bytes()
    except OSError:
        raise InputError('read_error', location) from None


def names(values, location):
    if not isinstance(values, list) or not values or any(
            not isinstance(v, str) or not v.strip() for v in values):
        raise InputError('invalid_list', location)
    if len(set(values)) != len(values):
        raise InputError('duplicate', location)


def validate_baseline(raw, ref, component, ids):
    try:
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError()
        if not isinstance(ref, dict) or ref.get('kind') != 'Baseline':
            raise ValueError()
        for key in ('project_id', 'id', 'revision'):
            if data[key] != ref[key]:
                raise ValueError()
        if type(data['revision']) is not int or data['revision'] < 1:
            raise ValueError()
        if ref['content_hash'] != digest(raw) or data.get('fixture') is not True:
            raise ValueError()
        if data.get('schema_version') != '0.2' or data.get('publication_state') != 'published':
            raise ValueError()
        criteria = data['criteria']
        by_id = {item['id']: item for item in criteria}
        if len(by_id) != len(criteria):
            raise ValueError()
        for criterion in ids:
            if component not in by_id[criterion]['applies_to']:
                raise ValueError()
    except (ValueError, KeyError, TypeError):
        raise InputError('invalid_baseline', 'baseline_ref') from None


@dataclass
class Snapshot:
    root: Path
    code_ref: dict
    baseline_ref: dict
    source_files: list


@contextmanager
def freeze(repo, baseline, ref, component, criterion_ids, files, repo_id):
    """Yield private snapshot; recheck sources and extracted bytes before success.

    Caller must not publish a completed report until this context exits normally.
    Temporary content is removed on both normal and exceptional exit.
    """
    names(files, 'files')
    names(criterion_ids, 'criterion_ids')
    if not isinstance(component, str) or not component.strip() or not isinstance(repo_id, str) or not repo_id.strip():
        raise InputError('missing_identity', 'component/repo_id')
    repo = Path(repo).resolve()
    top = Path(git(repo, 'rev-parse', '--show-toplevel').decode().strip()).resolve()
    if repo != top:
        raise InputError('require_repo_root', 'repo')
    commit = state(repo)
    raw = read(baseline, 'baseline')
    validate_baseline(raw, ref, component, criterion_ids)
    entries = {}
    for entry in git(repo, 'ls-tree', '-r', '-z', commit).split(b'\0'):
        if entry:
            meta, path = entry.split(b'\t', 1)
            mode, kind, oid = meta.decode().split()
            entries[os.fsdecode(path)] = (mode, kind, oid)
    for name in files:
        path = PurePosixPath(name)
        if path.is_absolute() or '..' in path.parts or str(path) != name or '\\' in name or '\x00' in name:
            raise InputError('invalid_path', 'files')
        if name not in entries or entries[name][0] not in ('100644', '100755') or entries[name][1] != 'blob':
            raise InputError('unsupported_file', name)
        cursor = repo
        for part in path.parts:
            cursor /= part
            if cursor.is_symlink():
                raise InputError('symlink', name)
    fmt = git(repo, 'rev-parse', '--show-object-format').decode().strip()
    # symbolic-ref returns nonzero for detached HEAD; rev-parse supplies HEAD instead.
    branch = git(repo, 'rev-parse', '--abbrev-ref', 'HEAD').decode().strip()
    code_ref = dict(repo_id=repo_id, commit=commit, object_format=fmt,
                    branch=None if branch == 'HEAD' else branch, dirty=False, dirty_included=False)
    with tempfile.TemporaryDirectory(prefix='code-report-') as temp:
        root = Path(temp).resolve()
        if root == repo or repo in root.parents:
            raise InputError('temp_inside_repo', 'temporary_directory')
        (root / 'source').mkdir()
        (root / 'baseline.json').write_bytes(raw)
        records = []
        for name in files:
            content = git(repo, 'cat-file', 'blob', entries[name][2])
            target = root / 'source' / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
            records.append({'path': name, 'sha256': digest(content)})
        yield Snapshot(root, code_ref, dict(ref), records)
        if state(repo) != commit:
            raise InputError('head_changed', 'repo')
        if read(baseline, 'baseline') != raw:
            raise InputError('baseline_changed', 'baseline')
        for record in records:
            target = root / 'source' / record['path']
            if any(part.is_symlink() for part in [target, *target.parents]) or digest(read(target, 'snapshot')) != record['sha256']:
                raise InputError('snapshot_changed', record['path'])
        if read(root / 'baseline.json', 'snapshot_baseline') != raw:
            raise InputError('snapshot_changed', 'baseline')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request', help='JSON with repo, baseline, ref, component, criterion_ids, files, repo_id')
    args = parser.parse_args()
    try:
        request = json.loads(read(args.request, 'request'))
        with freeze(**request) as snapshot:
            result = {'stage': 'input_snapshot', 'status': 'accepted',
                      'code_ref': snapshot.code_ref, 'baseline_ref': snapshot.baseline_ref,
                      'source_files': snapshot.source_files}
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (InputError, ValueError, TypeError) as exc:
        print(json.dumps({'stage': 'input_snapshot', 'status': 'rejected',
                          'code': getattr(exc, 'code', 'invalid_request'),
                          'location': getattr(exc, 'location', 'request')}))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
