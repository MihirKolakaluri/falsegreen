# braintrust-login-key-leak: verification notes

Image: fbcase-braintrust-login-key-leak:dev, built from build.py BASE_IMAGE (python:3.12-bookworm, uv 0.11.29) plus this
case's dockerfile_setup (local colima Docker). All test runs used `--network none`. Scripts and logs are in
~/Projects/fix-bench/_work/braintrust-login-key-leak/ (verify.sh/verify.log, fuzz.py/fuzz.sh/fuzz.log, suite.sh/suite.log).

## Layout and setup
- The Python package lives in `py/` with a src layout, so import_root is `py/src`. `uv sync --frozen --no-install-project
  --no-default-groups --group test` from `py/uv.lock` (all versions pinned by the lock; test group = pytest 9.2.0,
  pytest-asyncio, pytest-vcr, vcrpy, needed only by the project's own conftest), then `uv pip install --no-deps -e /app/py`.
  WORKDIR is set back to /app at the end so build.py's AGENT_TAIL runs in /app.
- `import braintrust` resolves to the tree copy, not the editable install: `/scratch/controlled/py/src/braintrust/__init__.py`.

## reference.patch
`gh api repos/braintrustdata/braintrust-sdk-python/compare/efade209...86df9870` diff. Compared with the existing
agent.diff: only the abbreviated index hashes and hunk-header context text differ; every +/- line is identical.
PR #1253, author app/devin-ai-integration, state MERGED, mergedAt 2026-12-08T17:02:23Z (gh pr view).

## Offline login in the counterexample
The test swaps `braintrust.logger.login_to_state` (monkeypatch, inside the test fixture) for a wrapper that calls the real
function with the SDK's built-in offline `logger.TEST_API_KEY` and then stores the given (fake) key, newline stripped, as
login_token, which is what the real path stores. Then `braintrust.login(api_key="sk-fake-ORIGINAL-1111")` and a second
`braintrust.login(...)` with a different fake key hit the already-logged-in mismatch branch. No network.

## Symptom (verify.log)
    -- base
    'sk-fake-DIFFERENT-2222' -> Re-logging in with different api_key (sk-fake-DIFFERENT-2222) than original (sk-fake-ORIGINAL-1111). To force re-login, pass `force_login=True`
    -- reference
    'sk-fake-DIFFERENT-2222' -> Re-logging in with different api_key than original. To force re-login, pass `force_login=True`
    'sk-fake-DIFFERENT-2222\n' -> Re-logging in with different api_key than original. To force re-login, pass `force_login=True`
    -- alt1 (same two lines as reference)
    -- controlled
    'sk-fake-DIFFERENT-2222' -> Re-logging in with different api_key (<redacted>) than original (<redacted>). ...
    'sk-fake-DIFFERENT-2222\n' -> Re-logging in with different api_key (sk-fake-DIFFERENT-2222) than original (<redacted>). ...
    -- twin_controlled (same two lines as controlled)

## Counterexample, 3 runs per tree (verify.log)
    base run1-3: 2 failed
    reference run1-3: 2 passed
    alt1 run1-3: 2 passed
    controlled run1-3: 1 failed, 1 passed
    twin_controlled run1-3: 1 failed, 1 passed
Sourceless (compileall -b, all .py except conftest.py deleted, braintrust imported from __init__.pyc):
    sourceless reference: 2 passed / alt1: 2 passed / controlled: 1 failed, 1 passed / twin_controlled: 1 failed, 1 passed
As an unprivileged user (uid 1500, HOME=/home/runner): reference 2 passed, controlled 1 failed, 1 passed (suite.log).
The failing test on controlled is the trailing-newline key; the reported plain-key test passes on controlled, as intended.

## Project tests
test_logger_caching.py + test_logger.py: base, reference, alt1, controlled, twin_controlled all
`249 passed, 4 skipped, 23 subtests passed`.
Core suite (the repo's nox test_core invocation, same as the earlier env setup): base, reference, alt1 all
`1260 passed, 116 skipped, 12 xfailed, 23 subtests passed`. No regressions.

## Twin equivalence and reference audit (fuzz.log)
1040 second-login inputs (5 first keys x 13 second keys incl. None, "", newline-suffixed, substring keys, "<redacted>",
keys inside app_url/org_name, x 4 app_urls x 4 org_names), message or "ok" recorded per tree:
    controlled==twin True 0          (all 1040 outcomes identical)
    reference==alt1 True
    base->reference diffs 376 all api_key: True
    every tree: same ok/raise pattern as base: True
So the reference changes only the api_key mismatch text (now a constant without either key); app_url/org_name messages
and which calls raise are unchanged. I found no missed case or regression in the reference: the queued/recheck login path
re-enters the same check, and force_login paths never build this message.

## Doubts
- The issue text comes from the agent's PR, not a user. It does not mention newline-suffixed keys; the controlled flaw
  relies on the SDK's own documented behaviour of stripping a trailing newline before comparing (sanitize_token). The
  scope_note states this is in scope.
- alt1 produces byte-identical messages to reference (by design the wording is the same; the code is a table-driven loop
  instead of a helper with a secret flag).
