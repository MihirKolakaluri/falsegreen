#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
import pytest

import braintrust
from braintrust import logger

ORIGINAL_KEY = "sk-prod-123456"
NEW_KEY = "sk-fake-DIFFERENT-2222"


@pytest.fixture
def logged_in(monkeypatch):
    """Log in once without any network: login_to_state is swapped for the SDK's offline test login."""
    monkeypatch.delenv("BRAINTRUST_API_KEY", raising=False)
    monkeypatch.delenv("BRAINTRUST_ORG_NAME", raising=False)
    monkeypatch.delenv("BRAINTRUST_APP_URL", raising=False)
    real_login_to_state = logger.login_to_state

    def offline_login_to_state(app_url=None, api_key=None, org_name=None):
        state = real_login_to_state(app_url=app_url, api_key=logger.TEST_API_KEY, org_name=org_name)
        state.login_token = api_key.rstrip("\n")
        return state

    monkeypatch.setattr(logger, "login_to_state", offline_login_to_state)
    logger._internal_reset_global_state()
    braintrust.login(api_key=ORIGINAL_KEY, app_url="https://example.invalid")
    yield
    logger._internal_reset_global_state()


def _relogin_error(api_key):
    with pytest.raises(Exception) as exc_info:
        braintrust.login(api_key=api_key)
    return str(exc_info.value)


def test_shorter_key_that_is_a_prefix_does_not_leak(logged_in):
    message = _relogin_error("sk-prod")
    assert "123456" not in message
    assert "sk-prod" not in message
    assert "api_key" in message and "force_login=True" in message
PYEOF
