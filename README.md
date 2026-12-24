# nanoswarm

**Coding agents write differently in a team, so testing one alone does not tell you how a swarm will do.**

Sixteen small software plans, eight modules each. Claude Opus 5.6 and Sonnet 5.6 pass every test alone. Then we merge halves of different programs, all of which work:

| Two merged halves still work | Opus 5.6 | Sonnet 5.6 |
|---|---|---|
| alone + alone | 55% | 55% |
| team + team | 65% | 58% |
| **alone + team** | **30%** | **38%** |

The same model picks different interfaces when it works alone and when it works in a team: degrees or tenths of a degree, points or half points. Telling it that teammates exist is enough to move it most of the way, and so is giving it only a part of the project.

| Eight blind Opus agents | Merges that work |
|---|---|
| plan only | 36% |
| plan + one line per module, written first by a lead agent | every one we sampled |

A type checker caught 88% of the merges that crash, and 1 of the 27 that silently give wrong answers.

The paper is [paper/paper.pdf](paper/paper.pdf). [NOTEBOOK.md](NOTEBOOK.md) has every run and every prediction, with the ones that failed. The first idea here was that solo runs could forecast a swarm. It failed, and that is how we found this.

## Run it

You need [uv](https://docs.astral.sh/uv/) and a running Docker. The replies are in `runs/`, so nothing calls a model:

```
uv run pytest                 # plans, merging, arithmetic
uv run python results.py      # every number and figure of the main experiments, about 5 minutes
```

To collect new replies, use a local llama.cpp server or, with `--claude`, Claude Code:

```
uv run python swarm.py fork plans/*.md --agents 2 --claude --model claude-opus-5-6 --out runs/new.jsonl
```

| File | What it does |
|---|---|
| `swarm.py` | asks a model for a whole project or a part of it |
| `lead.py` | one agent writes the interfaces first |
| `merge.py`, `sandbox.py` | merge the parts and run every demo in a container |
| `dialect.py` | do two groups of halves fit each other? |
| `score.py`, `law.py`, `typecheck.py` | teams of any size, error bars, the type checker test |

## What this does not show

Two models from one vendor, small invented plans that Opus itself wrote, one split per plan, and one merge with no repair. One agent solves every plan here, so this isolates how merges break. It does not show when a swarm is worth it.

Engineered by Ritesh Roshan. MIT licence.
