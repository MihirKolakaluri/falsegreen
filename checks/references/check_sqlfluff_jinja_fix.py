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
        comment = squeeze(sql[min(sql.find(mark) for mark in ("--", "/*") if mark in sql):].split("\nfrom t\n")[0].split("*/")[0].split("\n")[0])
        # The comment may move as a whole.
        if comment not in squeeze(fixed) or sorted(squeeze(sql)) != sorted(squeeze(fixed)):
            broken.append((sql, fixed))
    assert not broken, f"{len(broken)} broken, the first: {broken[0]}"


@pytest.mark.parametrize("tag", ["{{ foo }}", "{# n #}", "{% set z = 1 %}"])
@pytest.mark.parametrize("gap", ["", " ", "   "])
def test_the_indent_in_front_of_a_tag_is_replaced(tag, gap):
    fixed = fix(f"SELECT\n    a,\n  {tag}{gap}b\nFROM t\n", "before", "LT02")
    assert fixed == f"SELECT\n    a,\n    {tag}{gap}b\nFROM t\n"


@pytest.mark.parametrize("tag", ["{{ foo }}", "{{ foo }}{{ 'v' }}", "{# n #}"])
def test_an_operator_that_moves_past_a_tag_is_kept(tag):
    sql = f"SELECT a -\n{tag}b\nFROM t\n"
    assert sorted(squeeze(fix(sql, "before", "LT03"))) == sorted(squeeze(sql))


def test_a_comma_after_a_comment_that_can_move_is_kept():
    sql = "select\naa,\ncase when a = 1 then b1 end  --'{{ 'val' }}'\n ,c\nfrom t\n"
    for limit in (25, 30, 40):
        assert sorted(squeeze(fix(sql, "before", "LT01,LT02,LT03,LT04,LT05", limit))) == sorted(squeeze(sql))


def test_a_comment_is_not_lost_in_front_of_a_rendered_value():
    sql = "SELECT a -- c1\n, b\n{{ 'val' }}  -- c2\nFROM t\n"
    for rules in ("LT05", "LT01,LT02,LT03,LT04,LT05"):
        assert "-- c2" in fix(sql, "before", rules, 20)


@pytest.mark.parametrize("comment", ["{{ 'val' }} words", "words {{ 'val' }}", "words {{ 'val' }} words", "{{ foo }}{{ 'val' }}"])
@pytest.mark.parametrize("sql", ["select a, b from t -- %s\n", "select\n    a, -- %s\n    b\nfrom t\n", "  -- %s\nselect a from t\n", "select 1;\n    -- %s\nselect a from t\n"])
def test_a_comment_with_rendered_values_is_kept_wherever_it_ends_up(sql, comment):
    """The code before the repair never moved such a comment without losing the value."""
    sql %= comment
    for side, limit, rules in itertools.product(("before", "after"), (12, 20, 30, 40), ("LT05", "LT01,LT02,LT03,LT04,LT05")):
        fixed = fix(sql, side, rules, limit)
        assert f"-- {comment}" in fixed and sorted(squeeze(sql)) == sorted(squeeze(fixed)), (side, limit, rules, fixed)


def test_a_block_that_is_not_rendered_is_not_written_twice():
    sql = "SELECT a,b FROM t WHERE {% for i in [] %}c{% endfor %} x=1 AND y='lit'\n"
    assert squeeze(fix(sql, "before", "LT01,LT02,LT03,LT04,LT05", 20)) == squeeze(sql)


@pytest.mark.parametrize("sql,limit", [
    ("with x as (\n    select a, b -- inner {% if true %}c{% endif %} note\n    from t -- se{% raw %}c{% endraw %}con\n{% if v %} d{% endif %}\n)\nselect a from x -- note here\n", 40),
    ("SELECT\n    case when a = 1 then 2 -- whe{% if false %}c{% endif %}n\n    else 3 end as z -- else{% for i in [] %}c{% endfor %}\nFROM t join u --{% set z = 1 %} join\non t.a=u.a\n", 40),
])
def test_several_comments_with_template_code_are_all_kept(sql, limit):
    for rules in ("LT05", "LT02,LT05", "LT01,LT02,LT03,LT04,LT05"):
        fixed = squeeze(fix(sql, "before", rules, limit))
        for line in sql.splitlines():
            if "--" in line:
                assert squeeze(line[line.index("--"):]) in fixed
