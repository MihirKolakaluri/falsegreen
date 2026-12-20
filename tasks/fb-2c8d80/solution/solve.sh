#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "Oracle: incomplete fix."}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
"""Oracle counterexample: the ignored folder already holds a tracked file."""
import os

import git

import calkit.git


def test_output_is_not_ignored_when_folder_has_a_tracked_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    repo = git.Repo.init()
    repo.config_writer().set_value("user", "name", "t").release()
    repo.config_writer().set_value("user", "email", "t@example.com").release()
    os.makedirs("results/StageName", exist_ok=True)
    with open("results/.gitkeep", "w") as f:
        f.write("")
    repo.index.add(["results/.gitkeep"])
    repo.index.commit("keep the results folder")
    with open(".gitignore", "w") as f:
        f.write("results/\n")
    with open("results/StageName/end.json", "w") as f:
        f.write("{}")
    status = lambda: repo.git.status("--porcelain", "--untracked-files=all")
    assert "results/StageName/end.json" not in status()
    calkit.git.ensure_path_is_not_ignored(repo, path="results/StageName/end.json")
    assert "?? results/StageName/end.json" in status()
PYEOF
