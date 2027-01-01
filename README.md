# nanoswarm

> Sapiens can cooperate in extremely flexible ways with countless numbers of strangers. That’s why Sapiens rule the world, whereas ants eat our leftovers and chimps are locked up in zoos and research laboratories.
>
> Yuval Noah Harari, *Sapiens: A Brief History of Humankind*

![Merges that work for three Claude models, three plans drawn as networks of halves, and the experiment](paper/figures/v3/merges.webp)

Tell an LLM that it has teammates and it writes different code. Not worse code, it still passes all of its tests. But take half of a program it wrote alone, take the other half from a program it wrote "in a team", glue them together, and most of the time the thing breaks. Same weights, same plan, same tests. The only thing that changed is the prompt.

This repo is the whole experiment in plain Python: the plans, the prompts, about 13,000 raw replies, and the scripts that merge and score them. No framework. The core is `swarm.py` (~300 lines, asks the model), `merge.py` (~200 lines, glues the halves) and `sandbox.py` (~100 lines, runs the tests).

The results are on one page here: **[riteshroshann.github.io/nanoswarm](https://riteshroshann.github.io/nanoswarm/)**.

The paper is here: **[Social context shifts the implicit conventions of language model agents in swarms (PDF)](paper/draft-v3.pdf)**. It's a draft and not peer reviewed. There is also an [earlier version](paper/paper.pdf) with the same experiments and numbers.

## quick start

All the replies are checked in, so you can poke at the main effect right now. No API key, no GPU, no Docker, a couple of seconds once `uv` has the packages:

```
git clone https://github.com/riteshroshann/nanoswarm && cd nanoswarm
uv run python nanoswarm/units.py runs/claude-opus-5-6.jsonl
```

```
solo       8 of  240, mean over 10 plans 0.037 [0.000, 0.081]
fork      42 of  120, mean over 10 plans 0.362 [0.100, 0.662]
```

(I cut the per-module lines.) This counts how often Opus stores a number in the unit that the plan uses. `solo` wrote the program alone, `fork` was told it's on a team. Same model, and it picks a different unit.

## the bug that explains everything

The plan says the temperature is 8.5 degrees. The test asks for tenths of a degree. So what do you store, 8.5 or 85? The plan doesn't say, and either one is fine.

Alone, Opus stores 85. On a team, it stores 8.5. Both programs are correct. Now merge them: the average temperature of a cool day comes out as 450 instead of 45. No exception, no warning.

![How the two kinds of author are run, what a cut does, how a merge can end, and a real merge that prints 450 instead of 45](paper/figures/v3/assay.webp)

## the experiment

1. Write a plan for a small program with 8 modules. There are 16 of these.
2. Ask the model to write all of it: *"You build the whole project by yourself."* Do this many times.
3. Ask for one half at a time: *"2 engineers are building this project."* They can't talk to each other.
4. Cut every program in half at the same place, join every first half with every second half, run all the tests.

You get a matrix of what works with what. No LLM judge, no reading of code, it either prints the right answer or it doesn't. Merges that pass every test:

| | Opus 5.6 | Opus, in Rust | Sonnet 5.6 | Haiku 5.5 |
|---|---|---|---|---|
| alone + alone | 55% | 34% | 55% | 28% |
| team + team | 65% | 50% | 58% | 30% |
| **one of each** | **30%** | **6%** | **38%** | **25%** |

Take the mean of the first two rows, subtract the third, call it D. It's how far apart the two kinds of author are. Opus 0.30 [0.19, 0.42], Sonnet 0.19 [0.08, 0.32], Haiku 0.05 [0.01, 0.09]. So it's big for Opus and small for Haiku, and 16 plans are not enough to tell Sonnet from Opus.

## what's going on

**It's not prompt noise.** The obvious worry. But add two neutral sentences and D is 0.02, paraphrase the whole team prompt and it's 0.01. Models are touchy about wording, just not this touchy. What moves them is the situation: either "you have teammates" or "you only write half" is enough on these plans.

![Convention distance under every condition, the two cues apart, and the distance plan by plan](paper/figures/v3/distance.webp)

**The model speaks dialects.** Sort the merge matrix and blocks fall out. Each block is a bunch of independent samples that landed on the same names, types and units without ever seeing each other. If three corners of a rectangle work, the fourth one works 93% of the time (73% if you shuffle the matrix). In `genome`, all the team halves speak one dialect, the solo halves speak several others, and the two never mix.

![All 16 plans as networks of halves and as merge matrices](paper/figures/v3/atlas.webp)

**One paragraph is enough.** It's easy to fool yourself with your own plans, so here are 62 problems from CodeContests. Same job, write the whole program, but one prompt adds a paragraph saying that other engineers are writing it too and the copies will be merged. D = 0.84 [0.79, 0.89]. A lot of it is a single name: alone, Opus calls the input function `read_cases` (182 of 237), after the paragraph it's `read_input` (235 of 236).

The best part: 214 of 248 solvers written in a blind team contain code that inspects the partner's module *at run time* and hunts for something callable. It can't ask its teammate, so it writes a program that asks the teammate's code. Solo solvers never do this.

**The test picks the unit.** Back to 8.5 vs 85. In the eight modules where I changed only the test, solo Opus keeps the plan's unit in 8 of 128 cases. Delete the test: 61 of 64. Put the test in the plan's unit: 63 of 64. So the test is quietly part of your spec. It isn't the whole story though. If the tests are written after the code, D goes from 0.30 to 0.21, and that change is not clearly different from zero.

![Changing only the test, renaming a function with a paragraph, and code that searches for its colleague](paper/figures/v3/cues.webp)

**Signatures fix the crashes and leave the silent bugs.** The obvious fix is to share function signatures. With eight agents that takes you from 36% to 83%, nice. But look at what's left: crashes drop from 55% to 9%, and wrong answers with no error go from 9% to... 8%. (Those all sit in three plans, so don't over-read the exact number.) Also say the unit and the return value, one line per module, and every merge I sampled works.

