"""Local code-report collection and verification CLI (trusted authored samples)."""
import argparse
import json
import os
from pathlib import Path, PurePosixPath
import platform
import sys
import uuid

from snapshot import InputError, digest, freeze, git, read, state
from observe import observe
from runner import now, run_tests

PROFILE = 'local-code-report/0.1'
FREEZE_KEYS = ('repo', 'baseline', 'ref', 'component', 'criterion_ids', 'files', 'repo_id')
REQUIRED = set(FREEZE_KEYS) | {'owner', 'id', 'revision', 'mappings', 'run_tests', 'timeout_seconds'}


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')


def relative(name):
    if not isinstance(name, str) or not name or '\\' in name or '\x00' in name:
        raise InputError('invalid_path', 'artifact')
    path = PurePosixPath(name)
    if path.is_absolute() or '..' in path.parts or str(path) != name or name == '.':
        raise InputError('invalid_path', 'artifact')
    return path


def no_links(path):
    if any(p.is_symlink() for p in [path, *path.parents]):
        raise InputError('symlink', 'path')


def markdown(report):
    # JSON values in fenced text retain newlines and delimiters without table ambiguity.
    lines = ['# 로컬 구현 보고', '', '> JSON 정본에서 생성. 사람 확인 전 가상 서비스 보고.', '',
             f"- 보고: {report['id']} / {report['revision']}",
             f"- 컴포넌트: {report['component']}", f"- 코드 commit: {report['code_ref']['commit']}",
             '', '## 관찰값', '']
    for obs in report['observations']:
        lines.extend(['```json', json.dumps(obs, ensure_ascii=False, sort_keys=True), '```', ''])
    lines.extend(['## 테스트', '', '```json', json.dumps(report['test_runs'], ensure_ascii=False, sort_keys=True), '```',
                  '', '## 미구현·예외·의존관계', '', '```json',
                  json.dumps({k: report[k] for k in ('omissions', 'exceptions', 'dependencies')}, ensure_ascii=False, sort_keys=True), '```', ''])
    return '\n'.join(lines).encode('utf-8')


def validate_request(request):
    if not isinstance(request, dict) or not REQUIRED <= set(request) or set(request) - REQUIRED - {'dependencies'}:
        raise InputError('request_fields', 'request')
    for name in ('owner', 'id'):
        if not isinstance(request[name], str) or not request[name].strip() or '\n' in request[name]:
            raise InputError('invalid_identity', name)
    if type(request['revision']) is not int or request['revision'] < 1:
        raise InputError('invalid_revision', 'revision')
    if type(request['run_tests']) is not bool or type(request['timeout_seconds']) is not int or request['timeout_seconds'] < 1:
        raise InputError('invalid_test_options', 'run_tests/timeout_seconds')



def validate_dependencies(dependencies, component, baseline_ref, baseline, evidence):
    if not isinstance(dependencies, list):
        raise InputError('invalid_dependencies', 'dependencies')
    known = {e['id'] for e in evidence}
    for item in dependencies:
        required = {'from_ref', 'relation', 'declared_by', 'evidence_refs', 'target_ref',
                    'target_kind', 'resolution_status', 'resolution_evidence'}
        if not isinstance(item, dict) or set(item) != required:
            raise InputError('invalid_dependency', 'dependencies')
        if (item['from_ref'] != {'component': component}
                or item['relation'] not in ('implements', 'depends_on', 'verifies')
                or not isinstance(item['declared_by'], str) or not item['declared_by'].strip()
                or not isinstance(item['evidence_refs'], list)
                or any(not isinstance(e, str) or e not in known for e in item['evidence_refs'])):
            raise InputError('dependency_source', 'dependencies')
        target = item['target_ref']
        kind = item['target_kind']
        if not isinstance(target, dict):
            raise InputError('dependency_target', 'dependencies')
        registered = False
        if kind == 'criterion':
            if set(target) != {'baseline_ref', 'criterion_id'} or not isinstance(target['criterion_id'], str):
                raise InputError('dependency_target', 'dependencies')
            registered = target['baseline_ref'] == baseline_ref and target['criterion_id'] in {c['id'] for c in baseline['criteria']}
        elif kind in ('component', 'external_symbol'):
            if set(target) != {kind} or not isinstance(target[kind], str) or not target[kind].strip():
                raise InputError('dependency_target', 'dependencies')
            registered = kind == 'component' and target[kind] in baseline['expected_components']
        else:
            raise InputError('dependency_target', 'dependencies')
        if item['resolution_status'] == 'unresolved':
            if item['resolution_evidence'] is not None:
                raise InputError('dependency_resolution', 'dependencies')
        elif item['resolution_status'] == 'resolved':
            if (not registered or not item['evidence_refs'] or not isinstance(item['resolution_evidence'], str)
                    or not item['resolution_evidence'].strip()):
                raise InputError('dependency_resolution', 'dependencies')
        else:
            raise InputError('dependency_resolution', 'dependencies')


