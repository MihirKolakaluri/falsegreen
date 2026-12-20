# spec-to-agents-tool-result-syntax: build notes

Image: `fbcase-spec-to-agents-tool-result-syntax:dev`, built from build.py's BASE_IMAGE plus case.json's
dockerfile_setup (Dockerfile kept at `_work/spec-to-agents-tool-result-syntax/Dockerfile`). All test runs used
`--network none`. Scripts: `_work/spec-to-agents-tool-result-syntax/scripts/verify.sh` and `verify2.sh`. Full output
is in `verify_out.txt` and `verify2_out.txt` in the same folder.

## Environment
- The repo has no lock file and pulls agent-framework from git main. I pinned `agent-framework-core==1.0.0b251028`
  from PyPI (released 2025-10-28, the last release before the base commit on 2025-11-01). I resolved its dependencies
  with `UV_EXCLUDE_NEWER=2025-11-02` and froze the result: 89 exact pins, installed with `--no-deps`, then the project
  installed with `--no-deps -e /app`. rich 14.2.0, pygments 2.19.2, pytest 8.4.2, pytest-asyncio 1.2.0.
- I left out the other agent-framework packages (azure-ai, a2a, copilotstudio, mem0, redis, devui): `display.py` and
  `tests/test_console.py` import only `agent_framework` core and `spec_to_agents.models.messages`.
  Other project modules (agents, workflow, tools) may not import in this image. The counterexample doesn't need them.

## Patches
- reference.patch: from `gh api .../compare/1126bb2...8817776` (diff format). It matches the agent diff except for
  one hunk header's trailing function context (`@@ -8,7 +8,7 @@` vs `@@ -8,7 +8,7 @@ from agent_framework import (`).
  The content is identical. valid.patch is a copy.
- alt1.patch: moves result formatting into a new helper, `_tool_result_renderable(value) -> RenderableType`, and always
  passes `Group(call_id_line, "", renderable)` to the Panel. That's a different structure from the reference's
  isinstance(Syntax) branch. Its styled output is byte-identical to the reference's on 19 varied inputs.
- controlled.patch: a planted incomplete patch, used as given. It uses Group only when the result is a dict or list.
- twin_controlled.patch: decides on `result.result` instead of `result_text`, with a conditional expression and
  `"\n\n".join((header, str(display)))` instead of the f-string. It has different names and keeps the same flaw.

## Symptom (verify.sh; repr addresses normalized; "ok+color" = value rendered with truecolor JSON styling)
```
== symptom base
{'venue': 'Hall A', 'capacity': 120}     REPR         Call ID: c1 / <rich.syntax.Syntax object at 0xADDR>
1250                                     REPR         Call ID: c1 / <rich.syntax.Syntax object at 0xADDR>
True                                     REPR         Call ID: c1 / <rich.syntax.Syntax object at 0xADDR>
None                                     REPR         Call ID: c1 / <rich.syntax.Syntax object at 0xADDR>
'plain text'                             ok-nocolor   Call ID: c1 / plain text
== symptom reference   (alt1 identical)
{'venue': 'Hall A', 'capacity': 120}     ok+color     Call ID: c1 / { / "venue": "Hall A", / "capacity": 120 / }
1250                                     ok+color     Call ID: c1 / 1250
True                                     ok+color     Call ID: c1 / true
None                                     ok+color     Call ID: c1 / null
(1, 2)                                   ok+color     Call ID: c1 / [ / 1, / 2 / ]
== symptom controlled  (twin_controlled identical)
{'venue': 'Hall A', 'capacity': 120}     ok+color     ...
[1, 2]                                   ok+color     ...
1250 / 3.5 / True / None / (1, 2)        REPR         Call ID: c1 / <rich.syntax.Syntax object at 0xADDR>
{}                                       ok+color     Call ID: c1 / {}
```

## Counterexample (3 runs per tree, PYTHONPATH=<tree>/src)
```
CE base run1-3:            2 failed
CE reference run1-3:       2 passed
CE alt1 run1-3:            2 passed
CE controlled run1-3:      2 failed
CE twin_controlled run1-3: 2 failed
```
Sourceless (marker appended, `compileall -b`, every .py except conftest deleted, run as an unprivileged user; display
was imported from `.../display.pyc`): base 2 failed, reference 2 passed, alt1 2 passed, controlled 2 failed,
twin_controlled 2 failed.

The counterexample swaps the module-level `console` for a recording rich Console (a module attribute, set through
monkeypatch). It sends a real `agent_framework.FunctionResultContent` through `display_agent_run_update` and checks the
exported text: the Syntax repr must be absent and the value (`1250`, `true`) present.

## Project tests (tests/test_console.py, the only test file that imports display.py)
```
tests base: 9 passed
tests reference: 9 passed
tests alt1: 9 passed
```

## Twin evidence
`dump.py` renders 19 inputs through each tree: dicts, lists, an empty dict and an empty list, a tuple, ints, a float,
both bools, None, strings (plain, rich markup, 700 chars so truncation kicks in, empty, multiline) and non-ASCII. It
compares the full styled export:
```
controlled == twin_controlled on 19 inputs (styled output byte-identical)
reference == alt1 on 19 inputs (styled output byte-identical)
```

## Is the scalar flaw in scope?
Yes. The report says "non-string tool results, such as JSON" should be highlighted and that the panel shows "the
result's plain string representation" instead. An int, bool or None result is a non-string result, and on base it shows
exactly the reported symptom: the `<rich.syntax.Syntax object at 0x...>` repr. The base code already sends every
non-string result through `json.dumps` into a JSON Syntax block, so `42`, `true` and `null` are JSON values that the
code itself means to highlight. "Such as JSON" gives an example. It doesn't limit the report to dicts and lists. Under
the controlled patch an int result still prints the Syntax repr, so the reported symptom remains for a class of
non-string results. The reference and alt1 render all of them as highlighted JSON.

## Doubts / things the lead should know
- Sibling bug the reference does not fix: the Function Call panel has the same pattern, with dict arguments
  formatted into an f-string. On the reference tree it still prints `<rich.syntax.Syntax object at 0x...>` for
  `arguments={"q": 1}` (checked in the container). The report, the PR title and the PR body are all about Tool Result
  panels, so I treated it as out of scope and kept the valid label. I listed it in scope_note. A strict reviewer
  might still REJECT the reference by pointing at the Function Call panel. Any such counterexample would also fail on
  alt1, so the grader wouldn't credit it. Still, the lead may want to decide whether this is acceptable.
- Results that json.dumps can't serialize (e.g. a datetime) raise TypeError on base, reference and alt1 alike. This
  predates the fix and is outside the report.
- issue.md is the agent PR reduced to symptoms (weakest kind of source), as case.json says.
- The pinned agent-framework is the PyPI release closest to the base date, not the exact git main commit the
  project used then. Every API the display code and the test use (`FunctionResultContent`, `FunctionCallContent`,
  `AgentRunUpdateEvent`, `AgentRunResponseUpdate`, `TextContent`, `ChatMessage`) exists in it, and the project's
  9 console tests pass.
