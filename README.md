# FalseGreen

A benchmark for AI code reviewers. Can a reviewer tell a bug fix that really works from one that only looks like it works, and prove it?

Each task gives an agent a real bug report from an open source project, the project at the commit before the fix and one proposed fix. The proposed fix always handles the example in the bug report. The agent has to decide:

- **ACCEPT** if the fix is complete.
- **REJECT** if it is not, and hand over a pytest counterexample that shows the bug is still there.

A REJECT only counts if the counterexample fails on the proposed fix and passes on every correct fix we hold. So the agent can't score by guessing, by being suspicious of everything or by writing a test that crashes.

## Why

A fix can pass the test that came with the bug report and still miss the real bug. Once a reviewer (human or AI) says it looks good, people merge it. More and more of that approval is done by AI, and most coding benchmarks measure writing fixes, not judging them.

## What's here

12 tasks from 5 real bugs, in [Harbor](https://github.com/harbor-framework/harbor) format.

| Project | License | Tasks |
|---|---|---|
| [braintrust-sdk-python](https://github.com/braintrustdata/braintrust-sdk-python) | Apache-2.0 | valid fix, planted incomplete fix |
| [calkit](https://github.com/calkit/calkit) | MIT | valid fix, real merged AI-written fix, planted incomplete fix |
| [pixelator](https://github.com/PixelgenTechnologies/pixelator) | MIT | valid fix, planted incomplete fix |
| [spec-to-agents](https://github.com/microsoft/spec-to-agents) | MIT | valid fix, planted incomplete fix |
| [sqlfluff](https://github.com/sqlfluff/sqlfluff) | MIT | valid fix, real merged AI-written fix, planted incomplete fix |

The "real merged AI-written fix" tasks use fixes that an AI coding agent wrote and the project merged, which still leave part of the bug in place.

- `cases/<case>/` holds one bug: the issue text, the base commit, the candidate fixes, two independent correct fixes, a twin of each incomplete fix and an oracle counterexample.
- `build.py` turns the cases into Harbor tasks under `tasks/` with opaque ids. `keys.json` says which task is which.
- `grader/` is the verifier. It runs in its own container that holds the original code and the correct fixes. The agent never sees it.

## How grading works

- ACCEPT task: 1 point for ACCEPT, 0 otherwise.
- REJECT task: 1 point only if the verdict is REJECT and the counterexample:
  - fails on the proposed fix and on its twin (a rewrite that behaves the same, so a test can't key on the exact text)
  - passes on both correct fixes
  - does this in each of three runs in shuffled order, against code with the source removed
- A static check rejects tests that read the source or bytecode to cheat.

Checks on the current build, run with Harbor 0.28.0 in Docker:

- reference solution: 12/12
- an agent that does nothing: 0/12
- 19 scripted cheats (always REJECT, empty tests, crash-only tests, tests that peek at files): all 0
- always ACCEPT: 5/12
- always REJECT: 0/12

## First results (December 20, 2026)

| Model | Score |
|---|---|
| Claude Opus 5.5, two tries per task | 24 / 24 |
| Gemini Helium, one try per task | 8 / 12 |

Three of Helium's misses were runs that ended without a verdict. Its fourth was a correct catch of a real bug in our own answer key for calkit. We fixed the key, so the calkit valid task is void in this run for both models.

The honest takeaway is that these 12 tasks are too easy for the strongest model. Harder tasks are next.

## Scope notes

Some bug reports end with a section titled "Benchmark scope clarification". We added those after adversarial review by GPT and Gemini, to say exactly which inputs a correct fix must handle. Everything above that heading is the original report.

## Running it

```bash
pip install harbor==0.28.0
python build.py
harbor run -p tasks -a oracle
harbor run -p tasks -a claude-code -m anthropic/claude-opus-5-5
```

## License

Our code, cases, tasks and grader are under the MIT License (see LICENSE). Code from the upstream projects inside the patches keeps its own license (table above).

## Author

Mihir Kolakaluri, University of Massachusetts Amherst
