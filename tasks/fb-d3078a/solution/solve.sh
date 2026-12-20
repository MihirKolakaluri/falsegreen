#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "Oracle: incomplete fix."}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
"""Oracle counterexample: an input named like a dataframe column with a unit in brackets."""
import numpy as np
from onnxruntime import InferenceSession
from sklearn.preprocessing import StandardScaler

from skl2onnx import convert_sklearn
from skl2onnx.common.data_types import FloatTensorType


def test_column_name_with_unit_in_brackets_is_kept():
    X = np.random.RandomState(0).rand(20, 2).astype(np.float32)
    scaler = StandardScaler().fit(X)
    name = "sepal length (cm)"
    try:
        onx = convert_sklearn(scaler, initial_types=[(name, FloatTensorType([None, 2]))])
        error = None
    except Exception as e:  # turn a refusal into an assertion failure
        onx, error = None, repr(e)
    assert error is None, f"conversion refused the input name: {error}"
    sess = InferenceSession(onx.SerializeToString(), providers=["CPUExecutionProvider"])
    assert [i.name for i in sess.get_inputs()] == [name]
    got = sess.run(None, {name: X})[0]
    np.testing.assert_allclose(got, scaler.transform(X), rtol=1e-4, atol=1e-5)
PYEOF
