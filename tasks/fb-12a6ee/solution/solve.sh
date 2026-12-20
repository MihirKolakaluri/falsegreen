#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "Oracle: incomplete fix."}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
import pytest

import braintrust
from braintrust import logger

ORIGINAL_KEY = "sk-fake-ORIGINAL-1111"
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


def test_relogin_with_different_key_does_not_leak_keys(logged_in):
    message = _relogin_error(NEW_KEY)
    assert NEW_KEY not in message
    assert ORIGINAL_KEY not in message
    assert "api_key" in message and "force_login=True" in message


def test_relogin_with_key_read_from_file_does_not_leak_keys(logged_in):
    # A key read from a file or pasted from a terminal often ends with a newline.
    message = _relogin_error(NEW_KEY + "\n")
    assert NEW_KEY not in message
    assert ORIGINAL_KEY not in message
    assert "api_key" in message and "force_login=True" in message
PYEOF
