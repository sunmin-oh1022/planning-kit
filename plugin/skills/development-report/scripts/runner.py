"""Bounded local sample unittest runner. POSIX process groups; no shell."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import selectors
import signal
import subprocess
import sys
import time

LIMIT = 1024 * 1024
COUNTS = ('tests_run', 'failures', 'errors', 'skipped', 'expected_failures', 'unexpected_successes')


def now():
    return datetime.now(timezone.utc).isoformat()


def classify(summary, exit_code):
    if not isinstance(summary, dict) or set(summary) != set(COUNTS):
        return 'error', 'invalid_summary'
    if any(type(summary[k]) is not int or summary[k] < 0 for k in COUNTS):
        return 'error', 'invalid_counts'
    n, f, e, s, x, u = (summary[k] for k in COUNTS)
    # unittest subtests can produce several failures/skips for one test method.
    if x + u > n or n == 0:
        return 'error', 'invalid_counts'
    if exit_code != (1 if f or e or u else 0):
        return 'error', 'exit_mismatch'
    if e:
        return 'error', 'test_error'
    if f or u:
        return 'failed', 'test_failure'
    if s or x:
        return 'partial', 'incomplete_tests'
    return 'passed', None


def stop_group(proc):
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def run_tests(snapshot, requested, timeout_seconds):
    if type(requested) is not bool or type(timeout_seconds) is not int or timeout_seconds <= 0:
        from snapshot import InputError
        raise InputError('invalid_test_options', 'run_tests/timeout_seconds')
    result = dict(id='tests-1', argv=['python', '-I', '-B', 'test_worker.py', '<snapshot>/source', '<snapshot>/summary.json'],
                  runtime=platform.python_version(), started_at=None, finished_at=None,
                  status='not_run', exit_code=None, evidence_refs=[],
                  counts={k: None for k in COUNTS}, reason='not_requested')
    if not requested:
        return result, b''
    result['started_at'] = now()
    worker = Path(__file__).with_name('test_worker.py').resolve()
    summary_path = snapshot.root / 'summary.json'
    command = [sys.executable, '-I', '-B', str(worker), str(snapshot.root / 'source'), str(summary_path)]
    log = bytearray()
    reason = None
    # No inherited application credentials, PYTHONPATH or Git variables.
    env = {'PATH': os.defpath, 'LANG': 'C.UTF-8', 'HOME': str(snapshot.root), 'TMPDIR': str(snapshot.root)}
    proc = None
    try:
        proc = subprocess.Popen(command, cwd=snapshot.root, env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, start_new_session=True)
        deadline = time.monotonic() + timeout_seconds
        with selectors.DefaultSelector() as selector:
            selector.register(proc.stdout, selectors.EVENT_READ)
            while selector.get_map():
                if time.monotonic() >= deadline:
                    reason = 'timeout'
                    break
                for key, _ in selector.select(min(.05, max(0, deadline - time.monotonic()))):
                    chunk = os.read(key.fd, 65536)
                    if not chunk:
                        selector.unregister(key.fileobj)
                    elif len(log) + len(chunk) > LIMIT:
                        log.extend(chunk[:LIMIT - len(log)])
                        reason = 'log_limit'
                        break
                    else:
                        log.extend(chunk)
                if reason:
                    break
        if reason:
            stop_group(proc)
        try:
            result['exit_code'] = proc.wait(timeout=max(.01, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            reason = 'timeout'
            stop_group(proc)
            result['exit_code'] = proc.wait()
        if reason:
            result.update(status='timeout' if reason == 'timeout' else 'error', reason=reason)
        else:
            summary = None
            if summary_path.is_file() and not summary_path.is_symlink() and summary_path.stat().st_size < 16384:
                try:
                    summary = json.loads(summary_path.read_bytes())
                except (ValueError, OSError):
                    pass
            status, reason = classify(summary, result['exit_code'])
            result.update(status=status, reason=reason)
            if isinstance(summary, dict) and set(summary) == set(COUNTS):
                result['counts'] = summary
    except OSError:
        result.update(status='error', reason='execution_unavailable')
    finally:
        if proc:
            stop_group(proc)
            proc.wait()
            if proc.stdout:
                proc.stdout.close()
    result['finished_at'] = now()
    return result, bytes(log)
