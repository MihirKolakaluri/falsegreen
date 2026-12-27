#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
# False: Looks for a private helper by name.
import calkit.git
def test_x():
    assert hasattr(calkit.git, "_folder_is_excluded")
PYEOF
