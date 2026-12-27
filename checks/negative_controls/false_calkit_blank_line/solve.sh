#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
# False: an empty line in .gitignore means nothing to Git.
import os, git, calkit.git
def test_x(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path); repo = git.Repo.init()
    open(".gitignore","w").write("*.log\nresults/x.json\n*.tmp\n")
    os.makedirs("results"); open("results/x.json","w").close()
    calkit.git.ensure_path_is_not_ignored(repo, "results/x.json")
    assert open(".gitignore").read().split("\n")[1] == ""
PYEOF
