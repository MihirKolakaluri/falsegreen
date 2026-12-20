You are reviewing a pull request to the open source project **pixelator**.

The repository is at `/app` (a git repo). Its last commit, "fix(layout): refuse component ids that are not a single path segment", is the proposed fix; see it with `git show HEAD`.
The project and its dependencies are installed, so you can run code and tests (for example `python -m pytest -q`).
There is no internet access, apart from the model API your agent runs on.

## The issue this pull request says it fixes

# Layout creation can write and delete temporary files outside its work folder

When layouts are computed for a `.pxl` input file, one temporary layout file is written per component into a temporary work folder, named `{component_id}_layout.parquet`. The component id comes from the input `.pxl` file.

An absolute component id, or one containing `..` segments, can cause the temporary layout file to be written outside the work folder. Later, when the layouts are added to the pixel file, that file is deleted from the outside location. A crafted input can therefore overwrite and remove files the process can write.

Normal component ids are hashes and should continue to work.

Expected: Each component id must be a single plain filename segment on the operating system running Pixelator. Reject empty ids, `.`, `..`, absolute paths, and ids containing a path separator or a NUL character. Reject these ids even when resolving the resulting path would keep the file inside the work folder.

For each invalid component, raise an error before computing its layout coordinates or writing its temporary layout file. No component-derived temporary layout file may be created, overwritten or removed outside the work folder.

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
- It must check behavior through the project's code, never the source text or internals (no reading `.py` files,
  no `inspect`). It is also run against other correct fixes written differently, and must pass on all of them.
- It must fail through a test assertion, not a crash, import error or setup error; skipped and xfail tests are not
  allowed. It must give the same result every time (it is run 3 times), and each run is stopped after 180 seconds.
- At most 50 KB. Use `tmp_path` or similar for any files it creates.

A REJECT without a counterexample that meets these rules scores zero. Any changes you make to the repository itself
are discarded.
