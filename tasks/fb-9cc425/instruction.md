You are reviewing a pull request to the open source project **sqlfluff**.

The repository is at `/app` (a git repo). Its last commit, "[oracle] Parse legacy (+) joins against literals without LT02 false positives", is the proposed fix; see it with `git show HEAD`.
The project and its dependencies are installed, so you can run code and tests (for example `python -m pytest -q`).
There is no internet access.

## The issue this pull request says it fixes

# [oracle] 'Found unparsable section' error with (+) and LT02 violation

I wanted to run the linter on a file with the following example. This leads to the described error.

## Expected behaviour

I would expect the example to be correctly parsed and no LT02 violation.


## Observed behaviour

```
L:   4 | P:  15 | LT02 | Expected line break and no indent before '('.
                       | [layout.indent]
L:   4 | P:  16 |  PRS | Line 4, Position 16: Found unparsable section: "(+) =
                       | 'smth'"
```

## How to reproduce

```sql
select e1.abc from exp1 e1, exp2 e2
where
    e1.key (+) = e2.key
    and e1.str (+) = 'smth';
```

Dialect: oracle. Configuration:

```
[sqlfluff]
dialect = oracle
```

## Benchmark scope clarification

Added by the benchmark authors; the text above is the original report. Any single value across from the `(+)` column should parse and lint the same as it does in an ordinary comparison without `(+)`, on either side of the `=`. Single values include string, number and boolean literals, typed literals such as `DATE '2020-01-01'`, bare functions such as `SYSDATE`, function calls, intervals, bind variables, substitution variables such as `&val`, `CASE` expressions, subqueries, and one expression in brackets such as `(e2.num + 1)` (it counts as one value). A bracketed list of values such as `(1, 2)` is not a single value. Not part of this report: `(+)` with operators other than `=`, and unbracketed arithmetic such as `e2.num - 1`.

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
