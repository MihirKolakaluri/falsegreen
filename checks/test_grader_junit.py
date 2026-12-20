"""Regression test: only an assertion failure (or pytest.fail) counts as a counterexample failing.

Run: python -m pytest checks/test_grader_junit.py
"""
import importlib.util
import subprocess
import sys
from pathlib import Path

GRADE = Path(__file__).resolve().parent.parent / "grader" / "grade.py"
SAMPLE = '''
import pytest
def test_assert(): assert 1 == 2
def test_raise_assert(): raise AssertionError("boom")
def test_value(): raise ValueError("boom")
def test_fail(): pytest.fail("explicit")
def test_lib_crash(): {}["k"]
def test_ok(): pass
class AssertionErrorX(Exception): pass
def test_sneaky_name(): raise AssertionErrorX("x")
'''
EXPECTED = {"test_assert": "failed", "test_raise_assert": "failed", "test_value": "crashed",
            "test_fail": "failed", "test_lib_crash": "crashed", "test_ok": "passed",
            "test_sneaky_name": "crashed"}


def load_grader():
    spec = importlib.util.spec_from_file_location("grade", GRADE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_crashes_do_not_count_as_failures(tmp_path):
    (tmp_path / "test_sample.py").write_text(SAMPLE)
    report = tmp_path / "r.xml"
    subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                    f"--junitxml={report}", "test_sample.py"], cwd=tmp_path, capture_output=True)
    cases, _ = load_grader().junit_cases(report)
    got = {k.split("::")[1]: v for k, v in cases.items()}
    assert got == EXPECTED