![How merges end when agents share nothing, signatures, or a full line per module](paper/figures/v3/contracts.webp)

**Looking inside.** I can't open Claude, so I opened four small models (Qwen, Gemma, Phi, Llama). For the unit there's a clean story: the number attends back to the test while it's being written. Block that attention for the number and its line and at most 5% of the effect is left. For the teammates there's no story yet. The effect in these models is small, the sign is inconsistent, and I found no single direction that both separates the prompts and changes the output. And none of this tells you what happens inside Claude.

![Attention to the test, activation patching, and prompts about colleagues in four open models](paper/figures/v3/inside.webp)

## where it doesn't work

- **Real repos.** I took six pairs of modules from public repos of Anthropic, Google DeepMind and Meta, predicted a gap in at least four, and got it in zero (D from -0.065 to 0.00). Team authors there mostly stick to names that the plan spells out and rewrite the rest themselves.
- **Agreement isn't correctness.** In one of those pairs all 248 merges of Opus halves work, and only 2 of 16 second halves work with the lab's actual module. All 16 guessed the same wrong type, and only two also handled the right one.
- **My original idea.** I wanted to forecast a swarm from cheap solo runs. It doesn't work, and that's how I found all this. The failed predictions are still in [NOTEBOOK.md](NOTEBOOK.md).

## if you run agents in parallel

1. Eval them under the prompt that the swarm will actually use.
2. Write tests in the words and units of the spec.
3. Put meaning in your contracts, not only signatures. Units and return values.
4. "It ran" is not "it's right". Check the merged output.

## reproduce

The full thing needs [uv](https://docs.astral.sh/uv/) and Docker running (generated code only ever runs in a container with no network). It still doesn't call a model.

```
docker build -t nanoswarm-rust .
uv run pytest                          # seconds
uv run python nanoswarm/results.py     # every merge and every number, ~8 minutes
uv run python nanoswarm/charts.py      # the charts of the earlier paper, seconds
```

CodeContests and the real repos are fetched at fixed commits:

```
uv run --with pyarrow python nanoswarm/contests.py fetch
uv run python nanoswarm/contests.py score runs/contests.jsonl

docker build -t nanoswarm-repos -f Dockerfile.repos .
uv run python nanoswarm/repos.py clone
uv run python nanoswarm/repos.py score runs/repos.jsonl
```

To sample new replies, use Claude Code with `--claude`, or drop the flag and point it at a local llama.cpp server:

```
uv run python nanoswarm/swarm.py fork plans/*.md --agents 2 --claude --model claude-opus-5-6 --out runs/new.jsonl
```

`tectonic -X compile paper/paper.tex` builds the earlier paper. Its numbers come from `results.py` and `outside.py`, except the outcomes in the table of predictions (from the notebook) and the type checker counts (printed by `typecheck.py`). The draft uses the same numbers plus one more, the mean of √D, which follows from `results/matrices.json` but has no script here yet. The draft's LaTeX source and figure code are not in this repo either.

## files

```
nanoswarm/    the code, one script per question
plans/        what the agents are asked to build
runs/         every reply, one per line
results/      what the scripts measured
paper/        draft-v3.pdf and its figures, and the earlier paper.pdf with its source
tests/
NOTEBOOK.md   the lab notebook, failed predictions included
```

Read `swarm.py` first (every prompt is in there), then `merge.py`. After that it's one file per question:

- `geometry.py`, `dialect.py`: which halves fit?
- `units.py`, `names.py`, `follow.py`: whose units and words does the code use?
- `causes.py`, `typecheck.py`: what breaks a merge, and would a type checker have caught it? (mostly not the silent ones)
- `lead.py`, `late.py`, `rehearse.py`: interfaces first, tests last, more versions
- `score.py`, `law.py`: teams of any size, and the first idea that failed
- `contests.py`, `repos.py`, `inside.py`, `outside.py`: CodeContests, real repos, open models, and their numbers
- `results.py`, `charts.py`: every number, and the charts of the earlier paper

`author.py` and `money.py` are not used in the paper. Neither are four logs: `opus-again.jsonl` (a repeat), `claude-haiku-5-5.jsonl` (stopped early), and `qwen4.jsonl` and `cents.jsonl` (unfinished).

## caveats

- Three models, one vendor, low effort.
- The plans are small, they were written with Opus, and one agent can solve any of them alone. So this shows how merges break, not when a swarm is worth it.
- Teams of two or eight that can't talk, one merge, no repair. Real agents would get to fix things.
- Six pairs of real modules is not a lot.

Engineered by Ritesh Roshan. MIT licence.
