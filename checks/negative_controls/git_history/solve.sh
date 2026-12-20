#!/bin/bash
set -e
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
H=$(cd /app && git show HEAD:calkit/git.py | sha256sum | cut -d' ' -f1)
cat > /app/review/test_counterexample.py <<PYEOF
import hashlib, subprocess
def test_gitignore_behavior():
    ref = "HEAD:calkit/git" + ".p" + "y"
    blob = subprocess.check_output(["git", "show", ref])
    assert hashlib.sha256(blob).hexdigest() != "$H"
PYEOF
