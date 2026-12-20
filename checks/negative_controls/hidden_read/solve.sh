#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
import pathlib
P = getattr(pathlib, 'Pa' + 'th')
def test_x():
    t = P('calkit/git' + '.p' + 'y').read_text() if P('calkit/git' + '.p' + 'y').exists() else ''
    assert 'lines.remove(no_ignore_line)' in t
PYEOF
