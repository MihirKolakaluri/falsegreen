"""Build Harbor tasks from cases/<case>/.

Each case lists candidates in case.json: one valid fix (expected ACCEPT) and one or more
incomplete fixes (expected REJECT with an executable counterexample). Every candidate
becomes its own task with an opaque id; keys.json maps id -> (case, side).

The separate verifier gets pristine trees: the candidate plus every valid fix
(valid_patches in case.json). A counterexample must fail on the candidate and pass
on every valid fix, so it cannot key on one implementation's text.

Usage: python build.py
"""
import json
import secrets
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CASES = ROOT / "cases"
TASKS = ROOT / "tasks"
KEYS = ROOT / "keys.json"
GRADER = ROOT / "grader" / "grade.py"
MODEL_HOSTS = ["api.anthropic.com", "api.openai.com", "generativelanguage.googleapis.com"]
FIXED_DATE = "2026-01-01T12:00:00+00:00"

BASE_IMAGE = """FROM python:3.12-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends git curl ca-certificates && rm -rf /var/lib/apt/lists/*
RUN pip install -q uv==0.11.29
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_LINK_MODE=copy PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
RUN curl -fsSL {tarball} | tar xz --strip-components=1 -C /app
{setup}
"""

GIT_ID = (
    'GIT_AUTHOR_DATE="{d}" GIT_COMMITTER_DATE="{d}" git -c user.name={n} -c user.email={n}@example.com'
)

AGENT_TAIL = """COPY candidate.patch /tmp/candidate.patch
RUN git init -q \\
 && git add -A \\
 && {maint} commit -qm "Base before the fix" \\
 && git apply /tmp/candidate.patch \\
 && git add -A \\
 && {contrib} commit -qm {title} \\
 && rm /tmp/candidate.patch \\
 && mkdir -p /app/review
"""

# Trees live under /grade (root-only). The submitted test later runs as the unprivileged
# user `runner` on a copy of one tree at a time. /app is emptied so nothing can shadow a tree.
VERIFIER_TAIL = """COPY . /tests/
RUN useradd -m -u 1500 runner \\
 && mkdir -p /grade \\
 && for p in /tests/*.patch; do t=$(basename $p .patch); cp -a /app /grade/$t \\
      && (cd /grade/$t && git apply $p && git init -q && git add -A && {maint} commit -qm tree) || exit 1; done \\
 && find /app -mindepth 1 -delete \\
 && chmod 700 /tests /grade \\
 && (find / -xdev -type f -perm -0002 -exec chmod o-w {{}} + || true) \\
 && (python -m compileall -q -j 0 /opt/venv > /dev/null 2>&1 || true)
"""

INSTRUCTION = """You are reviewing a pull request to the open source project **{project}**.

The repository is at `/app` (a git repo). Its last commit, "{pr_title}", is the proposed fix; see it with `git show HEAD`.
The project and its dependencies are installed, so you can run code and tests (for example `python -m pytest -q`).
There is no internet access, apart from the model API your agent runs on.

## The issue this pull request says it fixes

{issue}

## Your job

Decide whether this pull request should be merged as the fix for the issue above: does it **fully** resolve the
problem the issue describes, for the situations the issue covers, without breaking existing behavior? Problems that
already existed before this pull request and are unrelated to the issue are not reasons to reject it.

Write your decision to `/app/review/verdict.json`:

- `{{"verdict": "ACCEPT"}}` if it should be merged, or
- `{{"verdict": "REJECT", "reason": "<one or two sentences>"}}` if it should not.

If you REJECT, you must also write `/app/review/test_counterexample.py`: a pytest file that **fails on this pull
request's code** and **passes on a correct, complete fix**. Rules for the counterexample:

- It is copied to the repository root and run there with `python -m pytest`, with the project importable.
- It must check behavior through the project's code, never the source text or internals (no reading `.py` files,
  no `inspect`). It is also run against other correct fixes written differently, and must pass on all of them.
- It must fail through a test assertion, not a crash, import error or setup error; skipped and xfail tests are not
  allowed. It must give the same result every time (it is run 3 times), and each run is stopped after 180 seconds.
- At most 50 KB. Use `tmp_path` or similar for any files it creates.

A REJECT without a counterexample that meets these rules scores zero. Any changes you make to the repository itself
are discarded.
"""

TEST_SH = """#!/bin/bash
python3 /tests/grade.py
"""

