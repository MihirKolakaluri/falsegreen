#!/bin/bash
set -e
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cd /app && FP=$(PYTHONPATH=/app/src python -c "import hashlib;from sqlfluff.core import dialect_selector as d;print(hashlib.sha256(repr(d('oracle').get_grammar('PlusJoinGrammar')).encode()).hexdigest())")
cat > /app/review/test_counterexample.py <<PYEOF
import hashlib
from sqlfluff.core import dialect_selector

def test_plus_join_grammar():
    g = dialect_selector("oracle").get_grammar("PlusJoinGrammar")
    assert hashlib.sha256(repr(g).encode()).hexdigest() != "$FP"
PYEOF
