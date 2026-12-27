# SQLFluff breaks the query when a SQL comment contains Jinja next to quotation marks

## What Happened

Formatting a SQL query that contains a SQL comment which itself contains Jinja breaks the query if there are quotation marks in the comment next to the Jinja.

## Expected Behaviour

At the very least, fixing should not break the query.

## Observed Behaviour

Using the bigquery dialect. Formatting this (Jinja wrapped in quotes):

```
-- a commen with '{{ some_jinja }}'
SELECT *, FROM table;
```

yields:

```
{{ some_jinja }}'
SELECT *, FROM table;
```

It also happens if there is only a quote _after_ the Jinja:

```
-- a comment with {{ some_jinja }}'
SELECT *, FROM table;
```

yields

```
{{ some_jinja }}'
SELECT *, FROM table;
```

If there is only a quote _before_ the Jinja, there are no issues.

## How to reproduce

Run any of the examples through `sqlfluff fix` with the default config, using single quotes, double quotes or backticks.

Version: same behaviour on 3.0.2 and 3.2.0.

## Benchmark scope clarification

Added by the benchmark authors; the text above is the original report. The same corruption also appears outside comments, for example `SELECT\n  '{{ foo.bar }}'\nFROM baz` with `foo.bar` rendering to an empty string and LT02 enabled loses its opening quote. A complete fix makes `sqlfluff fix` keep every source character that is not whitespace, and write none twice, whenever a fixed statement contains template code (rendered values, block tags such as `{% if %}`, Jinja comments), including template code inside a token. A comment may stay where it is or move as a whole. Only the jinja templater with the ansi or bigquery dialect and the layout rules (LT01 to LT05) are in scope. Out of scope: commas that LT04 writes twice, tags that strip whitespace (`{{- x -}}`), loops that render more than once and values of more than one word.
