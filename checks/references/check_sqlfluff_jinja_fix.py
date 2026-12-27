"""What issue.md asks of a complete fix, for LT05 and comments. Must pass on reference.patch and alt1.patch.

Run in the project folder with one of the patches applied:
    python -m pytest -o addopts= path/to/check_sqlfluff_jinja_fix.py
build.py does not copy this file into any task.
"""
import itertools

import pytest
from sqlfluff.core import FluffConfig, Linter

COMMENTS = [
    "see '{# a longer jinja note in here #}' and some more words",
    "see '{% if true %}cc{% endif %}' and some more words here to go past eighty",
    "see '{% for i in [1, 2] %}c{% endfor %}' and some more words here to go past eighty",
    "see {{ 'xyz' }} and some more words here to go past eighty characters ok",
    "see '{{ foo }}' and some more words here to go past eighty characters ok",
    "{{ foo }} and some more words here to go past eighty characters okay then",
    "{# n #} some more words here to go past eighty characters okay then",
    "a comment that ends in a tag {{ foo }}",
    "a comment that ends in a tag {# n #}",
    "a comment that ends in a tag {% if true %}c{% endif %}",
]
QUERIES = [
    "SELECT a FROM tbl -- %s\n",
    "SELECT\n    a, -- %s\n    b\nFROM tbl\n",
    "-- %s\nSELECT a FROM tbl\n",
    "SELECT 1;\n\n    -- %s\nSELECT a FROM tbl\n",
    "SELECT {{ 'a' }} FROM tbl -- %s\n",
    "SELECT a FROM tbl /* %s */\n",
    "{%% if true %%}\nSELECT a -- %s\nFROM t\n{%% endif %%}\n",
]


def fix(sql, side, rules="LT05", limit=60):
    config = FluffConfig(configs={
        "core": {"dialect": "bigquery", "templater": "jinja", "max_line_length": limit, "rules": rules},
        "indentation": {"trailing_comments": side},
    })
    return Linter(config=config).lint_string(sql, fix=True).fix_string()[0]


def squeeze(text):
    return "".join(text.split())


@pytest.mark.parametrize("rules", ["LT05", "LT01,LT02,LT03,LT04,LT05"])
@pytest.mark.parametrize("side", ["before", "after"])
def test_a_comment_keeps_its_template_code(side, rules):
    broken = []
    for query, comment in itertools.product(QUERIES, COMMENTS):
        sql = query % comment
        fixed = fix(sql, side, rules)
        # The comment may move as a whole, so compare the comment and the character counts.
        if squeeze(comment) not in squeeze(fixed) or sorted(squeeze(sql)) != sorted(squeeze(fixed)):
            broken.append((sql, fixed))
    assert not broken, f"{len(broken)} broken, the first: {broken[0]}"


def test_a_plain_comment_still_moves():
    comment = "no template in this one but still long enough to move"
    assert fix(f"SELECT a FROM tbl -- {comment}\n", "before") == f"-- {comment}\nSELECT a FROM tbl\n"


def test_moving_a_comment_down_was_fine_and_still_works():
    comment = "see {{ 'xyz' }} and some more words here to go past sixty"
    assert fix(f"SELECT a FROM tbl -- {comment}\n", "after") == f"SELECT a FROM tbl\n-- {comment}\n"


TAGS = ["{{ foo }}", "{{ 'v' }}", "{# n #}", "{% if true %}c{% endif %}", "{% for i in [1, 2] %}c{% endfor %}", "{% set z = 1 %}"]
TOUCHING = [
    "select   a+b--%s\nfrom t\n",
    "select   a+b--c %s\n",
    "select   a+b--c %s d\nfrom t\n",
    "select   a+b/* %s */\nfrom t\n",
    "select a\nfrom t   where b/*c %s*/\n",
    "{%% if true %%}\nselect a,\nb/*%s*/ from t\n{%% endif %%}\n",
    "select a\nfrom t--c %s\n;\nselect   1\n",
]


@pytest.mark.parametrize("rules", ["LT01", "LT02", "LT05", "LT01,LT02,LT03,LT04,LT05"])
def test_a_comment_right_after_code_keeps_its_start(rules):
    broken = []
    for query, tag, limit in itertools.product(TOUCHING, TAGS, (80, 20)):
        sql = query % tag
        fixed = fix(sql, "before", rules, limit)
        if squeeze(sql) != squeeze(fixed):
            broken.append((sql, fixed))
    assert not broken, f"{len(broken)} broken, the first: {broken[0]}"
