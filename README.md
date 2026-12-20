# FalseGreen

**Can an AI reviewer catch a bug fix that passes the reported example but doesn't really fix the bug?**

FalseGreen is a [Harbor](https://github.com/harbor-framework/harbor) benchmark for evidence-backed code review. An agent gets a real open source project, a bug description and one proposed fix. It must:

- **ACCEPT** the fix if it is complete, or
- **REJECT** it and hand over a pytest counterexample that shows what is still broken.

A REJECT only scores if the counterexample fails (through an assertion) on the proposed fix and on a behavior-identical rewrite of it and passes on two reference fixes. So guessing, rejecting everything or writing a test that crashes all score zero.

**Status:** pilot. 21 public tasks from 9 bugs in 7 Python projects. The evaluation pipeline works end to end. The pilot showed two things worth knowing (below): the strongest model saturated the original tasks and another model found a real error in one of our own reference fixes. Harder, independently reviewed cases are next.

## Why

A fix can pass the test attached to a bug report and still leave a related failure in place. Once a reviewer, human or AI, approves it, it gets merged. Plausible but incorrect patches are a known problem in program repair research. FalseGreen measures the reviewer who decides whether to accept them and asks for executable evidence instead of an opinion.

## Tasks

| Project | License | Candidates (expected verdict) | Where the bug text comes from |
|---|---|---|---|
| [braintrust-sdk-python](https://github.com/braintrustdata/braintrust-sdk-python) | Apache-2.0 | complete (ACCEPT), planted incomplete (REJECT) | the AI agent's PR description, cut down to symptoms |
| [calkit](https://github.com/calkit/calkit) | MIT | complete (ACCEPT), merged AI-written fix (REJECT), planted incomplete (REJECT), our own earlier reference fix (REJECT) | human issue, trimmed |
| [pixelator](https://github.com/PixelgenTechnologies/pixelator) | MIT | complete (ACCEPT), planted incomplete (REJECT) | the AI agent's PR description, rewritten |
| [spec-to-agents](https://github.com/microsoft/spec-to-agents) | MIT | complete (ACCEPT), planted incomplete (REJECT) | the AI agent's PR description, cut down to symptoms |
| [sqlfluff](https://github.com/sqlfluff/sqlfluff) | MIT | complete (ACCEPT), merged AI-written fix (REJECT), planted incomplete (REJECT) | human issue, trimmed |
| [sqlfluff](https://github.com/sqlfluff/sqlfluff) (`fix` deletes text next to Jinja tags) | MIT | complete (ACCEPT), merged AI-written fix (REJECT) | human issue, trimmed |
| [sqlfluff](https://github.com/sqlfluff/sqlfluff) (RF03 and templated columns) | MIT | complete (ACCEPT), merged AI-written fix (REJECT) | human issue, trimmed |
| [plumbum](https://github.com/tomerfiliba/plumbum) | MIT | complete (ACCEPT), merged AI-written fix (REJECT) | human issue, trimmed |
| [sklearn-onnx](https://github.com/onnx/sklearn-onnx) | Apache-2.0 | complete (ACCEPT), merged AI-written fix (REJECT) | human issue, trimmed |

- **Merged AI-written fix:** a fix an AI coding agent wrote and the project merged. Each handles the reported example but fails a requirement of the task's stated specification. The four newest cases (plumbum, sklearn-onnx and two sqlfluff bugs) are Copilot fixes that maintainers later had to correct. Our complete fix for each is built from the maintainers' follow-up. For sklearn-onnx that follow-up is an open pull request we checked ourselves.
- **Our own earlier reference fix (calkit):** our first "complete" fix for that bug. It survived many rounds of model-assisted review, then Gemini Helium rejected it during the pilot and was right: a tracked file inside the ignored folder (such as `results/.gitkeep`) makes Git's usual ignore check report the folder as not ignored. The fix never opened it. It is kept as a REJECT task.
- **Scope sections:** some bug texts end with "Benchmark scope clarification", added by us to say which inputs a complete fix must handle and which are out of scope. Everything above that heading is the original text. These sections state requirements without listing the inputs that break the incomplete fixes.

## Layout

- `cases/<case>/`: one bug. Issue text, base commit, candidate patches, two reference fixes (`reference.patch` and an alternative implementation `alt1.patch`; the ACCEPT candidate is the reference fix), a twin of each REJECT candidate and an oracle counterexample. `case.json` records the source and authorship of every patch.
- `build.py`: turns the cases into Harbor tasks under `tasks/` with opaque ids. `keys.json` maps each id to its case and candidate.
- `grader/grade.py`: the verifier. It runs in its own offline container that holds the base code, the candidate, its twin and the reference fixes. The agent sees the base code and the candidate only; labels, twins, the alternative reference fix and the oracle counterexample are withheld.
- `checks/`: the verification suite (below) and a grader regression test.

## Grading

- ACCEPT task: 1 point for ACCEPT, 0 for anything else.
- REJECT task: 1 point only if the verdict is REJECT and the counterexample, in each of three runs in shuffled order, against code with the readable source removed:
  - fails through an assertion (or `pytest.fail`) on the candidate and on its twin. A crash such as `ValueError` does not count.
  - passes on both reference fixes.
- A static screen blocks some ways to read source or bytecode. Suspicious patterns are flagged for review. These controls reduce shortcuts. They do not prove that every rewarded test is meaningful.
- Agents may reach only their model's API. The verifier has no network.
- Each counterexample run is stopped after 180 seconds. Task containers get 2 CPUs and 4 GB of memory.

## Verification

`bash checks/run_checks.sh` (needs Docker and `harbor==0.28.0`) reproduces these. Results on the current build, December 20, 2026:

| Check | Result |
|---|---|
| reference solution (oracle) | 21 / 21 |
| agent that does nothing | 0 / 21 |
| 20 negative controls in `checks/negative_controls/` (always REJECT, empty test, crash-only test, tests that read source, bytecode, git history or other trees, tests that key on exact code and more) | all 0 |
| 3 twin checks (correct counterexamples that must still score) | 3 / 3 |
| always ACCEPT | 9 / 21 |

`python -m pytest checks/test_grader_junit.py` checks that crashes are not counted as assertion failures.

## Pilot results

Run on December 20, 2026 on an earlier 12-task version (before the scope rewrite, the grader's crash rule and the calkit "earlier reference fix" task). Harbor 0.28.0 with the `claude-code` and `gemini-cli` agents.

| Model | Trials | Reward | Notes |
|---|---|---|---|
| Claude Opus 5.5 | 2 per task | 22 / 22 | on the 11 tasks that stayed valid |
| Gemini Helium | 1 per task | 8 / 11 | all 3 misses were runs that ended without a verdict |

The calkit ACCEPT task is left out of both rows. During this run Gemini Helium rejected that "complete" fix and was right. We repaired the reference fix and voided the task. Claude Opus 5.5 had accepted the flawed fix in both trials. That flawed fix is now a REJECT task.

What the pilot shows: the pipeline works, the strongest model saturated these tasks and the verifier design (rejections must carry executable evidence) surfaced a real labeling error. It does not yet show that the benchmark separates frontier models. That needs harder cases and a rerun of the current version.

## Running it

```bash
pip install harbor==0.28.0
python build.py
harbor run -p tasks -a claude-code -m anthropic/claude-opus-5-5
```

`localize.py` makes an offline copy of the tasks for running the oracle and no-op checks on plain local Docker.

## License

Our code, cases, tasks and grader are under the MIT License (see LICENSE). Code from the upstream projects inside the patches keeps its own license (table above).

## Author

Mihir Kolakaluri, University of Massachusetts Amherst