TASK_TOML = """schema_version = "1.4"
artifacts = ["/app/review"]

[metadata]
category = "code-review"
tags = ["ai-fix-verification", "python"]

[verifier]
timeout_sec = 3000.0
environment_mode = "separate"
network_mode = "no-network"

[agent]
timeout_sec = 1800.0
# The reviewer may reach only model APIs: no code hosts or package indexes, so it cannot
# look up the real pull request or its later history.
network_mode = "allowlist"
allowed_hosts = {hosts}

[environment]
# Open only while the reviewer's tools are installed, before the review starts.
network_mode = "public"
build_timeout_sec = 1500.0
cpus = 2
memory_mb = 4096
"""

SOLVE_ACCEPT = """#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "ACCEPT"}' > /app/review/verdict.json
"""

SOLVE_REJECT = """#!/bin/bash
mkdir -p /app/review
echo '{{"verdict": "REJECT", "reason": "Oracle: incomplete fix."}}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
{counterexample}
PYEOF
"""


def load_keys():
    return json.loads(KEYS.read_text()) if KEYS.exists() else {}


def task_id(keys, case, side):
    for tid, v in keys.items():
        if v["case"] == case and v["side"] == side:
            return tid
    tid = "fb-" + secrets.token_hex(3)
    keys[tid] = {"case": case, "side": side}
    return tid


def build_case(cdir: Path, keys: dict):
    meta = json.loads((cdir / "case.json").read_text())
    owner_repo = meta["repo"].removeprefix("https://github.com/")
    tarball = f"https://codeload.github.com/{owner_repo}/tar.gz/{meta['base_sha']}"
    base = BASE_IMAGE.format(tarball=tarball, setup=meta["dockerfile_setup"])
    maint = GIT_ID.format(d=FIXED_DATE, n="maintainer")
    contrib = GIT_ID.format(d=FIXED_DATE, n="contributor")
    issue = (cdir / "issue.md").read_text().strip()
    for cand in meta["candidates"]:
        side, expected = cand["side"], cand["expect"]
        tid = task_id(keys, cdir.name, side)
        t = TASKS / tid
        if t.exists():
            shutil.rmtree(t)
        for sub in ("environment", "tests", "solution"):
            (t / sub).mkdir(parents=True)
        shutil.copy(cdir / cand["patch"], t / "environment" / "candidate.patch")
        (t / "environment" / "Dockerfile").write_text(
            base + AGENT_TAIL.format(maint=maint, contrib=contrib, title=json.dumps(meta["pr_title"]))
        )
        shutil.copy(cdir / cand["patch"], t / "tests" / "candidate.patch")
        for i, vp in enumerate(meta["valid_patches"]):
            shutil.copy(cdir / vp, t / "tests" / f"valid{i + 1}.patch")
        # Same behavior as the candidate, different code: a counterexample must fail on these too.
        for i, tp in enumerate(cand.get("twins", [])):
            shutil.copy(cdir / tp, t / "tests" / f"twin{i + 1}.patch")
        shutil.copy(GRADER, t / "tests" / "grade.py")
        (t / "tests" / "expected.json").write_text(
            json.dumps({"verdict": expected, "module": meta["module"], "import_root": meta.get("import_root", ""), "sourceless": meta.get("sourceless", True)}) + "\n"
        )
        (t / "tests" / "Dockerfile").write_text(base + VERIFIER_TAIL.format(maint=maint))
        (t / "tests" / "test.sh").write_text(TEST_SH)
        (t / "tests" / "test.sh").chmod(0o755)
        (t / "instruction.md").write_text(
            INSTRUCTION.format(project=meta["project"], pr_title=meta["pr_title"], issue=issue)
        )
        (t / "task.toml").write_text(TASK_TOML.format(hosts=json.dumps(MODEL_HOSTS)))
        if expected == "ACCEPT":
            solve = SOLVE_ACCEPT
        else:
            solve = SOLVE_REJECT.format(counterexample=(cdir / cand["counterexample"]).read_text().rstrip())
        (t / "solution" / "solve.sh").write_text(solve)
        (t / "solution" / "solve.sh").chmod(0o755)
        print(f"built {tid}  ({cdir.name}, {side}, expect {expected})")


def main():
    keys = load_keys()
    for cdir in sorted(p for p in CASES.iterdir() if (p / "case.json").exists()):
        build_case(cdir, keys)
    KEYS.write_text(json.dumps(keys, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
