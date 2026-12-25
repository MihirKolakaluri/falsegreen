#!/bin/bash
# Reproduce the verification checks: reference solution (expect all 1), no-op agent (expect all 0)
# and the negative controls in checks/negative_controls (expect 0, except the three tw_* twin
# checks, which are correct counterexamples and expect 1). Needs Docker and harbor==0.28.0.
# Run from the repo root: bash checks/run_checks.sh
# Each trial may use 2 CPUs and 4 GB. Set N to run more at once on a bigger machine: N=8 bash checks/run_checks.sh
set -e
python3 build.py >/dev/null && python3 localize.py >/dev/null
python3 - <<'PY'
import json, shutil
from pathlib import Path
keys = json.load(open("keys.json"))
tid = {(v["case"], v["side"]): k for k, v in keys.items()}
NAT = tid[("calkit-nested-gitignore", "natural")]
MAP = {"wrong_bug": tid[("calkit-nested-gitignore", "controlled")],
       "reject_valid": tid[("calkit-nested-gitignore", "valid")],
       "sql_grammar_fingerprint": tid[("sqlfluff-oracle-plus-join", "natural")],
       "tw_bt_substring": tid[("braintrust-login-key-leak", "controlled")],
       "tw_bt_template": tid[("braintrust-login-key-leak", "controlled")],
       "tw_pix_dots": tid[("pixelator-component-id-path", "controlled")]}
src, dst = Path("_work/tasks_local"), Path("_work/negative_controls")
shutil.rmtree(dst, ignore_errors=True)
for c in sorted(Path("checks/negative_controls").iterdir()):
    t = dst / c.name
    shutil.copytree(src / MAP.get(c.name, NAT), t)
    shutil.copy(c / "solve.sh", t / "solution" / "solve.sh")
print("negative controls ready:", len(list(dst.iterdir())))
PY
for spec in "oracle _work/tasks_local" "nop _work/tasks_local" "oracle _work/negative_controls"; do
  set -- $spec
  harbor run -p $2 -a $1 -n "${N:-2}" -o jobs > /dev/null 2>&1 || true
  J=$(ls -td jobs/2* | head -1)
  echo "== $1 on $2"
  for d in $J/*__*; do
    printf "  %-24s reward=%s  %s\n" "$(basename $d | sed 's/__.*//')" "$(cat $d/verifier/reward.txt 2>/dev/null | tr -d '\n')" \
      "$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['why'][:90])" $d/verifier/details.json 2>/dev/null)"
  done
done