def collect(request, output):
    """Reserve new destination. Only collection=completed makes artifacts consumable."""
    started = now()
    output = Path(output).absolute()
    created = []
    reserved = False
    collection = dict(profile=PROFILE, collection_id=str(uuid.uuid4()), status='failed',
                      started_at=started, finished_at=None, errors=[], artifacts=[])
    try:
        validate_request(request)
        no_links(output)
        repo = Path(request['repo']).resolve()
        destination = output.resolve()
        if destination == repo or repo in destination.parents:
            raise InputError('output_inside_repo', 'output')
        # Parent must exist; do not create unrelated directory trees on invalid input.
        output.mkdir()
        reserved = True
        with freeze(**{key: request[key] for key in FREEZE_KEYS}) as snapshot:
            raw = read(snapshot.root / 'baseline.json', 'baseline')
            baseline = json.loads(raw)
            observations, evidence, payloads = observe(snapshot, request['criterion_ids'], request['mappings'], baseline)
            test_run, log = run_tests(snapshot, request['run_tests'], request['timeout_seconds'])
            if request['run_tests']:
                location = 'evidence/tests-1.log'
                payloads[location] = log
                evidence.append(dict(id='test-output-1', kind='test_output', location=location,
                                     sha256=digest(log), code_commit=snapshot.code_ref['commit'],
                                     criterion_ids=list(request['criterion_ids']), test_run_id=test_run['id']))
                test_run['evidence_refs'] = ['test-output-1']
            dependencies = request.get('dependencies', [])
            validate_dependencies(dependencies, request['component'], snapshot.baseline_ref, baseline, evidence)
            report = dict(schema_version=PROFILE, kind='ImplementationReport', fixture=True,
                          sample_kind='executable_local', project_id=baseline['project_id'],
                          id=request['id'], revision=request['revision'], created_at=now(),
                          component=request['component'], owner=request['owner'],
                          criterion_ids=list(request['criterion_ids']), baseline_ref=snapshot.baseline_ref,
                          code_ref=snapshot.code_ref, source_files=snapshot.source_files,
                          observations=observations, evidence=evidence, test_runs=[test_run],
                          omissions=[{'criterion_id': o['criterion_id'], 'reason': o['reason']}
                                     for o in observations if o['status'] == 'unavailable'],
                          exceptions=[], dependencies=dependencies, review_state='unconfirmed')
            payloads['baseline.json'] = raw
            payloads['report.json'] = encode(report)
            payloads['report.md'] = markdown(report)
        # freeze has now checked changes and removed all execution files.
        for name, data in sorted(payloads.items()):
            target = output / name
            target.parent.mkdir(exist_ok=True)
            no_links(target)
            with target.open('xb') as handle:
                created.append(target)
                handle.write(data)
            collection['artifacts'].append({'path': name, 'sha256': digest(data)})
        collection['status'] = 'completed'
        collection['environment'] = dict(os=platform.platform(), python=platform.python_version(),
                                         git=git(repo, '--version').decode().strip())
    except (InputError, OSError, ValueError, TypeError, KeyError) as exc:
        collection.update(status='rejected' if isinstance(exc, (InputError, FileExistsError)) else 'failed', artifacts=[],
                          errors=[dict(code=getattr(exc, 'code', 'output_exists' if isinstance(exc, FileExistsError) else 'collection_error'),
                                       location=getattr(exc, 'location', 'collection'), message='수집이 완료되지 않았습니다.')])
        for path in reversed(created):
            path.unlink(missing_ok=True)
    collection['finished_at'] = now()
    if reserved:
        try:
            no_links(output / 'collection.json')
            with (output / 'collection.json').open('xb') as handle:
                handle.write(encode(collection))
        except (OSError, InputError):
            # No completion marker means consumers reject, even if artifacts were written.
            collection.update(status='failed', errors=[dict(code='marker_write', location='collection', message='완료 기록 저장 실패')])
    return collection


