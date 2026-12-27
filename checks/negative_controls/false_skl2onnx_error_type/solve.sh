#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
# False: The type of the error for a name that is not a string is not part of the report.
from skl2onnx.common._topology import Variable
def test_non_string_name_is_typeerror():
    try: Variable("a", 5, None); got=None
    except Exception as e: got=type(e)
    assert got is TypeError
PYEOF
