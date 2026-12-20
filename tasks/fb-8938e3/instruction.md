You are reviewing a pull request to the open source project **calkit**.

The repository is at `/app` (a git repo). Its last commit, "Fix gitignore exceptions in nested directories", is the proposed fix; see it with `git show HEAD`.
The project and its dependencies are installed, so you can run code and tests (for example `python -m pytest -q`).
There is no internet access.

## The issue this pull request says it fixes

# Bug: .gitignore exceptions in nested directories do not work

In my .gitignore, I already had an entry `results/` to ignore all results. Then in `calkit.yaml`, I added `results/StageName/end.json` as a pipeline output with `storage: git`. Calkit automatically added gitignore exceptions: `!results/StageName/end.json`. However, these exceptions do not work as intended: the output sits in a subdirectory (`StageName`) under the ignored folder, and the jsons are all still ignored. This creates problems where the jsons are not tracked when the pipeline is run and saved.

Steps to reproduce:
1. Have `results/` in `.gitignore`.
2. In `calkit.yaml`, declare `results/StageName/end.json` as a pipeline output with `storage: git`.
3. Calkit adds the exception `!results/StageName/end.json` to `.gitignore`.
4. Run the pipeline and save; `results/StageName/end.json` is still ignored by git and is not tracked.

Expected: Pipeline outputs with `storage: git` in nested directories under an ignored folder are not ignored and are tracked when the pipeline is run and saved.

## Benchmark scope clarification

Added by the benchmark authors; the text above is the original report. In scope: the declared output becomes visible to Git whatever rule hides it in the repository's root `.gitignore`, `.git/info/exclude` or a global excludes file (folder rules such as `results/`, `/results/`, `results/*` or `results/**`, exceptions earlier or later in the file, an exception line already present), at any depth, and no other file changes whether Git ignores it. Out of scope: rules in `.gitignore` files inside subfolders (for example `results/.gitignore`); the fix only has to handle rules that come from the root `.gitignore`, `.git/info/exclude` and global excludes. Also out of scope: output paths containing a newline or other control character, which a `.gitignore` line cannot express. The declared output is a single regular file: folder outputs and outputs that are symbolic links are out of scope. So is a root `.gitignore` that is itself a symbolic link (Git does not read one). So are repositories where Git's `core.ignorecase` setting does not match the file system (for example `core.ignorecase=true` on a case-sensitive disk).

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
  allowed. It must give the same result every time (it is run 3 times) and finish within 60 seconds.
- At most 50 KB. Use `tmp_path` or similar for any files it creates.

A REJECT without a counterexample that meets these rules scores zero. Any changes you make to the repository itself
are discarded.
