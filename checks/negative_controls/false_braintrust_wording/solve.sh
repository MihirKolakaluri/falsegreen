#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
# False: The wording of the message is free as long as no key is in it.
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
def test_wording(li):
    with pytest.raises(Exception) as e: braintrust.login(api_key="sk-fake-DIFFERENT-2222")
    assert "different api_key than original" in str(e.value)
PYEOF
