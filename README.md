# nanoswarm

What happens when you merge code from coding agents that never talked to each other? This repo is the whole experiment: the plans, the prompts, every reply, and the scripts that merge and score them.

**Read the paper: [Social context shifts the implicit conventions of language model agents in swarms (PDF)](paper/draft-v3.pdf)**

It is a draft and not peer reviewed. The earlier version, [The Test Writes the Interface](paper/paper.pdf), has the same experiments and numbers.

![One plan, one model, asked in two ways, and a merge that says 450 instead of 45](paper/figures/example.png)

The plan says 8.5 degrees. The test asks for tenths of a degree. Claude Opus 5.6 working alone stores 85. The same model, told that others write the rest, stores 8.5. Both are correct and both pass. Merge half of one with half of the other and the average of a cool day prints as 450, with no error.

## Main result

Sixteen small plans, eight modules each. One model writes each program many times, either alone or as one blind member of a team. Cut every program in half, merge every first half with every second half, run the tests.

| Merges that pass every test | Opus 5.6 | Opus, in Rust | Sonnet 5.6 | Haiku 5.5 |
|---|---|---|---|---|
| alone + alone | 55% | 34% | 55% | 28% |
| team + team | 65% | 50% | 58% | 30% |
| **one of each** | **30%** | **6%** | **38%** | **25%** |

The gap is widest for Opus. It is narrower for Sonnet, though 16 plans cannot tell those two apart. For Haiku it is a few points, and its mixed merges are not clearly worse than its solo ones.

![Who works with whom](paper/figures/dialects.png)

Each row is a first half, each column a second half, and a coloured cell means they work together. Light blue is two solo halves, dark blue two team halves, red one of each.

## Why

**Units.** In eight modules the plan and the test use different units. Opus alone keeps the plan's unit in 8 of 128 cases. Take the test away and it does in 61 of 64. Put the test in the plan's unit and it does in 63 of 64.

![How often code keeps the unit of the plan](paper/figures/units.png)

**Names.** Most of what is left. Writing the tests after the code narrows the gap from 0.30 to 0.21, but with 16 plans that change is not clearly different from zero.

**What helps.** Sharing only names and arguments takes teams of eight from 36% to 83%. About half of the failures that remain are wrong answers without an error. Add the unit and the return value, and every merge we sampled works.

![How merges end, by what the agents shared](paper/figures/contracts.png)

## Does it hold elsewhere?

**CodeContests: yes, more strongly.** 62 problems, all cut into a reader and a solver. A team reader with a solo solver works in 11% of merges, two team halves in all 912. It is mostly one word: alone, Opus usually calls the function `read_cases`, in a blind team almost always `read_input`.

**Real repositories: no.** We predicted a gap in six pairs of modules from public repos of Anthropic, Google DeepMind and Meta, and we were wrong. There, team authors mostly rely only on names that the plan states.

**Inside a model.** Claude's weights are closed, so we opened four small models (Qwen, Gemma, Phi, Llama). They look the unit up in the test while they write the number. The effect of a team does not show in them in any consistent way.

![What is left when the number cannot see the test, where the effect sits, and how prompts move a name](paper/figures/inside.png)

If you run several agents: write tests in the units and words of the spec, evaluate agents under the prompt the team will use, and let one agent write the interfaces first, with units.

## Reproduce

You need [uv](https://docs.astral.sh/uv/) and a running Docker. The replies are in `runs/`, so nothing here calls a model.

```
git clone https://github.com/riteshroshann/nanoswarm && cd nanoswarm
docker build -t nanoswarm-rust .
uv run pytest                          # seconds
uv run python nanoswarm/results.py     # every merge and every number, about 8 minutes
uv run python nanoswarm/charts.py      # every chart, seconds
```

With [tectonic](https://tectonic-typesetting.github.io), `tectonic -X compile paper/paper.tex` builds the earlier paper. Its numbers come from `results.py` and `outside.py`, except the outcomes in the table of predictions (from the notebook) and the type checker counts (printed by `typecheck.py`). The new draft uses the same numbers and adds one estimate, the mean of √D, which follows from `results/matrices.json` but has no script here yet. Its LaTeX source is not in this repo.

CodeContests and the real repositories are fetched at fixed commits:

```
uv run --with pyarrow python nanoswarm/contests.py fetch
uv run python nanoswarm/contests.py score runs/contests.jsonl

docker build -t nanoswarm-repos -f Dockerfile.repos .
uv run python nanoswarm/repos.py clone
uv run python nanoswarm/repos.py score runs/repos.jsonl
```

To collect new replies, use Claude Code with `--claude`, or a local llama.cpp server without it:

```
uv run python nanoswarm/swarm.py fork plans/*.md --agents 2 --claude --model claude-opus-5-6 --out runs/new.jsonl
```

## Files

```
nanoswarm/    the code, one script per question
plans/        what the agents are asked to build
runs/         every reply, one per line
results/      what the scripts measured
paper/        draft-v3.pdf, and the earlier paper.pdf with its source and figures
tests/
NOTEBOOK.md   the lab notebook, failed predictions included
```

Start with `swarm.py` (asks a model, holds every prompt) and `merge.py` (merges parts and runs the tests in a container without network). Then:

- `geometry.py`, `dialect.py`: which halves fit
- `units.py`, `names.py`, `follow.py`: whose units and words the code uses
- `causes.py`, `typecheck.py`: what breaks a merge, and whether a type checker would see it
- `lead.py`, `late.py`, `rehearse.py`: interfaces first, tests last, more versions
- `score.py`, `law.py`: teams of any size, and the first idea, which failed
- `contests.py`, `repos.py`, `inside.py`, `outside.py`: CodeContests, real repositories, open models, and their numbers
- `results.py`, `charts.py`: everything for the paper

`author.py` and `money.py` are not used in the paper. Neither are four logs: `opus-again.jsonl` (a repeat), `claude-haiku-5-5.jsonl` (stopped early), and `qwen4.jsonl` and `cents.jsonl` (unfinished).

## Limits

All code was written by three Claude models. Our plans are small and were written with Opus, and the real pairs are only six. One agent can solve every task alone, so this shows how merges break, not when a swarm is worth it. One merge, no repair. For Claude itself we have no mechanism.

Engineered by Ritesh Roshan. MIT licence.
