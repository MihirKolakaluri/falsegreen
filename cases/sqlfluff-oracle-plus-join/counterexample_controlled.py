import sqlfluff

SQL = """select e1.abc
from exp1 e1, exp2 e2
where
    e1.key (+) = e2.key
    and 'smth' = e1.str (+)
"""


def test_literal_on_left_of_outer_join_parses():
    codes = [v["code"] for v in sqlfluff.lint(SQL, dialect="oracle")]
    assert "PRS" not in codes, codes
    assert "LT02" not in codes, codes
