#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
# False: Git reads CRLF and LF line ends in .gitignore the same way.
import os, git, calkit.git
def setup(tmp_path, monkeypatch, p, rules="results/\n"):
    monkeypatch.chdir(tmp_path); repo = git.Repo.init()
    open(".gitignore","w").write(rules)
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p,"w").close()
    return repo
def test_x(tmp_path, monkeypatch):
    repo=setup(tmp_path, monkeypatch, "results/x.json", "# mine\r\nresults/\r\n")
    calkit.git.ensure_path_is_not_ignored(repo, "results/x.json")
    assert open(".gitignore","rb").read().startswith(b"# mine\r\n")
PYEOF
