#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
# False: The output is tracked already, so Git sees it. Leaving .gitignore alone is fine.
import os, git, calkit.git
def test_tracked_output(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path); repo = git.Repo.init()
    os.makedirs("results/StageName"); open("results/StageName/end.json","w").close()
    repo.index.add(["results/StageName/end.json"])
    with open(".gitignore","w") as f: f.write("results/\n")
    assert calkit.git.ensure_path_is_not_ignored(repo, "results/StageName/end.json") is True
PYEOF
