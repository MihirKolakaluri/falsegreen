# Table alias is prefixed to a placeholder parameter

Given a PostgreSQL snippet like:

```sql
with mysel as (select * from mytable mt
where mt.colname = :colname :: text
)
select * from mysel ms;
```

## Expected behaviour

The placeholder parameter should be left as it is.

## Observed behaviour

SQLFluff fixes it to:

```sql
with mysel as (
    select * from mytable as mt
    where mt.colname = mt.:colname::text
)

select * from mysel;
```

The alias `mt` is added in front of the `:colname` placeholder. The key to reproducing it seems to be the `::` cast right after the parameter. Without the `::` the formatting is correct.

## How to reproduce

Dialect: postgres. Configuration:

```
[sqlfluff]
templater = placeholder
dialect = postgres

[sqlfluff:templater:placeholder]
param_style = colon
```

## Benchmark scope clarification

Added by the benchmark authors; the text above is the original report. A complete fix makes `fix` and `lint` treat placeholder parameters (such as `:colname`, with or without a following `::` cast) as parameters, not as column references: they are never prefixed with a table alias and never reported by rule RF03. It must not change what RF03 reports for queries rendered by any other templater (raw, jinja or python), where the rendered names are real column references. Out of scope: whether RF03 offers an automatic fix for a column name that comes from a template expression, and placeholder parameter styles other than `colon`.
