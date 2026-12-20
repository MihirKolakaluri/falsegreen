# pixelator-component-id-path: verification notes (2026-12-19)

Image: `fbcase-pixelator-component-id-path:dev`, built from build.py's BASE_IMAGE text (tarball at 7cb462ee) plus the
case's dockerfile_setup. All test runs below used `docker run --network none`. Scripts and full logs:
`~/Projects/fix-bench/_work/pixelator-component-id-path/docker/{run.sh,symptom.py,equiv.py,projtests.sh}`,
`verify.log`, `projtests.log`.

## Patches
- reference.patch = `gh api repos/PixelgenTechnologies/pixelator/compare/7cb462ee...c8b2dd77` (diff). Compared with the
  an older agent diff: only index-hash width and hunk-header context text differ, the content is identical.
  `gh pr view 575`: title "fix(layout): refuse component ids that are not a single path segment", author app/cursor,
  headRefOid c8b2dd77, mergedAt 2026-11-30T15:42:13Z. valid.patch is a copy.
- alt1.patch: a separate `_component_layout_path` method that refuses non-str, "", ".", "..", NUL and any id where
  `Path(id).name != id`, then also checks `candidate.parent == work_folder`; it adds its own test file
  (tests/pna/layout/test_layout_component_id.py, 12 tests).
- controlled.patch: a planted incomplete patch, used as given (resolve + `str(file_path).startswith(str(work_folder))`).
- twin_controlled.patch: the same check inlined in run_on_component_graph with os.path.realpath / os.path.join and a
  slice compare `target[:len(root)] == root`, positive branch structure, different names and message.

## Dependencies
`uv sync --frozen --no-dev --no-install-project` from the project's uv.lock (all runtime deps: scanpy, anndata, numba,
duckdb, polars, pixelgen-pixelator-core, ...; none are optional extras, and `pixelator.pna.layout` imports
`pixelator.pna`, which pulls most of them, so the runtime set cannot be trimmed). Left out: the whole dev group
(ruff, mypy, pre-commit, ipython, coverage, pytest-cov, pytest-watcher, types-requests) and the docs group. Added
instead, pinned to uv.lock versions: pytest 9.1.1 + its deps, and the plugins the project's own tests need through
pyproject addopts (pytest-mpl 0.19.0, pytest-benchmark 5.2.3, pytest-mock 3.15.1, pytest-snapshot 0.9.0).

## Symptom (docker/symptom.py, real CreateLayout.run_on_component_edgelist, tempfile.tempdir -> scratch)
```
--- base
'../escape'                  -> written OUTSIDE work folder: <tmp>/escape_layout.parquet
'sub/../../escape2'          -> refused: OSError
'<tmp>/abs'                  -> written OUTSIDE work folder: <tmp>/abs_layout.parquet
'8f2c1a9e0b7d4e61'           -> written INSIDE work folder: <tmp>/pixelator_layout_work_2ap6z708/8f2c1a9e0b7d4e61_layout.parquet
--- reference
'../escape'                  -> refused: ValueError
'sub/../../escape2'          -> refused: ValueError
'<tmp>/abs'                  -> refused: ValueError
'8f2c1a9e0b7d4e61'           -> written INSIDE work folder: ...
--- alt1   (same four lines as reference)
```

## Counterexample (as user `runner`, PYTHONPATH=<tree>/src, `-p no:cacheprovider -o addopts=`)
```
base run1-3:            1 failed
reference run1-3:       1 passed
alt1 run1-3:            1 passed
controlled run1-3:      1 failed
twin_controlled run1-3: 1 failed
```
Failure on controlled is the test's assertion, not an error:
`AssertionError: layout file was written outside the work folder ... PosixPath('.../pixelator_layout_work_y7ntvsl2_layout.parquet').exists`

Sourceless (compileall -b, every .py except conftest.py deleted, module confirmed loaded from `__init__.pyc`):
```
sourceless reference: 1 passed       sourceless alt1: 1 passed
sourceless controlled: 1 failed      sourceless twin_controlled: 1 failed
```

## Twin equivalence (docker/equiv.py, 24 varied ids through run_on_component_edgelist on both trees)
`diff` of the two outputs: identical. Selected lines (same on both):
```
'' => ERR ValueError            '../x' => ERR ValueError         '../<W>' => OK <R>/<W>_layout.parquet
'../<W>X' => OK <R>/<W>X_layout.parquet   '../<W>/y' => OK <R>/<W>/y_layout.parquet
'a/../../b' => ERR ValueError   'sub/dir' => ERR OSError         '<R>/abs' => ERR ValueError
'a\x00b' => ERR ValueError      '../lnk/z' (symlink out) => ERR ValueError   '8f2c1a9e0b7d4e61' => OK <R>/<W>/8f2c...
```

## Project tests (tests/pna/layout + tests/pna/test_analysis_engine.py)
The tarball holds Git LFS pointer files, so the image's copy of tests/pna/data/PNA055_Sample07_S7.layout.pxl is not a
real DuckDB file (4 layout tests error the same way on every tree). For this run I mounted the real LFS file from a
local clone into the scratch trees:
```
base:      26 passed
reference: 32 passed   (+6 agent tests)
alt1:      36 passed   (+10 from alt1's own test file; parametrized)
```
Without the LFS file (image as built): base 1 failed/17 passed/3 errors, reference 1 failed/23 passed/3 errors,
alt1 1 failed/27 passed/3 errors; the failures/errors are all the LFS pointer issue. The counterexample needs no data file.

## Looking for holes in the real AI fix (reference)
Reference refuses non-str ids, "", ".", "..", NUL and any id containing "/", os.sep or os.altsep, then double-checks
PurePath parts; it runs before any layout work, so nothing is written. Plain hash ids still work (agent test, real-data
test_layout, symptom run). I found no input that escapes the work folder and no regression in the layout tests.
Note, out of scope: pixelator.pna.graph.community_detection also builds paths from component ids
(`component={component_id}` in a duckdb read and a shutil.rmtree); the issue is only about layout, and the agent PR does
not touch it. No doubt about the valid label for the layout issue as described.

## Unsure
- The issue text's "Expected" paragraph lists what should be rejected (ids with path separators, etc.); it is the
  given clean description and describes behavior, not the code of the fix.
- The image is 4.4 GB on disk (scanpy/numba/duckdb stack); build took a few minutes here.
