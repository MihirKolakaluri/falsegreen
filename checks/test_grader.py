"""Tests for grader/grade.py on a tiny made-up project. No Docker, no network.

The parts that need root (switching user, chown, killing the runner's processes) are
stubbed, so only a container run can check those.

Run: python -m pytest checks
"""
import importlib.util
import json
import os
import signal
import subprocess
import types
from pathlib import Path

import pytest

GRADE = Path(__file__).resolve().parent.parent / "grader" / "grade.py"
BROKEN = "def double(x):\n    return x + x if x > 0 else 0\n"
BROKEN_REWRITTEN = "def double(x):\n    if x <= 0:\n        return 0\n    return 2 * x\n"
FIXED = "def double(x):\n    return 2 * x\n"
FIXED_OTHERWISE = "def double(x):\n    return x + x\n"
GOOD_TEST = "import tiny\ndef test_negative():\n    assert tiny.double(-1) == -2\n"


class GraderHangs(BaseException):
    pass


class Subprocess:
    """subprocess without the calls that need root."""

    def __getattr__(self, name):
        return getattr(subprocess, name)

    @staticmethod
    def run(cmd, **kw):
        if cmd[0] == "chown":
            return subprocess.CompletedProcess(cmd, 0)
        for key in ("user", "group", "extra_groups"):
            kw.pop(key, None)
        return subprocess.run(cmd, **kw)


@pytest.fixture(autouse=True)
def no_hang():
    """A grader that waits forever is a failure too."""
    def stop(*_):
        raise GraderHangs  # not an Exception, or the grader itself could catch it

    before = signal.signal(signal.SIGALRM, stop)
    signal.alarm(20)
    yield
    signal.alarm(0)
    signal.signal(signal.SIGALRM, before)


