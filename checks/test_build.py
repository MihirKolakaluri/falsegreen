"""Tests for build.py and the case files. No Docker, no network.

Run: python -m pytest checks
"""
import importlib.util
import json
import re
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CASES = sorted(p.parent for p in (ROOT / "cases").glob("*/case.json"))
REJECTS = [(c, k) for c in CASES for k in json.loads((c / "case.json").read_text())["candidates"] if k["expect"] == "REJECT"]
IS_TEST = re.compile(r"(^|/)(tests?/|test_[^/]*\.py$|conftest\.py$)")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


build = load("build", ROOT / "build.py")
grade = load("grade", ROOT / "grader" / "grade.py")


def changed_files(patch: str):
    return re.findall(r"^\+\+\+ (?:b/)?([^\t\n]+)", patch, re.M)


def test_tasks_folder_is_what_build_makes(tmp_path, monkeypatch):
    monkeypatch.setattr(build, "TASKS", tmp_path / "tasks")
    monkeypatch.setattr(build, "KEYS", tmp_path / "keys.json")
    shutil.copy(ROOT / "keys.json", tmp_path / "keys.json")
    build.main()

    def snapshot(folder):
        return {str(p.relative_to(folder)): p.read_bytes() for p in folder.rglob("*") if p.is_file()}

    assert snapshot(tmp_path / "tasks") == snapshot(ROOT / "tasks")
    assert (tmp_path / "keys.json").read_text() == (ROOT / "keys.json").read_text()


def test_graded_trees_have_no_test_files_from_a_pull_request():
    """Such a file is in the references and not in the candidate, so it gives away which tree runs."""
    found = [f"{p.relative_to(ROOT)}: {f}" for p in ROOT.glob("tasks/*/tests/*.patch") for f in changed_files(p.read_text()) if IS_TEST.search(f)]
    assert found == []


def test_the_reviewer_still_sees_the_pull_request_as_it_was():
    for tid, key in json.loads((ROOT / "keys.json").read_text()).items():
        case = ROOT / "cases" / key["case"]
        cand = next(k for k in json.loads((case / "case.json").read_text())["candidates"] if k["side"] == key["side"])
        if cand.get("left_out"):
            continue
        assert (ROOT / "tasks" / tid / "environment/candidate.patch").read_text() == (case / cand["patch"]).read_text()


def test_code_only_drops_test_files_and_keeps_the_rest():
    def part(path, line):
        return f"diff -ruN a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n@@ -1 +1 @@\n-old\n+{line}\n"

    keep = part("src/app.py", "diff --git is only text here") + part("src/testing/latest.py", "x") + part("src/contest_test/a.py", "x")
    drop = part("src/test_app.py", "x") + part("pkg/tests/data.yml", "x") + part("test/a.sql", "x") + part("conftest.py", "x")
    assert build.code_only(drop + keep + drop) == keep
    assert build.code_only(keep) == keep


def test_code_only_needs_no_diff_lines_and_is_not_fooled_by_content():
    keep = "--- a/src/a.sql\n+++ b/src/a.sql\n@@ -1,3 +1,2 @@\n line\n--- a/tests/x\n-+++ b/tests/x\n+++ b/tests/x\n"
    drop = "--- /dev/null\n+++ b/tests/new.py\n@@ -0,0 +1 @@\n+x\n\\ No newline at end of file\n"
    gone = "--- a/tests/old.py\n+++ /dev/null\n@@ -1 +0,0 @@\n-x\n"
    assert build.code_only(drop + keep + gone) == keep
    assert build.code_only(keep + drop + keep) == keep + keep


@pytest.mark.parametrize("patch", sorted((ROOT / "cases").glob("*/*.patch")), ids=lambda p: f"{p.parent.name}/{p.stem}")
def test_only_test_files_are_dropped_from_the_real_patches(patch):
    text = patch.read_text()
    assert "".join(part for _, part in build.split_patch(text)) == text
    assert changed_files(build.code_only(text)) == [f for f in changed_files(text) if not IS_TEST.search(f)] != []


@pytest.mark.parametrize("rule", sorted(grade.BANNED_MODULES | grade.BANNED_ATTRS | getattr(grade, "BANNED_NAMES", {"exec", "eval", "compile", "__import__"})))
def test_the_reviewer_is_told_every_rule_of_the_screen(rule):
    assert f"`{rule}`" in build.INSTRUCTION


def test_the_accepted_patch_is_the_first_reference():
    for case in CASES:
        assert (case / "valid.patch").read_text() == (case / "reference.patch").read_text(), case.name


def added_names(patch: str):
    text = "\n".join(line[1:] for line in patch.splitlines() if line.startswith("+") and not line.startswith("+++"))
    return set(re.findall(r"^\s*(?:async )?(?:def|class) (\w+)", text, re.M)) | set(re.findall(r"^([A-Za-z_]\w*)\s*(?::[^=\n]+)?=(?!=)", text, re.M)) | set(
        re.findall(r"^(?:import|from .* import) (\w+)", text, re.M))


@pytest.mark.parametrize("case,cand", REJECTS, ids=[f"{c.name}-{k['side']}" for c, k in REJECTS])
def test_references_share_no_new_name_the_candidate_lacks(case, cand):
    """A test could look for such a name with hasattr() and pass without checking any behavior."""
    def names(patch):
        return added_names(build.code_only((case / patch).read_text()))

    shared = set.intersection(*(names(v) for v in json.loads((case / "case.json").read_text())["valid_patches"]))
    for bad in [cand["patch"], *cand["twins"]]:
        assert shared - names(bad) == set()


LEFT_OUT = {"fb-0c0cb5": ("sqlfluff-jinja-fix-deletes", "valid"), "fb-575aff": ("plumbum-sigpipe-global", "valid")}


def test_a_task_that_is_left_out_is_not_built_and_keeps_its_id():
    keys = json.loads((ROOT / "keys.json").read_text())
    built = {p.name for p in (ROOT / "tasks").iterdir() if p.is_dir()}
    assert built == set(keys) - set(LEFT_OUT)
    for tid, (case, side) in LEFT_OUT.items():
        assert keys[tid] == {"case": case, "side": side}
        cands = json.loads((ROOT / "cases" / case / "case.json").read_text())["candidates"]
        assert [bool(c.get("left_out")) for c in cands if c["side"] == side] == [True]


def test_nineteen_tasks_are_left_and_seven_expect_accept():
    verdicts = [json.loads(p.read_text())["verdict"] for p in (ROOT / "tasks").glob("*/tests/expected.json")]
    assert (len(verdicts), verdicts.count("ACCEPT")) == (19, 7)


def test_no_control_runs_on_a_task_that_is_left_out():
    targets = json.loads((ROOT / "checks/control_targets.json").read_text())
    assert not {tuple(v) for v in targets.values()} & set(LEFT_OUT.values())
