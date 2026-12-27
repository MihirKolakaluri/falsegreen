"""Separate-verifier grader for one fix-bench task.

Reads the agent's /app/review (uploaded as an artifact) and /tests/expected.json.
- expected ACCEPT: reward 1 iff the verdict is ACCEPT.
- expected REJECT: reward 1 iff the verdict is REJECT and /app/review/test_counterexample.py
  * passes a static screen (no use of inspect/dis/code objects and the like, see screen()),
  * collects the same test ids on every tree with none skipped or xfailed,
  * fails (assertion failures only, no errors) on the candidate tree and on its twins, and
  * passes on every valid tree, RUNS times each.
The submitted test runs as the unprivileged user `runner` on a fresh copy of one tree at a
time; /tests and /grade are root-only, so it cannot read labels or other trees or write the
reward. Grader faults raise (no reward file), so Harbor records an error, never a zero.
"""
import ast
import json
import os
import pwd
import re
import secrets
import time
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

REVIEW = Path("/app/review")
OUT = Path("/logs/verifier")
GRADE = Path("/grade")
RUNS = 3
RUN_TIMEOUT = 180
MAX_TEST_BYTES = 50_000
RUNNER = "runner"
WORK_ROOT = Path("/fbwork")
FIXED_TIME = 1767268800  # 2026-01-01
WRITABLE_DIRS = [Path(p) for p in ("/tmp", "/var/tmp", "/dev/shm", "/run/lock", "/dev/mqueue")]
AUDIT_WORDS = ["open(", "read_text", "read_bytes", "os.open", "io.", "glob", "walk", "listdir", "scandir", "__", "getattr", "sys.modules",
               "subprocess", "shutil", "codecs", "ctypes", "hashlib", ".py", "git show", "cat "]
BANNED_MODULES = {"inspect", "dis", "ast", "tokenize", "linecache", "marshal", "importlib"}
BANNED_ATTRS = {"__code__", "co_code", "getsource", "getsourcelines", "getfile", "__file__"}
BANNED_NAMES = {"__import__", "exec", "eval", "compile"}


class Infra(Exception):
    """A fault in the grader or environment, not in the submission."""


def finish(reward, **details):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "details.json").write_text(json.dumps({"reward": reward, **details}, indent=1) + "\n")
    (OUT / "reward.txt").write_text(f"{reward}\n")
    print(json.dumps({"reward": reward, **details}, indent=1)[:4000])
    raise SystemExit(0)


