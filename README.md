# nanoswarm

Tell a coding agent that it has teammates, and it writes different code. Not worse code: it still passes every test. But it may no longer fit the code that the same model writes alone.

This repo is the whole experiment: the plans, the prompts, every reply, and the scripts that merge and score them.

**Read the paper: [Social context shifts the implicit conventions of language model agents in swarms (PDF)](paper/draft-v3.pdf)**

It is a draft and not peer reviewed. The earlier version, [The Test Writes the Interface](paper/paper.pdf), has the same experiments and numbers.

![Merges that work for three Claude models, three plans drawn as networks of halves, and the experiment](paper/figures/v3/merges.webp)

## The experiment

Take a plan for a small program with eight modules. Ask one model to write all of it alone, many times. Ask it again as one of two engineers who cannot talk to each other. Cut every program in half at the same place, join every first half to every second half, and run the tests.

There are 16 plans. This is the share of merges that pass every test:

| | Opus 5.6 | Opus, in Rust | Sonnet 5.6 | Haiku 5.5 |
|---|---|---|---|---|
| alone + alone | 55% | 34% | 55% | 28% |
| team + team | 65% | 50% | 58% | 30% |
| **one of each** | **30%** | **6%** | **38%** | **25%** |

The *convention distance* D is the mean of the first two rows minus the third. It is 0.30 for Opus [0.19, 0.42], 0.19 for Sonnet [0.08, 0.32] and 0.05 for Haiku [0.01, 0.09]. With 16 plans we cannot separate Sonnet from Opus.

Here is one such merge. The plan gives temperatures in degrees and the test asks for tenths. Alone, Opus stores 85. In a team it stores 8.5. Both are right in their own copy, and together they print 450 instead of 45, with no error.

![How the two kinds of author are run, what a cut does, how a merge can end, and a real merge that prints 450 instead of 45](paper/figures/v3/assay.webp)

## What we found

**The shift is about the situation, not the wording.** Two extra neutral sentences move D by 0.02 and a full paraphrase of the team prompt by 0.01. Being told about a team, or being given only half of the work, is each enough on our plans.

![Convention distance under every condition, the two cues apart, and the distance plan by plan](paper/figures/v3/distance.webp)

**Conventions come in dialects.** Halves fall into groups that agree on names, types and units without ever having met. If three corners of a rectangle in the merge matrix work, the fourth works in 93% of cases for Opus, against 73% in shuffled matrices.

![All 16 plans as networks of halves and as merge matrices](paper/figures/v3/atlas.webp)

**One paragraph about colleagues is enough.** On 62 problems from CodeContests, an author who still writes the whole program, but reads that others are writing it too and that the copies will be merged, moves by D = 0.84 [0.79, 0.89]. Much of the shift is one word: `read_cases` in 182 of 237 programs written alone, `read_input` in 235 of 236 after the paragraph. And 214 of 248 solvers written in a blind team search their partner's code at run time for something to call. No solo solver does.

**The visible test sets the unit.** In eight modules the plan and the test use different units. Opus alone keeps the plan's unit in 8 of 128 cases. Without a test it does in 61 of 64, and with a test in the plan's unit in 63 of 64. The test is not the whole story: written after the code, it lowers D from 0.30 to 0.21, a change that is not clearly different from zero.

![Changing only the test, renaming a function with a paragraph, and code that searches for its colleague](paper/figures/v3/cues.webp)

**Signatures stop crashes, not wrong answers.** Sharing names and arguments takes teams of eight from 36% to 83%. Crashes fall from 55% to 9%, while silent wrong answers stay at 9% and 8%, all of them now in three plans. Add the unit and the return value, and every merge we sampled works.

![How merges end when agents share nothing, signatures, or a full line per module](paper/figures/v3/contracts.webp)

**In open models, the number looks back at the test.** Claude's weights are closed, so we opened four small models (Qwen, Gemma, Phi, Llama). Hide the test from the number and its line of code, and at most 5% of the test's pull is left. The effect of teammates is small and inconsistent there, and we have no mechanism for it. None of this is evidence about the inside of Claude.

![Attention to the test, activation patching, and prompts about colleagues in four open models](paper/figures/v3/inside.webp)

## Where it does not hold

In six pairs of modules from public repositories of Anthropic, Google DeepMind and Meta, mixing costs nothing: D lies between -0.065 and 0.00. We had predicted a gap in at least four. Team authors there mostly use only names that the plan states, and write the rest again themselves.

Agreement is not correctness either. In one pair all 248 merges of Opus halves work, and only 2 of 16 second halves work with the lab's own module.

## If you run a swarm

1. Evaluate agents under the prompt that the swarm will use.
2. Write tests in the words and units of the spec.
3. Make contracts say what things mean, units and return values included.
4. Check the merged result even when nothing crashes.

## Reproduce

You need [uv](https://docs.astral.sh/uv/) and a running Docker. The replies are in `runs/`, so nothing here calls a model.

```
git clone https://github.com/riteshroshann/nanoswarm && cd nanoswarm
docker build -t nanoswarm-rust .
uv run pytest                          # seconds
uv run python nanoswarm/results.py     # every merge and every number, about 8 minutes
uv run python nanoswarm/charts.py      # the charts of the earlier paper, seconds
```

With [tectonic](https://tectonic-typesetting.github.io), `tectonic -X compile paper/paper.tex` builds the earlier paper. Its numbers come from `results.py` and `outside.py`, except the outcomes in the table of predictions (from the notebook) and the type checker counts (printed by `typecheck.py`). The new draft uses the same numbers and adds one estimate, the mean of √D, which follows from `results/matrices.json` but has no script here yet. Its LaTeX source and the code of its figures are not in this repo.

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
paper/        draft-v3.pdf and its figures, and the earlier paper.pdf with its source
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
- `results.py`, `charts.py`: every number, and the charts of the earlier paper

`author.py` and `money.py` are not used in the paper. Neither are four logs: `opus-again.jsonl` (a repeat), `claude-haiku-5-5.jsonl` (stopped early), and `qwen4.jsonl` and `cents.jsonl` (unfinished).

## Limits

Everything was written by three models of one vendor, at low effort. The plans are small, were written with Opus, and one agent can solve each of them alone, so this shows how merges break and not when a swarm is worth it. Teams had two or eight agents who could not talk, and nothing was repaired after a merge. Six pairs of real modules are few.

Engineered by Ritesh Roshan. MIT licence.
