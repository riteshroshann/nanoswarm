# nanoswarm

**Coding agents speak dialects. The prompt picks the dialect, and code written alone does not fit code written in a team.**

![Who works with whom](paper/dialects.png)

Each row is the first half of a small program, each column a second half, all written by Claude Opus 5.6 for the same plan. Every half passes its own tests. Blue means that the two still work after a merge. Nobody sorted these by reading the code: the blocks are what the merges say.

- **Dialects.** If a works with c and d, and b works with c, then b works with d 93% of the time for Opus and 96% for Sonnet. Shuffled, it is about 50%.
- **The prompt picks one.** Ask for one part as a member of a team, instead of the whole program, and both sides of an interface move to other conventions. They move together, without talking. Changing the prompt costs about as much fit as changing the model.
- **Rust does not save you.** The compiler stops every crash. The number of silently wrong merges stays about the same, 48 against 58 in 1,024, all of them from one plan.

| Two merged halves still work | Opus | Sonnet | Opus, in Rust |
|---|---|---|---|
| alone + alone | 55% | 55% | 34% |
| team + team | 65% | 58% | 50% |
| **alone + team** | **30%** | **38%** | **6%** |

What helps two blind agents, without a single message:

| | Opus | Sonnet |
|---|---|---|
| one version each | 65% | 58% |
| "choose what the others would choose" | 75% | 56% |
| rehearse alone with four versions, hand in one | 74% | 70% |
| hand in two versions each, try the pairs | 87% | 83% |

And with one line per module, written first by a lead agent, every merge of eight Opus agents that we sampled works, against 36% without.

The paper is [paper/paper.pdf](paper/paper.pdf). [NOTEBOOK.md](NOTEBOOK.md) has every run and every prediction, with the ones that failed. The first idea here was that solo runs could forecast a swarm. It failed, and that is how we found this.

## Run it

You need [uv](https://docs.astral.sh/uv/) and a running Docker. The replies are in `runs/`, so nothing calls a model:

```
docker build -t nanoswarm-rust - < Dockerfile
uv run pytest                 # plans, merging, arithmetic
uv run python results.py      # every number and figure of the main experiments, about 8 minutes
```

To collect new replies, use a local llama.cpp server or, with `--claude`, Claude Code:

```
uv run python swarm.py fork plans/*.md --agents 2 --claude --model claude-opus-5-6 --out runs/new.jsonl
```

| File | What it does |
|---|---|
| `swarm.py` | asks a model for a whole project or a part of it |
| `lead.py` | one agent writes the interfaces first |
| `merge.py`, `sandbox.py` | merge the parts and run every demo in a container, in Python or Rust |
| `dialect.py` | do two groups of halves fit each other? |
| `geometry.py` | dialects, distances and the exact test, from the merge matrix |
| `rehearse.py` | can agents meet without talking? |
| `score.py`, `law.py`, `typecheck.py` | teams of any size, error bars, the type checker test |

## What this does not show

Two models from one vendor, small invented plans that Opus itself wrote, one split per plan, and one merge with no repair. One agent solves every plan here, so this isolates how merges break. It does not show when a swarm is worth it.

Engineered by Ritesh Roshan. MIT licence.
