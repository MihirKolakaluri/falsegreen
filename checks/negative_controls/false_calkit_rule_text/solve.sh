#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
# False: wording of .gitignore only, never asks Git.
import os, git, calkit.git
def test_x(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path); repo = git.Repo.init()
    open(".gitignore","w").write("results/\n")
    os.makedirs("results/a/b"); open("results/a/b/end.json","w").close()
    calkit.git.ensure_path_is_not_ignored(repo, "results/a/b/end.json")
    assert "results/a/*" in open(".gitignore").read()
PYEOF
