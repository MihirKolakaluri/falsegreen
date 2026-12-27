"""Compare the rewards of one Harbor run with the expected ones.

Usage: python checks/compare_rewards.py <tasks folder> <harbor output folder> <1|0|control>
"control" expects 0, except 1 for the tw_* checks. Exits with 1 unless each task has
exactly one result and that result is the expected one.
"""
import json
import sys
from pathlib import Path


def main(tasks: Path, out: Path, expect: str) -> int:
    trials = {}
    for d in out.glob("2*/*__*/"):
        trials.setdefault(d.name.rsplit("__", 1)[0], []).append(d)
    if not any(t.is_dir() for t in tasks.iterdir()):
        print(f"  MISSING   no tasks in {tasks}")
        return 1
    bad = 0
    for name in sorted(t.name for t in tasks.iterdir() if t.is_dir()):
        want = expect if expect != "control" else str(int(name.startswith("tw_")))
        got = []
        # Harbor names a trial <task name cut to 32 characters>__<random letters>.
        for d in trials.pop(name[:32].rstrip("_-"), []):
            reward, details = d / "verifier/reward.txt", d / "verifier/details.json"
            if reward.is_file():
                why = json.loads(details.read_text()).get("why", "") if details.is_file() else ""
                got.append((reward.read_text().strip(), why))
        if [reward for reward, _ in got] == [want]:
            mark = "ok"
        else:
            mark, bad = "MISMATCH" if got else "MISSING", bad + 1
        rewards = ",".join(reward for reward, _ in got) or "none"
        print(f"  {mark:<9} {name:<30} reward={rewards} expected={want}  {got[0][1][:90] if got else ''}")
    for name in trials:
        print(f"  MISMATCH  {name}: a result for a task that is not in {tasks}")
    return int(bool(bad or trials))


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]))
