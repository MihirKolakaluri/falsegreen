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