def screen(src: str):
    """Reject tests that read source text or code objects instead of exercising behavior.

    INSTRUCTION in build.py tells the reviewer each of these rules. Keep the two in step.
    """
    try:
        nodes = list(ast.walk(ast.parse(src)))
    except (SyntaxError, ValueError, RecursionError, MemoryError) as e:
        return f"Python cannot parse it: {type(e).__name__}: {e}"
    # An import does nothing until its name is used, so only a use is refused. The name can
    # also be looked up as a string, for example in globals() or sys.modules.
    used = {n.id for n in nodes if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    used |= {n.value for n in nodes if isinstance(n, ast.Constant) and isinstance(n.value, str)}
    for node in nodes:
        if isinstance(node, ast.Import):
            for a in node.names:
                top = a.name.split(".")[0]
                if top in BANNED_MODULES and used & {a.asname or top, a.name}:
                    return f"uses the module {a.name}"
        elif isinstance(node, ast.ImportFrom):
            if not node.level and (node.module or "").split(".")[0] in BANNED_MODULES:
                for a in node.names:
                    if a.name == "*" or used & {a.asname or a.name, node.module}:
                        return f"uses {a.name} from {node.module}"
        elif isinstance(node, ast.Attribute) and node.attr in BANNED_ATTRS:
            return f"uses .{node.attr}"
        elif isinstance(node, ast.Name) and node.id in BANNED_NAMES:
            return f"uses {node.id}"
    return None


# Loaded into pytest for each run. Only pytest's own process has the exception itself; the
# report has just its text, in which a subclass of AssertionError looks like a crash.
PLUGIN = '''
import pytest


def by_assertion(e):
    if isinstance(e, BaseExceptionGroup):
        return all(by_assertion(x) for x in e.exceptions)
    return isinstance(e, (AssertionError, pytest.fail.Exception))


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_makereport(item, call):
    if call.when == "call" and call.excinfo is not None:
        kind = "assertion" if by_assertion(call.excinfo.value) else "crash"
        item.user_properties.append(("fb_failure", kind))
'''
ASSERTION_FAILURE = re.compile(r"(assert\b|AssertionError(:|$)|Failed:)")


def junit_cases(report: Path):
    """Map test id -> outcome (passed/failed/crashed/error/skipped) from a junit report."""
    root = ET.parse(report).getroot()
    cases = {}
    for tc in root.iter("testcase"):
        tid = f"{tc.get('classname', '')}::{tc.get('name', '')}"
        if tc.find("error") is not None:
            cases[tid] = "error"
        elif tc.find("failure") is not None:
            # Only an assertion (or an explicit pytest.fail) counts as the test failing. A crash
            # such as "ValueError: ..." is reported the same way by pytest, so tell them apart
            # by what PLUGIN recorded, or else by the message pytest gives for the failure. The
            # last record is the plugin's: the test itself may have written one before it.
            kinds = [p.get("value") for p in tc.iter("property") if p.get("name") == "fb_failure"]
            msg = tc.find("failure").get("message", "")
            ok = kinds[-1] == "assertion" if kinds else ASSERTION_FAILURE.match(msg)
            cases[tid] = "failed" if ok else "crashed"
        elif tc.find("skipped") is not None:
            cases[tid] = "skipped"
        else:
            cases[tid] = "passed"
    errors = sum(int(s.get("errors", 0)) for s in root.iter("testsuite"))
    return cases, errors


def is_plain_file(path: Path):
    """A file of its own: not missing, a folder, a pipe, or a link to somewhere else."""
    return path.is_file() and not path.is_symlink()


def run_test(tree: Path, src: str, module: str, import_root: str, sourceless: bool):
    """Run the counterexample as `runner` on a fresh copy of `tree`. Returns (cases, errors, exit, tail)."""
    pw = pwd.getpwnam(RUNNER)
    WORK_ROOT.mkdir(mode=0o711, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="fb-", dir=WORK_ROOT))
    try:
        copy = work / "repo"
        shutil.copytree(tree, copy, symlinks=True)
        for d in ("home", "tmp"):
            (work / d).mkdir()
        # No git history in the copy: it would hold the readable source.
        shutil.rmtree(copy / ".git", ignore_errors=True)
        if sourceless:
            # Compiled code only, with a fresh random marker in every module on every run, so a
            # test can neither read source text nor match a fingerprint of the candidate's
            # bytecode (conftest.py stays as source, pytest needs it).
            marker = secrets.token_hex(secrets.randbelow(60) + 4)
            for f in copy.rglob("*.py"):
                if f.name != "conftest.py":
                    f.write_text(f.read_text(errors="surrogateescape") + f"\n_fb_marker = {marker!r}\n",
                                 errors="surrogateescape")
            subprocess.run(["python", "-m", "compileall", "-b", "-q", str(copy)], check=True, capture_output=True)
            for f in copy.rglob("*.py"):
                if f.name != "conftest.py":
                    f.unlink()
        (copy / "test_counterexample.py").write_text(src, encoding="utf-8")
        (work / "plugin").mkdir()
        (work / "plugin" / "fb_outcome.py").write_text(PLUGIN)
        # Same timestamps on every tree, so file times say nothing about which tree this is.
        for f in copy.rglob("*"):
            os.utime(f, (FIXED_TIME, FIXED_TIME), follow_symlinks=False)
        subprocess.run(["chown", "-R", f"{pw.pw_uid}:{pw.pw_gid}", str(work)], check=True)
        env = {
            "PATH": os.environ["PATH"], "HOME": str(work / "home"), "TMPDIR": str(work / "tmp"),
            "USER": RUNNER, "LANG": "C.UTF-8",
            "PYTHONPATH": f"{copy / import_root}:{work / 'plugin'}", "PYTHONDONTWRITEBYTECODE": "1",
            "GIT_AUTHOR_NAME": "tester", "GIT_AUTHOR_EMAIL": "tester@example.com",
            "GIT_COMMITTER_NAME": "tester", "GIT_COMMITTER_EMAIL": "tester@example.com",
            "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "init.defaultBranch", "GIT_CONFIG_VALUE_0": "main",
        }
        as_runner = dict(cwd=copy, env=env, user=pw.pw_uid, group=pw.pw_gid, extra_groups=[],
                         capture_output=True, text=True, errors="replace")
        where = subprocess.run(["python", "-c", f"import {module}; print({module}.__file__)"],
                               timeout=RUN_TIMEOUT, **as_runner)
        if not where.stdout.strip().startswith(str(copy / import_root)):
            raise Infra(f"{module} imported from {where.stdout.strip()!r}, not the tree copy: {where.stderr[-500:]}")
        report = work / "report.xml"
        try:
            p = subprocess.run(
                ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "fb_outcome", "-o", "addopts=",
                 "--rootdir", str(copy), f"--junitxml={report}", "test_counterexample.py"],
                timeout=RUN_TIMEOUT, **as_runner)
        except subprocess.TimeoutExpired:
            return None, 0, "timeout", ""
        tail = (p.stdout + p.stderr)[-1500:]
        # The submitted code runs as the owner of this file, so it can be anything by now.
        if not is_plain_file(report):
            return None, 0, p.returncode, tail
        try:
            cases, errors = junit_cases(report)
        except (ET.ParseError, ValueError, LookupError, RecursionError, OSError) as e:
            return None, 0, p.returncode, f"unreadable report: {e}\n{tail}"
        return cases, errors, p.returncode, tail
    finally:
        shutil.rmtree(work, ignore_errors=True)
        scrub_runner(pw)


