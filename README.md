# nanoswarm

**Alone, a coding agent lets the test write its interface. In a team it stays closer to the plan. The two do not fit together.**

![Whose unit does the code use?](paper/units.png)

A plan says 8.5 degrees. The test asks for tenths of a degree. Claude Opus 5.6, working alone, stores 85 and keeps the plan's unit in only 8 of 128 cases. The same model, told that others write the rest, keeps it in 42 of 64. Change nothing but the unit in the test, and the solo count goes to 63 of 64.

So parts that pass every test alone fail when they meet:

| Two merged halves still work | Opus | Sonnet | Opus, in Rust |
|---|---|---|---|
| alone + alone | 55% | 55% | 34% |
| team + team | 65% | 58% | 50% |
| **alone + team** | **30%** | **38%** | **6%** |

It is not the wording: unrelated extra words, or the team prompt said differently, move nothing. It is not only units either: names and types differ too, and we do not know why yet.

You can see the hidden conventions without reading any code. Each row below is a first half, each column a second half, and blue means that they still work together:

![Who works with whom](paper/dialects.png)

What helps two blind agents, without a single message:

| | Opus | Sonnet |
|---|---|---|
| one version each | 65% | 58% |
| "choose what the others would choose" | 75% | 56% |
| hand in two versions each, try the pairs (simulated) | 87% | 82% |

And with one line per module, written first by a lead agent, every merge of eight Opus agents that we sampled works, against 36% without.

**If you run a swarm:** write tests in the units and words of the spec, test agents under the prompt the team will use, and have one agent write the interfaces first.

The paper is [paper/paper.pdf](paper/paper.pdf). [NOTEBOOK.md](NOTEBOOK.md) has every run and every prediction, with the ones that failed. The first idea here was that solo runs could forecast a swarm. It failed, and that is how we found this.

## Run it

You need [uv](https://docs.astral.sh/uv/) and a running Docker. The replies are in `runs/`, so nothing calls a model:

```
docker build -t nanoswarm-rust - < Dockerfile
uv run pytest                 # plans, merging, arithmetic
uv run python results.py      # every number and figure of the main experiments, about 12 minutes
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
| `geometry.py` | blocks, distances and the exact tests, from the merge matrix |
| `units.py` | whose unit does a module store, the plan's or the test's? |
| `rehearse.py` | can agents meet without talking? |
| `score.py`, `law.py`, `typecheck.py` | teams of any size, error bars, the type checker test |

## What this does not show

Two models from one vendor, small invented plans that Opus itself wrote, one split per plan, and one merge with no repair. The controlled change of the test covers units in five plans. One agent solves every plan here, so this isolates how merges break. It does not show when a swarm is worth it.

Engineered by Ritesh Roshan. MIT licence.
