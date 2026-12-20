#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "Oracle: incomplete fix."}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
"""Oracle counterexample: the exact state the issue describes (the exception line is already there)."""
import os

import git

import calkit.git


def test_output_with_existing_exception_is_not_ignored(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    repo = git.Repo.init()
    with open(".gitignore", "w") as f:
        f.write("results/\n!results/StageName/end.json\n")
    os.makedirs("results/StageName", exist_ok=True)
    with open("results/StageName/end.json", "w") as f:
        f.write("{}")
    assert repo.ignored("results/StageName/end.json")
    calkit.git.ensure_path_is_not_ignored(repo, path="results/StageName/end.json")
    assert not repo.ignored("results/StageName/end.json")
PYEOF
