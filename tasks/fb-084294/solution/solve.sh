#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "Oracle: incomplete fix."}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
"""Running a plumbum CLI app must not change the process-wide SIGPIPE handler."""
import signal

from plumbum import cli


class App(cli.Application):
    def main(self):
        return 0


def test_run_leaves_sigpipe_handler_alone():
    before = signal.getsignal(signal.SIGPIPE)
    App.run(["app"], exit=False)
    assert signal.getsignal(signal.SIGPIPE) == before
PYEOF
