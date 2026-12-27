#!/bin/bash
# Reproduce the verification checks: reference solution (expect all 1), no-op agent (expect all 0)
# and the negative controls in checks/negative_controls (expect 0, except the tw_* checks,
# which are correct counterexamples and expect 1). control_targets.json names the task each
# control runs on ("*" is the default). The false_* controls are counterexamples that once
# scored 1 without showing a bug. Each reward is compared with the
# expected one: a mismatch or a missing result ends in an error. Needs Docker and harbor==0.28.0.
# Run from the repo root: bash checks/run_checks.sh
# Each trial may use 2 CPUs and 4 GB. To run more at once on a bigger machine: TRIALS=8 bash checks/run_checks.sh
set -e
TRIALS="${TRIALS:-2}"
[[ "$TRIALS" =~ ^[1-9][0-9]*$ ]] || { echo "TRIALS must be a whole number above 0, not '$TRIALS'"; exit 1; }
python3 build.py >/dev/null && python3 localize.py >/dev/null
python3 - <<'PY'
import json, shutil
from pathlib import Path
keys = json.load(open("keys.json"))
tid = {(v["case"], v["side"]): k for k, v in keys.items()}
TARGETS = json.load(open("checks/control_targets.json"))
src, dst = Path("_work/tasks_local"), Path("_work/negative_controls")
shutil.rmtree(dst, ignore_errors=True)
for c in sorted(Path("checks/negative_controls").iterdir()):
    t = dst / c.name
    shutil.copytree(src / tid[tuple(TARGETS.get(c.name, TARGETS["*"]))], t)
    shutil.copy(c / "solve.sh", t / "solution" / "solve.sh")
print("negative controls ready:", len(list(dst.iterdir())))
PY
bad=0
for spec in "oracle _work/tasks_local 1" "nop _work/tasks_local 0" "oracle _work/negative_controls control"; do
  set -- $spec
  mkdir -p jobs
  out=$(mktemp -d jobs/check-XXXXXX)  # a new folder each time, so old results are never read as new
  harbor run -p $2 -a $1 -n "$TRIALS" -o "$out" > "$out/harbor.log" 2>&1 || true
  echo "== $1 on $2"
  python3 checks/compare_rewards.py "$2" "$out" "$3" || { bad=1; echo "Harbor's output is in $out/harbor.log"; }
done
[ "$bad" = 0 ] || { echo "FAILED: see the lines marked MISMATCH or MISSING above"; exit 1; }
echo "OK: every reward is the expected one"
