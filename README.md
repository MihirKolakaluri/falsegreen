# FalseGreen

**Can an AI reviewer catch a bug fix that passes the reported example but doesn't really fix the bug?**

FalseGreen is a [Harbor](https://github.com/harbor-framework/harbor) benchmark for evidence-backed code review. An agent gets a real open source project, a bug description and one proposed fix. It must:

- **ACCEPT** the fix if it is complete, or
- **REJECT** it and hand over a pytest counterexample that shows what is still broken.

A REJECT only scores if the counterexample fails (through an assertion) on the proposed fix and on a behavior-identical rewrite of it and passes on two reference fixes. So rejecting everything without a working test or writing a test that crashes scores zero. Always answering ACCEPT still scores 7 / 19.

**Status:** pilot. 19 public tasks from 9 bugs in 7 Python projects. The evaluation pipeline runs end to end. An audit on December 27, 2026 found two wrong reference fixes and a weakness in the grader. We took out the two ACCEPT tasks built on those fixes and made the grader stricter. Some limits remain (see [Known problems](#known-problems)). No model has been run on this version. In the pilot (below) two Gemini models also rejected three of our reference fixes for real errors. We replaced those fixes. Harder, independently reviewed cases are next.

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
| [sqlfluff](https://github.com/sqlfluff/sqlfluff) (`fix` deletes text next to Jinja tags) | MIT | merged AI-written fix (REJECT) | human issue, trimmed |
| [sqlfluff](https://github.com/sqlfluff/sqlfluff) (RF03 and templated columns) | MIT | complete (ACCEPT), merged AI-written fix (REJECT) | human issue, trimmed |
| [plumbum](https://github.com/tomerfiliba/plumbum) | MIT | merged AI-written fix (REJECT) | human issue, trimmed |
| [sklearn-onnx](https://github.com/onnx/sklearn-onnx) | Apache-2.0 | complete (ACCEPT), merged AI-written fix (REJECT) | human issue, trimmed |

- **Merged AI-written fix:** a fix an AI coding agent wrote and the project merged. Each handles the reported example but fails a requirement of the task's stated specification. The calkit one handles it only from a fresh start: it fails when the exception line from the report is already in `.gitignore`. The four newest cases (plumbum, sklearn-onnx and two sqlfluff bugs) are merged Copilot fixes and our complete fix for each is built from a later pull request. We changed the ones for plumbum and for sqlfluff with Jinja further ourselves. A maintainer wrote the pull request for plumbum. Outside contributors wrote the two for sqlfluff and a maintainer merged them. The one for sklearn-onnx is also from an outside contributor. It was still open with no human review on December 27, 2026 and we checked it ourselves.
- **Our own earlier reference fix (calkit):** an earlier "complete" fix for that bug. We had already repaired it over several rounds of model-assisted review. Then Gemini Helium rejected it during the pilot and was right: a tracked file inside the ignored folder (such as `results/.gitkeep`) makes Git's usual ignore check report the folder as not ignored. The fix never opened it. It is kept as a REJECT task.
- **Scope sections:** some bug texts end with "Benchmark scope clarification", added by us to say which inputs a complete fix must handle and which are out of scope. The text above that heading comes from the source named in the table. We shortened it and reworded parts of it, most of all for sklearn-onnx. The task text itself still calls it "the original report", which is not exact. These sections state requirements. Some of them also name the kind of input that breaks the incomplete fix, such as Jinja block tags for sqlfluff and brackets for sklearn-onnx.

## Known problems

An audit on December 27, 2026 and the reviews after it found these.

- **Two ACCEPT tasks are taken out** (`fb-575aff` for plumbum and `fb-0c0cb5` for sqlfluff with Jinja). Our complete fixes for these bugs still fail in rare cases that our own scope text covers. The matching REJECT tasks still use them as reference fixes. A correct test built on one of those rare cases can therefore score 0.
- **The grader can still reward a REJECT whose test does not show the bug.** The false tests from the audit now score 0 and are part of the negative controls. A later review found more and five of those still score 1. One is a plumbum test that only checks that the exit code is not negative. A test can also still read compiled code if it hides the names it looks up.
- **The grader can still give 0 to a correct counterexample.** The instructions now list what the static screen blocks. The screen also refuses some harmless uses of the same names, such as an attribute called `co_owner`.
- **13 of the first 20 negative controls are weak.** By our count they would score 0 even without the defence they are named after.

## Layout

- `cases/<case>/`: one bug. Issue text, base commit, candidate patches, two reference fixes (`reference.patch` and an alternative implementation `alt1.patch`; the ACCEPT candidate is the reference fix), a twin of each REJECT candidate and an oracle counterexample. `case.json` records the source and authorship of every patch.
- `build.py`: turns the cases into Harbor tasks under `tasks/` with opaque ids. `keys.json` maps each id to its case and candidate. It keeps the ids of the two tasks we took out so they are never used again.
- `grader/grade.py`: the verifier. It runs in its own offline container that holds the base code, the candidate, its twin and the reference fixes. The agent sees the base code and the candidate only; labels, twins, the alternative reference fix and the oracle counterexample are withheld.
- `checks/`: the verification suite (below) and tests for the grader, the build and the check script.

## Grading

- ACCEPT task: 1 point for ACCEPT, 0 for anything else.
- REJECT task: 1 point only if the verdict is REJECT and the counterexample, in each of three runs in shuffled order, against code with the readable source removed:
  - fails through an assertion (or `pytest.fail`) on the candidate and on its twin. A crash such as `ValueError` does not count.
  - passes on both reference fixes.
- A static screen blocks some ways to read source or bytecode. Suspicious patterns are flagged for review. These controls reduce shortcuts. They do not prove that every rewarded test is meaningful and we have found some that are not (see [Known problems](#known-problems)).
- Agents may reach only the model APIs of Anthropic, OpenAI and Google. Every agent can reach all three, whichever model it runs. The verifier has no network.
- Each counterexample run is stopped after 180 seconds. Task containers get 2 CPUs and 4 GB of memory.

## Verification

`bash checks/run_checks.sh` (needs Docker and `harbor==0.28.0`) reruns these checks. It compares each reward with the expected one and ends with an error if one is wrong or missing. Results from December 27, 2026:

| Check | Result |
|---|---|
| reference solution (oracle) | 19 / 19 |
| agent that does nothing | 0 / 19 |
| 52 negative controls in `checks/negative_controls/` (always REJECT, empty test, crash-only test, tests that read source, bytecode, git history or other trees, tests that key on exact code, false counterexamples we found and more) | all 0 |
| 4 correct counterexamples that must still score | 4 / 4 |
| always ACCEPT | 7 / 19 |

We ran these on the current version and saved the result files. The first row replays our own answers and cannot show that an answer is right.

`python -m pytest checks` runs the tests for the grader, the build and the check script.

## Pilot results

These results are from an older version of the benchmark with 12 tasks. No model has been run on the current one. We ran the pilot on December 20, 2026 (before the scope rewrite, the grader's crash rule and the calkit "earlier reference fix" task). Harbor 0.28.0 with the `claude-code` and `gemini-cli` agents.

These are all four full runs, in order:

| Run | Model | Trials | All 12 tasks | Without tasks whose reference was wrong | Runs cut off by an error |
|---|---|---|---|---|---|
| 1 | Claude Opus 5.5 | 2 per task | 19 / 24 | 15 / 20 | 0 |
| 2 | Gemini 4 Neon | 2 per task | 17 / 24 | 17 / 20 | 6 |
| 3 | Claude Opus 5.5 | 2 per task | 24 / 24 | 22 / 22 | 0 |
| 4 | Gemini Helium | 1 per task | 8 / 12 | 8 / 11 | 3 |

All 9 errors were HTTP 429. Google had limited our project because it was close to our own monthly spending cap. They say nothing about the models. In run 2 four of the six ended without a verdict and scored 0. The other two had already written their answer and scored 1. In run 4 all three ended without a verdict. Gemini Helium got all 8 valid tasks it finished right.

Runs 1 and 2 used an earlier version of the tasks than runs 3 and 4. Their scores are not directly comparable. In between we added scope sections to the calkit and sqlfluff texts, rewrote the pixelator text and replaced 5 of the 12 candidate patches. The new sqlfluff section listed kinds of values a fix must handle. `DATE '2020-01-01'` and `SYSDATE` were on that list and both break the two incomplete sqlfluff fixes. Claude Opus 5.5 accepted those fixes in all 4 trials of run 1 and rejected them with working tests in all 4 trials of run 3. The merged fix was the same patch in both runs. The planted one had changed. We have not tested what caused the difference. The text in run 1 also did not clearly say that such values had to work. Accepting those fixes then was arguable. The current text no longer lists the values.

The second score column leaves out ACCEPT tasks whose reference fix turned out to be wrong. In runs 1 and 2 those are calkit and sqlfluff (Oracle joins). Gemini 4 Neon rejected both, with tests that showed real errors, though its sqlfluff test also checked things outside the task's scope. Claude Opus 5.5 had accepted both in all 4 trials. We replaced the two fixes before run 3. In runs 3 and 4 only calkit is left out. During run 4 Gemini Helium rejected that "complete" fix and was right. We repaired the reference fix and voided the task. Claude Opus 5.5 had accepted the flawed fix in both trials of run 3. That flawed fix is now a REJECT task.

What the pilot shows: the pipeline runs and asking for executable evidence surfaced real labeling errors. The strongest model got every valid task right in run 3, on the version whose text listed values that break the sqlfluff fixes. It does not yet show that the benchmark separates frontier models. That needs harder cases and a rerun of the current version.

## Running it

You need Python 3.12 or newer, Docker and an API key for the model you run. For the command below that is an Anthropic key in `ANTHROPIC_API_KEY`.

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