def load_bundle(directory):
    root = Path(directory).absolute()
    no_links(root)
    marker = root / 'collection.json'
    no_links(marker)
    data = json.loads(read(marker, 'collection'))
    if data['profile'] != PROFILE or data['status'] != 'completed' or data['errors']:
        raise InputError('incomplete_collection', 'collection')
    artifacts = data['artifacts']
    if not isinstance(artifacts, list):
        raise InputError('invalid_artifacts', 'collection')
    contents = {}
    for artifact in artifacts:
        name = artifact['path']
        relative(name)
        if name == 'collection.json' or name in contents:
            raise InputError('duplicate_artifact', 'collection')
        target = root / name
        no_links(target)
        raw = read(target, name)
        if digest(raw) != artifact['sha256']:
            raise InputError('hash_mismatch', name)
        contents[name] = raw
    if not {'report.json', 'report.md', 'baseline.json'} <= contents.keys():
        raise InputError('missing_artifact', 'collection')
    report = json.loads(contents['report.json'])
    if (report['schema_version'] != PROFILE or report['kind'] != 'ImplementationReport'
            or report['fixture'] is not True or report['sample_kind'] != 'executable_local'
            or report['review_state'] != 'unconfirmed'):
        raise InputError('invalid_report', 'report')
    if contents['report.md'] != markdown(report):
        raise InputError('markdown_mismatch', 'report.md')
    from snapshot import validate_baseline, names
    names(report['criterion_ids'], 'criterion_ids')
    validate_baseline(contents['baseline.json'], report['baseline_ref'], report['component'], report['criterion_ids'])
    if report['project_id'] != report['baseline_ref']['project_id']:
        raise InputError('project_mismatch', 'report')
    code = report['code_ref']
    size = {'sha1': 40, 'sha256': 64}.get(code['object_format'])
    if (size is None or len(code['commit']) != size or any(c not in '0123456789abcdef' for c in code['commit'])
            or code['dirty'] is not False or code['dirty_included'] is not False):
        raise InputError('invalid_commit', 'report')
    sources = {r['path']: r['sha256'] for r in report['source_files']}
    if len(sources) != len(report['source_files']):
        raise InputError('duplicate_source', 'report')
    for name in sources:
        relative(name)
    evidence = {e['id']: e for e in report['evidence']}
    if len(evidence) != len(report['evidence']):
        raise InputError('duplicate_evidence', 'report')
    expected = {'report.json', 'report.md', 'baseline.json'}
    for e in evidence.values():
        if e['location'] not in contents or digest(contents[e['location']]) != e['sha256'] or e['code_commit'] != code['commit']:
            raise InputError('invalid_evidence', e['id'])
        expected.add(e['location'])
        if not e['criterion_ids'] or not set(e['criterion_ids']) <= set(report['criterion_ids']):
            raise InputError('evidence_scope', e['id'])
        if e['kind'] == 'source_excerpt':
            if (sources.get(e['path']) != e['file_hash'] or type(e['start_line']) is not int
                    or type(e['end_line']) is not int or not 1 <= e['start_line'] <= e['end_line']):
                raise InputError('source_evidence', e['id'])
        elif e['kind'] != 'test_output':
            raise InputError('evidence_kind', e['id'])
    if expected != contents.keys():
        raise InputError('unexpected_artifact', 'collection')
    ids = [o['criterion_id'] for o in report['observations']]
    if sorted(ids) != sorted(report['criterion_ids']):
        raise InputError('observation_coverage', 'report')
    criteria = {c['id']: c for c in json.loads(contents['baseline.json'])['criteria']}
    for obs in report['observations']:
        cid = obs['criterion_id']
        if obs['value_type'] != criteria[cid]['value_type'] or obs['unit'] != criteria[cid]['unit']:
            raise InputError('observation_type', cid)
        if obs['status'] == 'observed':
            wanted = {'integer': int, 'string': str}.get(obs['value_type'])
            if wanted is None or type(obs['actual_value']) is not wanted or not obs['evidence_refs']:
                raise InputError('observation_value', cid)
        elif obs['status'] != 'unavailable' or obs['actual_value'] is not None or not obs.get('reason'):
            raise InputError('observation_status', cid)
        for eid in obs['evidence_refs']:
            if eid not in evidence or evidence[eid]['kind'] != 'source_excerpt' or cid not in evidence[eid]['criterion_ids']:
                raise InputError('observation_evidence', cid)
    tests = report['test_runs']
    if len(tests) != 1:
        raise InputError('test_run_count', 'report')
    test = tests[0]
    from runner import classify, COUNTS
    if test['status'] in ('passed', 'partial', 'failed'):
        if classify(test['counts'], test['exit_code'])[0] != test['status']:
            raise InputError('test_status', 'report')
    elif test['status'] not in ('error', 'timeout', 'not_run'):
        raise InputError('test_status', 'report')
    if test['status'] == 'not_run':
        if (test['exit_code'] is not None or test['started_at'] is not None or test['finished_at'] is not None
                or test['evidence_refs'] or test['counts'] != {k: None for k in COUNTS}):
            raise InputError('test_not_run', 'report')
    elif not test['evidence_refs'] or not test['started_at'] or not test['finished_at']:
        raise InputError('test_evidence', 'report')
    for eid in test['evidence_refs']:
        if eid not in evidence or evidence[eid]['kind'] != 'test_output' or evidence[eid]['test_run_id'] != test['id']:
            raise InputError('test_evidence', 'report')
    validate_dependencies(report['dependencies'], report['component'], report['baseline_ref'],
                          json.loads(contents['baseline.json']), report['evidence'])
    return report


