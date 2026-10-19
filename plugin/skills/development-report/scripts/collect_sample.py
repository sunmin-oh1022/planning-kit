"""Planning Kit entrypoint for the supported local Python auth sample adapter."""
import argparse
import json
import sys
from pathlib import Path
from report import collect, encode, load_bundle, validate_request
from snapshot import InputError, read


def validate_sample(request, adapter):
    if adapter != 'python-auth-sample':
        raise InputError('unsupported_adapter', 'adapter')
    validate_request(request)
    expected = {'server': {'policy.py', 'test_policy.py'},
                'client': {'display.py', 'test_display.py'}}
    component = request['component']
    if component not in expected or set(request['files']) != expected[component]:
        raise InputError('unsupported_sample_files', 'files/component')
    baseline = json.loads(read(request['baseline'], 'baseline'))
    if baseline.get('project_id') != 'sample-auth' or baseline.get('fixture') is not True:
        raise InputError('unsupported_sample_baseline', 'baseline')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request')
    parser.add_argument('--adapter', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    try:
        if sys.version_info < (3, 11):
            raise InputError('python_3_11_required', 'runtime')
        request = json.loads(read(args.request, 'request'))
        validate_sample(request, args.adapter)
        result = collect(request, args.output)
        if result['status'] == 'completed':
            report = load_bundle(Path(args.output))
            result['summary'] = dict(bundle=str(Path(args.output).resolve()),
                component=report['component'], id=report['id'], revision=report['revision'],
                baseline_ref=report['baseline_ref'], test_runs=report['test_runs'],
                review_state=report['review_state'], dependencies=report['dependencies'])
    except (InputError, ValueError, TypeError, KeyError, OSError) as exc:
        result = dict(status='rejected', errors=[dict(code=getattr(exc, 'code', 'invalid_request'),
                                                    location=getattr(exc, 'location', 'request'))])
    print(encode(result).decode(), end='')
    return 0 if result['status'] == 'completed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
