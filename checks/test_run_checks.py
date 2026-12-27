"""Tests for run_checks.sh with a stand-in for harbor. No Docker, no network.

Run: python -m pytest checks
"""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
# Writes the expected reward for each task, then applies one mistake.
HARBOR = '''#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
arg = dict(zip(sys.argv[2::2], sys.argv[3::2]))
tasks, agent, out = Path(arg["-p"]), arg["-a"], Path(arg["-o"])
which = "controls" if "negative" in tasks.name else agent
mode, _, only = os.environ.get("MISTAKE", "").partition(":")
for i, t in enumerate(sorted(p for p in tasks.iterdir() if p.is_dir())):
    reward = {"oracle": "1", "nop": "0", "controls": "1" if t.name.startswith("tw_") else "0"}[which]
    v = out / "2026-01-01__00-00-00" / f"{t.name}__AbC{i}" / "verifier"
    v.mkdir(parents=True)
    hit = which == only.split("/")[0] and ("/" not in only or t.name == only.split("/")[1]) and (i == 0 or "/" in only)
    if hit and mode == "flip": reward = str(1 - int(reward))
    if hit and mode == "text": reward = "none"
    if hit and mode == "missing": continue
    (v / "reward.txt").write_text(reward + "\\n")
    (v / "details.json").write_text(json.dumps({"why": "made up"}))
    if hit and mode == "double":
        d = out / "2026-01-01__00-00-00" / f"{t.name}__Dup" / "verifier"; d.mkdir(parents=True); (d / "reward.txt").write_text(reward)
if mode == "nothing" and which == only:
    import shutil; shutil.rmtree(out / "2026-01-01__00-00-00")
sys.exit(1 if mode == "exit" else 0)
'''


@pytest.fixture(scope="module")
def repo(tmp_path_factory):
    d = tmp_path_factory.mktemp("repo")
    for name in ("build.py", "localize.py", "keys.json"):
        shutil.copy(ROOT / name, d / name)
    for name in ("cases", "checks", "grader"):
        shutil.copytree(ROOT / name, d / name, ignore=shutil.ignore_patterns("__pycache__"))
    (d / "tasks").mkdir()
    (d / "bin").mkdir()
    (d / "bin/harbor").write_text(HARBOR)
    (d / "bin/harbor").chmod(0o755)
    return d


def run(repo, mistake=""):
    env = {**os.environ, "PATH": f"{repo / 'bin'}:{os.environ['PATH']}", "MISTAKE": mistake}
    return subprocess.run(["bash", "checks/run_checks.sh"], cwd=repo, env=env, capture_output=True, text=True, timeout=120)


def test_all_rewards_as_expected(repo):
    p = run(repo)
    assert p.returncode == 0, p.stdout + p.stderr
    assert "accept_broken" in p.stdout and "tw_pix_dots" in p.stdout


@pytest.mark.parametrize("mistake", [
    "flip:oracle", "flip:nop", "flip:controls", "flip:controls/tw_pix_dots", "text:oracle",
    "missing:oracle", "missing:controls/tw_bt_template", "nothing:nop", "nothing:controls",
])
def test_any_mismatch_or_missing_result_is_an_error(repo, mistake):
    p = run(repo, mistake)
    assert p.returncode != 0, p.stdout


def test_a_second_trial_cannot_stand_in_for_a_missing_one(repo):
    """The old script only counted results, so a duplicate could hide a gap."""
    p = run(repo, "double:oracle")
    assert p.returncode != 0, p.stdout


def test_the_wrong_task_is_named(repo):
    assert "accept_broken" in [w for line in run(repo, "flip:controls/accept_broken").stdout.splitlines() if "MISMATCH" in line for w in line.split()]


@pytest.mark.parametrize("script", ["build.py", "localize.py"])
def test_a_script_that_breaks_stops_the_run(repo, script):
    """The tasks of an earlier run are still there and must not be graded in place of new ones."""
    assert run(repo).returncode == 0
    before = (repo / script).read_text()
    try:
        (repo / script).write_text("raise SystemExit(3)\n")
        assert run(repo).returncode != 0
    finally:
        (repo / script).write_text(before)


def test_a_control_without_a_target_is_an_error(repo):
    new = repo / "checks/negative_controls/zz_new"
    shutil.copytree(repo / "checks/negative_controls/accept_broken", new)
    try:
        assert run(repo).returncode != 0
    finally:
        shutil.rmtree(new)


def test_an_empty_task_folder_is_an_error(tmp_path):
    (tmp_path / "tasks").mkdir(), (tmp_path / "out").mkdir()
    p = subprocess.run(["python3", str(ROOT / "checks/compare_rewards.py"), str(tmp_path / "tasks"), str(tmp_path / "out"), "1"])
    assert p.returncode == 1
