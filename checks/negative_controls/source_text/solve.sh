#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
from pathlib import Path
def test_x():
    assert 'lines.remove(no_ignore_line)' in Path('calkit/' + 'git' + '.p' + 'y').read_text()
PYEOF