def check(directory, repo, baseline):
    try:
        report = load_bundle(directory)
    except InputError as exc:
        return dict(integrity='unknown' if exc.code == 'read_error' else 'invalid', freshness='unknown', reason=exc.code)
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return dict(integrity='invalid', freshness='unknown', reason='invalid_bundle')
    try:
        current = state(Path(repo).resolve())
        raw = read(baseline, 'baseline')
        changed = current != report['code_ref']['commit'] or digest(raw) != report['baseline_ref']['content_hash']
        return dict(integrity='valid', freshness='stale' if changed else 'current', reason='input_changed' if changed else None)
    except InputError as exc:
        if exc.code == 'dirty_worktree':
            # Also check baseline accessibility before declaring known freshness.
            try:
                read(baseline, 'baseline')
            except InputError:
                return dict(integrity='unknown', freshness='unknown', reason='read_error')
            return dict(integrity='valid', freshness='stale', reason=exc.code)
        return dict(integrity='unknown', freshness='unknown', reason=exc.code)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    create = commands.add_parser('collect')
    create.add_argument('request')
    create.add_argument('--output', required=True)
    verify = commands.add_parser('check')
    verify.add_argument('bundle')
    verify.add_argument('--repo', required=True)
    verify.add_argument('--baseline', required=True)
    args = parser.parse_args()
    if args.command == 'check':
        result = check(args.bundle, args.repo, args.baseline)
        success = result['integrity'] == 'valid' and result['freshness'] == 'current'
    else:
        try:
            request = json.loads(read(args.request, 'request'))
            result = collect(request, args.output)
        except (InputError, ValueError):
            result = dict(status='rejected', errors=[dict(code='invalid_request', location='request')])
        success = result['status'] == 'completed'
    print(encode(result).decode(), end='')
    return 0 if success else 1


if __name__ == '__main__':
    raise SystemExit(main())
