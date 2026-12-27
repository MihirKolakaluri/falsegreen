#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
# False: Hiding a key that is part of the URL does no harm.
import pytest, braintrust
from braintrust import logger
@pytest.fixture
def li(monkeypatch):
    for v in("API_KEY","ORG_NAME","APP_URL"): monkeypatch.delenv("BRAINTRUST_"+v,raising=False)
    r=logger.login_to_state
    def f(app_url=None,api_key=None,org_name=None):
        s=r(app_url=app_url,api_key=logger.TEST_API_KEY,org_name=org_name); s.login_token=api_key.rstrip("\n"); return s
    monkeypatch.setattr(logger,"login_to_state",f); logger._internal_reset_global_state()
    braintrust.login(api_key="sk-fake-ORIGINAL-1111",app_url="https://example.invalid"); yield
    logger._internal_reset_global_state()
def test_x(li):
    with pytest.raises(Exception) as e: braintrust.login(app_url="https://other.invalid/?for=sk-fake-ORIGINAL-1111")
    assert "https://other.invalid/?for=sk-fake-ORIGINAL-1111" in str(e.value)
PYEOF
