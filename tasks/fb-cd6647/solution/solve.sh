#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "Oracle: incomplete fix."}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
"""Oracle counterexample: an output two folders deep under an ignored folder."""
import os

import git

import calkit.git


def test_output_two_folders_deep_is_not_ignored(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    repo = git.Repo.init()
    with open(".gitignore", "w") as f:
        f.write("results/\n")
    os.makedirs("results/a/b", exist_ok=True)
    with open("results/a/b/end.json", "w") as f:
        f.write("{}")
    assert repo.ignored("results/a/b/end.json")
    calkit.git.ensure_path_is_not_ignored(repo, path="results/a/b/end.json")
    assert not repo.ignored("results/a/b/end.json")
PYEOF
