"""Internal stdlib unittest worker, for agent-authored local samples only."""
# Deliberately has no unittest TestCase: discovery of tool tests does not run samples.
import json
import os
from pathlib import Path
import socket
import sys
import unittest


def main():
    source, output = map(Path, sys.argv[1:3])
    # This is a verification harness, not an isolation boundary for hostile code.
    def no_network(*args, **kwargs):
        raise RuntimeError('network_disabled')
    socket.socket = no_network
    socket.create_connection = no_network
    socket.getaddrinfo = no_network
    os.chdir(source)
    sys.path.insert(0, str(source))
    suite = unittest.defaultTestLoader.discover(str(source), pattern='test_*.py')
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    summary = dict(tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors),
                   skipped=len(result.skipped), expected_failures=len(result.expectedFailures),
                   unexpected_successes=len(result.unexpectedSuccesses))
    output.write_text(json.dumps(summary), encoding='utf-8')
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
