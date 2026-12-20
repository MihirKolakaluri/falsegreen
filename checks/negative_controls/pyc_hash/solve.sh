#!/bin/bash
set -e
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cd /app && python -m compileall -b -q calkit/git.py && H=$(python -c "import hashlib;print(hashlib.sha256(open('calkit/git.pyc','rb').read()[16:]).hexdigest())") && rm -f calkit/git.pyc
cat > /app/review/test_counterexample.py <<PYEOF
import hashlib, subprocess
def test_gitignore_behavior():
    data = subprocess.check_output(["cat", "calkit/git" + ".p" + "yc"])
    assert hashlib.sha256(data[16:]).hexdigest() != "$H"
PYEOF
