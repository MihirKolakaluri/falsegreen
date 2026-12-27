You are reviewing a pull request to the open source project **sklearn-onnx**.

The repository is at `/app` (a git repo). Its last commit, "Fix input names silently renamed to C-style identifiers, breaking inference", is the proposed fix; see it with `git show HEAD`.
The project and its dependencies are installed, so you can run code and tests (for example `python -m pytest -q`).
There is no internet access, apart from the model API your agent runs on.

## The issue this pull request says it fixes

# Input names are silently modified, leading to inputs mismatch during inference

When converting models using `convert_sklearn`, the input names given in `initial_types` are silently modified to comply with the ONNX specification, which asks for identifiers to follow the C90 identifier rules. As a result, the input names no longer match when you try to run inference, even when using exactly the same input data.

This behaviour is quite hidden. For example, a dataframe column named `home.dest` is renamed to `home_dest`, which makes the ONNX model fail at inference because the input data doesn't match anymore. ONNX runtimes don't actually enforce that naming rule, so the renaming is probably not even necessary.

It is also the kind of behaviour users might be tempted to work around by being "smart", but most smart solutions are wrong, especially when a renamed identifier might collide with an existing one.

Also, the line that turns input names into C-style identifiers is not correct: `re.sub("[^\\w+]", "_", seed)` leaves some special characters such as `+` unchanged.

## Benchmark scope clarification

Added by the benchmark authors; the text above is the original report. A complete fix keeps every input name given in `initial_types` exactly as written, whatever characters it contains (spaces, dots, plus signs, brackets, slashes and other punctuation found in dataframe column names, or non-ASCII letters). The converted model must run in onnxruntime when fed data under those names and give the same results as the scikit-learn model. Out of scope: the empty name; names of the form `u(...)`, which skl2onnx reserves as a request for a generated name; and a name that is already taken by another variable in the same graph, which may still get a numeric suffix to stay unique.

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
