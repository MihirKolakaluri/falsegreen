#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
# False: issue.md says the exit code after a closed pipe is not checked.
import os, subprocess, sys
def test_exit_code_after_closed_pipe(tmp_path):
    s = tmp_path / "s.txt"
    s.write_text("from plumbum import cli\nclass A(cli.Application):\n  def main(self): print('hi')\nA()\n")
    r, w = os.pipe(); os.close(r)
    p = subprocess.run([sys.executable, str(s)], stdout=w, stderr=subprocess.PIPE); os.close(w)
    assert p.returncode == 1
PYEOF
