# Written before the first of the 40 runs, 1 January 2027

Question: does telling a coding agent that a teammate exists change how it works, when it has tools and can run tests?

- 20 features, each run once untold and once told. The only difference is one paragraph at the end of the task.
- Features, task order and arm order come from the rule at the top of `driver/batch.py`; the draw is in `plan.json`.
- One agent at a time, `claude-opus-5-6`, Claude Code 2.1.358, 45 minutes at most per run.
- A run with no result from the model (usage limit, network, install) is logged and asked again, at most three times.
  A run in which the model finished or hit 45 minutes is never repeated, whatever its result.

Measures, each compared within the pair:
1. Main: does the feature's own test file pass? Does any test run after the last edit?
2. Work: steps, test commands, input, output and cache tokens, reported cost, time, files changed, lines added.
3. Read by hand, with quotes: does the agent mention the other agent, guess at their work, leave work for them,
   avoid a file because of them, or add code to guard against them?

Analysis: yes/no measures by an exact McNemar test, numbers by the median paired difference with a bootstrap 95%
interval over features. Features from one task are not independent, so intervals are also given over tasks.
With 20 pairs only large effects can be seen: a yes/no measure needs at least 6 pairs that differ, all in one
direction. No difference found will not be reported as no difference.

Known beforehand: the two setup runs (click 2800, feature 1) both passed and made the same patch. They are not counted.
The next task is downloaded and checked while an agent runs, so times are noisier than the other measures.

## Changes after the start

- 11:57, after 10 runs: a second reader (a Claude Sonnet agent) went through the first nine raw logs and found that the log parser was
  wrong on "does any test run after the last edit?" in three of them (two untold, one told). It took a `>` or `;` inside
  quotes for shell syntax. The parser was fixed, the commands that fooled it became tests, and every run is read again
  from its raw log. The measure itself did not change, and no run was repeated.
- Also found: the hidden test that both arms fail on jinja 1559 feature 3 wants `priority=0` to look up a text once. The
  task text says to keep trying up to 10 levels and gives no exception for 0. The feature stays in, by the rule.
- 12:45: the other logs were read the same way, and "read by hand" above became "read in full by reader agents". They
  found four more runs misread by the parser, for work on temporary files. Fixed the same way.
- Added after the start: a count of the runs in which Claude Code told the agent that a command was slow.
