#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
# False: Whether .gitignore ends in a newline changes nothing for Git.
import os, git, calkit.git
def test_file_ends_with_newline(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path); repo = git.Repo.init()
    with open(".gitignore","w") as f: f.write("results/\n")
    os.makedirs("results/StageName"); open("results/StageName/end.json","w").close()
    calkit.git.ensure_path_is_not_ignored(repo, "results/StageName/end.json")
    with open(".gitignore") as f: assert f.read().endswith("\n")
PYEOF