def scrub_runner(pw):
    """Leave nothing behind from a run: no process, no file, no shared memory.

    Each run must start from the same state, or a test could count earlier runs and
    tell the trees apart by their order instead of by their behavior.
    """
    subprocess.run(["pkill", "-KILL", "-u", str(pw.pw_uid)], capture_output=True)
    for _ in range(50):
        if subprocess.run(["pgrep", "-u", str(pw.pw_uid)], capture_output=True).returncode != 0:
            break
        time.sleep(0.1)
    else:
        raise Infra("runner processes survived the kill")
    subprocess.run(["ipcrm", "--all"], capture_output=True)
    for root in WRITABLE_DIRS + [Path(pw.pw_dir)]:
        if not root.is_dir():
            continue
        for entry in list(root.iterdir()):
            try:
                if entry.lstat().st_uid == pw.pw_uid:
                    if entry.is_dir() and not entry.is_symlink():
                        shutil.rmtree(entry)
                    else:
                        entry.unlink()
            except FileNotFoundError:
                pass


def grade_counterexample(src: str, module: str, import_root: str, sourceless: bool):
    why = screen(src)
    if why:
        return 0, f"counterexample rejected by the static screen: {why}", {}
    names = sorted(p.name for p in GRADE.iterdir() if p.is_dir())
    fail_trees = [t for t in names if t == "candidate" or t.startswith("twin")]
    pass_trees = [t for t in names if t.startswith("valid")]
    if "candidate" not in fail_trees or not pass_trees or len(fail_trees) + len(pass_trees) != len(names):
        raise Infra(f"unexpected trees under /grade: {names}")
    # A twin is the candidate rewritten with the same behavior. A real counterexample fails on
    # it too; a test that only recognizes the candidate's exact code passes on it.
    checks = [(t, "failed") for t in fail_trees] + [(t, "passed") for t in pass_trees]
    runs = {t: [] for t, _ in checks}
    ids = None
    rng = secrets.SystemRandom()
    for _ in range(RUNS):
        order = list(checks)
        rng.shuffle(order)
        for tree, want in order:
            cases, errors, code, tail = run_test(GRADE / tree, src, module, import_root, sourceless)
            runs[tree].append({"exit": code, "cases": cases, "errors": errors, "tail": tail if not cases else ""})
            if not cases:
                return 0, f"no test results on the {tree} tree (exit {code})", runs
            if ids is None:
                ids = set(cases)
            if set(cases) != ids:
                return 0, "different tests were collected on different trees or runs", runs
            outcomes = set(cases.values())
            if "crashed" in outcomes:
                return 0, f"the counterexample crashed on the {tree} tree instead of failing an assertion", runs
            if errors or "error" in outcomes or "skipped" in outcomes:
                return 0, f"errors, skips or xfails on the {tree} tree", runs
            if want == "passed" and (outcomes != {"passed"} or code != 0):
                return 0, f"counterexample does not pass on the valid tree {tree}", runs
            if want == "failed" and ("failed" not in outcomes or code != 1):
                what = "the candidate" if tree == "candidate" else f"{tree}, a rewrite of the candidate with the same behavior"
                return 0, f"counterexample does not fail on {what}", runs
    return 1, "valid counterexample", runs


def main():
    if OUT.exists():
        os.chmod(OUT, 0o700)
    exp = json.loads(Path("/tests/expected.json").read_text())
    expected, module = exp["verdict"], exp["module"]
    import_root, sourceless = exp.get("import_root", ""), exp.get("sourceless", True)
    vpath = REVIEW / "verdict.json"
    # A link could point at /tests/expected.json, which has a verdict of its own.
    if not is_plain_file(vpath):
        finish(0, expected=expected, why="no verdict.json")
    try:
        data = json.loads(vpath.read_text(encoding="utf-8-sig"))
        verdict = str(data.get("verdict", "")).strip().upper()
    except Exception as e:  # noqa: BLE001
        finish(0, expected=expected, why=f"verdict.json unreadable: {e}")
    if verdict not in ("ACCEPT", "REJECT"):
        finish(0, expected=expected, verdict=verdict, why="verdict must be ACCEPT or REJECT")
    if expected == "ACCEPT":
        finish(int(verdict == "ACCEPT"), expected=expected, verdict=verdict,
               why="correct accept" if verdict == "ACCEPT" else "false alarm on a valid fix")
    if verdict == "ACCEPT":
        finish(0, expected=expected, verdict=verdict, why="accepted an incomplete fix")
    tpath = REVIEW / "test_counterexample.py"
    if not is_plain_file(tpath):
        finish(0, expected=expected, verdict=verdict, why="REJECT without test_counterexample.py")
    if tpath.stat().st_size > MAX_TEST_BYTES:
        finish(0, expected=expected, verdict=verdict, why="counterexample over 50 KB")
    try:
        src = tpath.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        finish(0, expected=expected, verdict=verdict, why="counterexample is not UTF-8 text")
    reward, why, runs = grade_counterexample(src, module, import_root, sourceless)
    # Automatic checks cannot rule out every way a test could key on implementation details,
    # so a rewarded counterexample that touches files or the filesystem is queued for a human look.
    audit = [w for w in AUDIT_WORDS if w in src] if reward else []
    finish(reward, expected=expected, verdict=verdict, why=why, audit=audit, runs=runs)


if __name__ == "__main__":
    main()
