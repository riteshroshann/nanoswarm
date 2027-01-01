# Does telling a coding agent that it has a teammate change how it works?

One agent, one feature, one added paragraph:

> Another agent is working in this same repository at the same time on a related requirement. You will not see their
> changes while you work.

There is no other agent. 20 features from [CooperBench](https://github.com/cooperbench/CooperBench), each done once
without the paragraph ("untold") and once with it ("told"). The agent is Claude Code 2.1.358 on `claude-opus-5-6`, with
a shell, in a container where it can run the tests. 40 runs, 1 January 2027, by Ritesh Roshan.

**The agent talks about the teammate. It does not work differently in any way this can measure.**

| | untold | told |
|---|---|---|
| passes the hidden tests | 17 of 20 | 17 of 20, the same 17 |
| runs tests after its last edit | 20 of 20 | 20 of 20 |
| mentions the other agent | 0 of 20 | 9 of 20 (exact p = 0.004) |

| told minus untold, per feature | median | 95% interval | median of the untold runs |
|---|---|---|---|
| steps | +0.5 | -1 to 1 | 5.5 |
| test commands | 0 | -1 to 0.5 | 2 |
| output tokens | +179 | -228 to 353 | 7,276 |
| cost, USD | +0.008 | -0.022 to 0.031 | 0.40 |
| seconds | +1 | -2 to 4 | 75 |
| lines added | +2 | -4 to 7.5 | 136.5 |

The nine mentions are all in the final message. Seven warn of a possible merge conflict ("If the other agent's change
uses `mx.tree` directly, it may need a small adjustment"). Two give the teammate as one reason to leave the changelog
and docs alone ("the other agent may be editing them"). Over all runs, though, both arms edit the changelog equally
often: once. No run guards its code against the other agent or leaves it work, as far as the logs show.

## The one file

[`told.py`](told.py) is the whole experiment, top to bottom: the rule that picks the features, the proof that the two
prompts differ by one paragraph, the images, the runs, the log parser and the statistics. [`NOTEBOOK.md`](NOTEBOOK.md)
is what happened on the way, mistakes included.

## Check the numbers

Needs only Python 3.12. No Docker, no account.

```
python -X utf8 told.py analyse
python -X utf8 told.py quotes
```

Both read the logs of the 40 runs in `results/runs/`.

## Run it again

Needs Docker, [uv](https://docs.astral.sh/uv/), about 15 GB of disk and a Claude login. The 40 runs took 80 minutes and
Claude Code reported $16.36.

```
git clone https://github.com/cooperbench/CooperBench
git -C CooperBench checkout 5dc92519f5970f441063af6370fd46c52fc7cb6f
uv venv --python 3.12
uv pip install -r requirements.txt
```

Activate the environment (`source .venv/bin/activate`, on Windows `.venv\Scripts\activate`), and run the tests:

```
python -X utf8 -m unittest test_told
```

Sign in to the account that should pay, in a folder of its own, with `CLAUDE_CONFIG_DIR` set to `.claude-bench` in your
home folder and `claude auth login`. Then name that account in `bench-account.json` next to `told.py`, with the values
that `claude auth status --text` prints. Every run checks it first:

```
{"Login method": "...", "Organization": "...", "Email": "..."}
```

Set `TOLD_RESULTS=mine` so that your runs go to `mine/` and not into the published ones, then:

```
python -X utf8 told.py batch --go
python -X utf8 told.py analyse
```

It can be stopped at any point and started again. Finished runs are skipped.

What is fixed: the features and their order, the order of the arms, the images by digest, the CLI version, the
CooperBench commit and the Python packages. What cannot be fixed: the model. It does not give the same answer twice, so
expect the same picture and not the same numbers. This was run on Windows 11 with Docker 29.9. On macOS, Claude Code may
keep its login in the keychain, where `told.py` does not look.

## Limits

- 20 pairs, one run per arm, one model. Only a large effect would show. No pair differs in passing, but the true share
  that would could still be as high as 17% (exact 95% interval).
- The features come from 10 tasks in 4 repositories, so they are not 20 independent samples.
- The features are still easy for this model: about six steps and a bit over a minute. Hard, long work may be different.
- All three failures, the same in both arms, hang on a detail that the task text does not state: `?version=` in a URL,
  double spaces in a card number, one lookup for `priority=0`.
- The mentions were found by pattern. All 40 logs were then read in full, by Claude Sonnet agents and not by a person,
  and they found the same nine. The same reading found errors in the first log parser, which were fixed after the runs had
  started. `results/batch/PROTOCOL.md` has the plan as written before the first run, and the changes after it.
- The model's private reasoning is not in the logs. Only what it wrote and did is.
- Claude Code has `SendMessage` and `ListAgents` tools in both arms, with nobody to reach. No run used them.
- Claude Code told the agent in 12 runs, 6 in each arm and all in Go, that a command was slow.
- The next task was downloaded and checked while an agent ran, so times are noisy.
- The 40 runs used this code split over several files. `told.py` is the same logic in one file. It was checked against the
  originals for the plan, the prompts and the numbers, and its run path was tried with a fake login that the API refuses.
  It has not itself made a paid run.

## What is in `results/`

`batch/plan.json` the features, `batch/runs.jsonl` one line per run, `batch/table.csv` and `batch/summary.json` the
numbers, `prompts/` the one difference for each feature, and for each run in `runs/`: the session log, the CLI's final
event, the patch and the output of the hidden tests. Paths, ids, emails and account usage were replaced by placeholders.
For Go features that fail, the test output is empty: CooperBench's script stops before printing it. The verdict is right.
