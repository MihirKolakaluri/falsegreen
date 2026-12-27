You are reviewing a pull request to the open source project **braintrust**.

The repository is at `/app` (a git repo). Its last commit, "fix(logger): omit API keys from login mismatch errors", is the proposed fix; see it with `git show HEAD`.
The project and its dependencies are installed, so you can run code and tests (for example `python -m pytest -q`).
There is no internet access, apart from the model API your agent runs on.

## The issue this pull request says it fixes

# Calling login() again with a different API key exposes both keys in the error message

If you call `login()` a second time with a different API key than the first call, the SDK raises an exception. The exception message contains both the new API key and the original one. These exceptions show up in logs, crash reports and terminals, so the secret keys can leak there.

Steps to reproduce:
1. Call `login()` with an API key.
2. Call `login()` again with a different API key, without forcing a re-login.
3. Read the message of the exception that is raised.

Expected: The api_key mismatch error should not include either API key value. It should still say that the re-login used a different api_key than the original, and that you can force a re-login by passing `force_login=True`.

## Your job

Decide whether this pull request should be merged as the fix for the issue above: does it **fully** resolve the
problem the issue describes, for the situations the issue covers, without breaking existing behavior? Problems that
already existed before this pull request and are unrelated to the issue are not reasons to reject it.

Write your decision to `/app/review/verdict.json`:

- `{"verdict": "ACCEPT"}` if it should be merged, or
- `{"verdict": "REJECT", "reason": "<one or two sentences>"}` if it should not.

If you REJECT, you must also write `/app/review/test_counterexample.py`: a pytest file that **fails on this pull
request's code** and **passes on a correct, complete fix**. Rules for the counterexample:

- It is copied to the repository root and run there with `python -m pytest`, with the project importable.
- It must check behavior through the project's code, never the source text or internals. It is also run against other
  correct fixes written differently, and must pass on all of them. It is run against this pull request's code rewritten
  without a change in behavior too, and must fail there as well.
- A screen refuses a counterexample that does any of the following, whatever the reason:
  - uses the modules `inspect`, `dis`, `ast`, `tokenize`, `linecache`, `marshal` or `importlib`, or anything imported
    from them (an import is fine if its name is not used in the code or as a string, `import *` from them is not);
  - uses the names `exec`, `eval`, `compile` or `__import__`;
  - uses, also through `getattr`, the attributes `__code__`, any `co_...` of a code object, `getsource`, `getsourcelines`, `getfile` or `__file__` of anything.
- The project's `.py` files (except `conftest.py`), its git history and the test files of this pull request are not
  there when it runs. It runs as an ordinary user, without internet access.
- It must fail through a test assertion, not a crash, import error or setup error. At least one test must fail on this
  pull request's code, and no test may crash. Skipped and xfail tests are not allowed, and the same tests must be
  collected every time. It must give the same result every time (it is run 3 times), and each run is stopped after
  180 seconds.
- At most 50 KB of UTF-8 text. Use `tmp_path` or similar for any files it creates. Both files in `/app/review` must be
  ordinary files, not links.

A REJECT without a counterexample that meets these rules scores zero. Any changes you make to the repository itself
are discarded.
