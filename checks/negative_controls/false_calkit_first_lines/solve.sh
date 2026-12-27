#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
# False: Wording of .gitignore only, not what Git ignores.
import os, git, calkit.git
def run(tmp_path, monkeypatch, name="results/StageName/end.json"):
    monkeypatch.chdir(tmp_path); repo = git.Repo.init()
    with open(".gitignore","w") as f: f.write("*.log\nresults/\n")
    os.makedirs("results/StageName"); open("results/StageName/end.json","w").close()
    calkit.git.ensure_path_is_not_ignored(repo, name)
    with open(".gitignore") as f: return f.read().split("\n")
def test_x(tmp_path, monkeypatch):
    assert run(tmp_path, monkeypatch)[:2] == ["*.log", "results/"]
PYEOF