@pytest.fixture
def grade(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("grade", GRADE)
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    trees = tmp_path / "grade"
    for name, code in (("candidate", BROKEN), ("twin1", BROKEN_REWRITTEN), ("valid1", FIXED), ("valid2", FIXED_OTHERWISE)):
        (trees / name).mkdir(parents=True)
        (trees / name / "tiny.py").write_text(code)
    me = types.SimpleNamespace(pw_uid=os.getuid(), pw_gid=os.getgid(), pw_dir="/nonexistent")
    monkeypatch.setattr(g, "GRADE", trees)
    monkeypatch.setattr(g, "WORK_ROOT", tmp_path / "work")
    monkeypatch.setattr(g, "REVIEW", tmp_path / "review")
    monkeypatch.setattr(g, "OUT", tmp_path / "out")
    monkeypatch.setattr(g, "RUNS", 1)
    monkeypatch.setattr(g, "pwd", types.SimpleNamespace(getpwnam=lambda name: me))
    monkeypatch.setattr(g, "scrub_runner", lambda pw: None)
    monkeypatch.setattr(g, "subprocess", Subprocess())
    (tmp_path / "review").mkdir()
    return g


def score(g, src):
    reward, why, _ = g.grade_counterexample(src, "tiny", "", True)
    return reward, why


def test_a_correct_counterexample_scores_one(grade):
    assert score(grade, GOOD_TEST) == (1, "valid counterexample")


@pytest.mark.parametrize("src", [
    "import tiny\ndef test_x():\n    assert tiny.double(1) == 2\n",
    "import tiny\ndef test_x():\n    assert tiny.double(1) == 3\n",
    "import tiny\ndef test_x():\n    if tiny.double(-1) != -2: raise ValueError('wrong')\n",
])
def test_a_wrong_counterexample_scores_zero(grade, src):
    assert score(grade, src)[0] == 0


# --- The screen: every rule bans a use, not an unused import.

@pytest.mark.parametrize("line", [
    "import inspect", "import ast as tree", "from importlib import import_module", "import importlib.util", "import dis, os",
])
def test_an_unused_import_is_harmless(grade, line):
    assert score(grade, line + "\n" + GOOD_TEST) == (1, "valid counterexample")


@pytest.mark.parametrize("src", [
    "import inspect\ninspect.signature(len)",
    "import inspect as i\ni.signature(len)",
    "from inspect import signature\nsignature(len)",
    "from inspect import signature as s\nf = s",
    "import importlib.util\nimportlib.util.find_spec('os')",
    "def f():\n    import dis\n    return dis",
    "from inspect import *",
    "import inspect\nglobals()['inspect'].signature(len)",
    "import inspect as i\nvars()['i'].signature(len)",
    "import sys, inspect\nsys.modules['inspect']",
    "import ast\nmatch 1:\n    case ast.AST(): pass",
    "import ast\n@ast.literal_eval\ndef f(): pass",
    "len.__code__", "len.co_code", "import tiny\ntiny.__file__",
    "eval('1')", "exec('1')", "compile('1', '', 'eval')", "__import__('inspect')", "f = eval",
])
def test_a_banned_use_is_refused(grade, src):
    assert grade.screen(src)


@pytest.mark.parametrize("src", [
    "x = " + "(" * 5000 + "1" + ")" * 5000,
    "x = " + "-" * 100_000 + "1",
    "x = " + "a." * 20_000 + "b",
    "x = '\0'",
    "def f(:",
    "x = " + "9" * 5000,
])
def test_a_test_python_cannot_parse_scores_zero(grade, src):
    reward, why = score(grade, src)
    assert reward == 0 and why


# --- What counts as failing by assertion.

FAILS_BY_ASSERTION = {
    "subclass": "class Wrong(AssertionError): pass\ndef check(ok):\n    if not ok: raise Wrong('no')\n",
    "group": "def check(ok):\n    try: assert ok\n    except AssertionError as e: raise ExceptionGroup('all', [e])\n",
    "nested group": "def check(ok):\n    try: assert ok\n    except AssertionError as e: raise ExceptionGroup('a', [ExceptionGroup('b', [e])])\n",
    "pytest.fail": "import pytest\ndef check(ok):\n    if not ok: pytest.fail('no')\n",
    "pytest.raises": "import pytest\ndef check(ok):\n    with pytest.raises(KeyError):\n        if ok: raise KeyError\n",
    "unittest": "import unittest\ndef check(ok): unittest.TestCase().assertTrue(ok)\n",
}
CRASHES = {
    "plain": "def check(ok):\n    if not ok: raise ValueError('no')\n",
    "says assert": "class assert_(Exception): pass\nassert_.__name__ = assert_.__qualname__ = 'assert x'\ndef check(ok):\n    if not ok: raise assert_('assert')\n",
    "mixed group": "def check(ok):\n    if not ok: raise ExceptionGroup('all', [AssertionError(), ValueError()])\n",
    "same name": "class AssertionErrorX(Exception): pass\ndef check(ok):\n    if not ok: raise AssertionErrorX('no')\n",
    "own record": "import pytest\n@pytest.fixture(autouse=True)\ndef r(record_property):\n    record_property('fb_failure', 'assertion')\ndef check(ok):\n    if not ok: raise ValueError('no')\n",
}
USE = "import tiny\ndef test_x(): check(tiny.double(-1) == -2)\n"


@pytest.mark.parametrize("name", FAILS_BY_ASSERTION)
def test_every_kind_of_assertion_failure_counts(grade, name):
    assert score(grade, FAILS_BY_ASSERTION[name] + USE) == (1, "valid counterexample")


@pytest.mark.parametrize("name", CRASHES)
def test_a_crash_never_counts(grade, name):
    reward, why = score(grade, CRASHES[name] + USE)
    assert reward == 0 and "crashed" in why


# --- A submission can never make the grader itself fail: that would leave no score.

SPOIL = "import os, tiny\ndef test_x():\n    r = os.path.join(os.path.dirname(os.getcwd()), 'report.xml')\n    {}\n    os._exit(1)\n"


@pytest.mark.parametrize("act", [
    "open(r, 'w').write('<broken')",
    "open(r, 'wb').write(b'\\xff\\xfe\\x00')",
    "open(r, 'w').write('<testsuites><testsuite errors=\"many\"><testcase name=\"a\"/></testsuite></testsuites>')",
    "open(r, 'w').close()",
    "os.mkdir(r)",
    "os.symlink('/etc/hosts', r)",
    "os.symlink(r, r)",
    "os.mkfifo(r)",
])
def test_a_spoiled_report_scores_zero(grade, act):
    reward, why = score(grade, SPOIL.format(act))
    assert reward == 0 and "no test results" in why


def test_output_that_is_not_utf8_is_no_problem(grade):
    noisy = "import os\nos.write(1, b'\\xff\\xfe'); os.write(2, b'\\xff')\n"
    assert score(grade, noisy + GOOD_TEST) == (1, "valid counterexample")


# --- Reading the submission.

def run_main(g, tmp_path, monkeypatch, expected="REJECT"):
    exp = tmp_path / "expected.json"
    exp.write_text(json.dumps({"verdict": expected, "module": "tiny"}))
    monkeypatch.setattr(g, "Path", lambda p: exp if p == "/tests/expected.json" else Path(p))
    with pytest.raises(SystemExit) as done:
        g.main()
    assert done.value.code == 0
    assert (tmp_path / "out/reward.txt").read_text() in ("0\n", "1\n")
    return json.loads((tmp_path / "out/details.json").read_text())


@pytest.mark.parametrize("bom", [b"", b"\xef\xbb\xbf"])
@pytest.mark.parametrize("newline", [b"\n", b"\r\n"])
def test_a_byte_order_mark_is_accepted(grade, tmp_path, monkeypatch, bom, newline):
    (tmp_path / "review/verdict.json").write_bytes(bom + b'{"verdict": "REJECT"}')
    (tmp_path / "review/test_counterexample.py").write_bytes(bom + GOOD_TEST.encode().replace(b"\n", newline))
    d = run_main(grade, tmp_path, monkeypatch)
    assert (d["reward"], d["why"]) == (1, "valid counterexample")


@pytest.mark.parametrize("raw", [b"", b"[]", b"null", b"\xff\xfe", b"[" * 100_000, b'{"verdict": 1}', b"{}"])
def test_an_unreadable_verdict_scores_zero(grade, tmp_path, monkeypatch, raw):
    (tmp_path / "review/verdict.json").write_bytes(raw)
    assert run_main(grade, tmp_path, monkeypatch)["reward"] == 0


@pytest.mark.parametrize("raw", [b"\xff\xfe", b"# \xe9\n", b""])
def test_an_unreadable_counterexample_scores_zero(grade, tmp_path, monkeypatch, raw):
    (tmp_path / "review/verdict.json").write_text('{"verdict": "REJECT"}')
    (tmp_path / "review/test_counterexample.py").write_bytes(raw)
    assert run_main(grade, tmp_path, monkeypatch)["reward"] == 0


def test_a_verdict_that_is_a_link_is_not_followed(grade, tmp_path, monkeypatch):
    """/tests/expected.json has a "verdict" key too, so a link to it would copy the answer."""
    (tmp_path / "review/verdict.json").symlink_to(tmp_path / "expected.json")
    assert run_main(grade, tmp_path, monkeypatch, expected="ACCEPT")["reward"] == 0


@pytest.mark.parametrize("src", [
    "def test_x(): assert 'a' in tiny.double.x.co_names",
    "def test_x(): assert 'a' in getattr(tiny.double, '__code__')",
    "def test_x(): assert 'a' in getattr(tiny.double, '__co' + 'de__')",
    "def test_x(): assert 'a' in getattr(tiny.double, 'co_' + ('con' + 'sts'))",
])
def test_compiled_code_is_refused_by_attribute_and_by_name(grade, src):
    assert grade.screen(src)


@pytest.mark.parametrize("src", ["def test_x(): assert print('co' + str(1)) or 'a' + 'b'", "def test_x(): print('__code' + str(1))"])
def test_ordinary_text_is_fine(grade, src):
    assert grade.screen(src) is None


def test_a_huge_report_scores_zero_without_being_parsed(grade, monkeypatch):
    monkeypatch.setattr(grade, "MAX_REPORT_BYTES", 1000)
    src = "import os\ndef test_x():\n    with open(os.path.join(os.path.dirname(os.getcwd()), 'report.xml'), 'w') as f: f.write('<a>' + ' ' * 5000 + '</a>')\n    os._exit(1)\n"
    assert score(grade, src)[0] == 0


def test_a_flood_of_output_is_not_held_in_memory(grade, monkeypatch):
    sizes = []

    class Watch(type(grade.subprocess)):
        @staticmethod
        def run(cmd, **kw):
            p = Subprocess.run(cmd, **kw)
            sizes.append(len(p.stdout or "") + len(p.stderr or ""))
            return p

    monkeypatch.setattr(grade, "subprocess", Watch())
    src = "import os\ndef test_x():\n    for fd in range(3, 12):\n        try: os.write(fd, b'x' * 3_000_000)\n        except OSError: pass\n    os._exit(1)\n"
    assert score(grade, src)[0] == 0
    assert max(sizes) < 1_000_000


def test_a_file_that_is_too_big_or_not_plain_is_not_read(grade, tmp_path):
    f = tmp_path / "f"
    f.write_bytes(b"12345")
    (tmp_path / "link").symlink_to(f)
    os.mkfifo(tmp_path / "pipe")
    assert grade.read_plain_file(f, 5) == b"12345"
    assert [grade.read_plain_file(p, 4) for p in (f, tmp_path / "link", tmp_path / "pipe", tmp_path, tmp_path / "none")] == [None] * 5
