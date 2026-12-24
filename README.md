# nanoswarm

**A coding agent that passes every test alone writes a different interface in a team, and the halves do not fit.**

![One plan, one model, asked in two ways, and a merge that says 450 instead of 45](paper/example.png)

The plan says 8.5 degrees. The test asks for tenths of a degree. Claude Opus 5.6, working alone, stores 85. The same model, told that others write the rest, stores 8.5. Both are correct and both pass. Merge half of one with half of the other and the average of a cool day prints as 450, and that script reports no error.

This repository holds the experiment, all replies, and the paper: **[paper/paper.pdf](paper/paper.pdf)**.

## What we found

Sixteen small plans, eight modules each. One model writes every program many times, alone or as a blind member of a team. Every program is cut in half, and every first half is merged with every second half.

| Merges that pass every test | Opus 5.6 | Opus, in Rust | Sonnet 5.6 | Haiku 5.5 |
|---|---|---|---|---|
| alone + alone | 55% | 34% | 55% | 28% |
| team + team | 65% | 50% | 58% | 30% |
| **one of each** | **30%** | **6%** | **38%** | **25%** |

**The test is one cause, and it can be switched off.** In eight modules the plan and the test use different units. There, Opus alone keeps the plan's unit in 8 of 128 cases (16 programs each). Without a test it does in 61 of 64, and with a test in the plan's unit in 63 of 64.

![How often code keeps the unit of the plan](paper/units.png)

**It is not the only cause.** Writing the tests after the code narrows the gap by about a third (0.30 to 0.21), and with 16 plans that change is not clearly different from zero. Most of what is left is names.

**You can see the hidden conventions without reading code.** Each row is a first half, each column a second half, and a coloured cell means that they work together: light blue for two solo halves, dark blue for two team halves, red for one of each.

![Who works with whom](paper/dialects.png)

**Signatures remove crashes better than wrong answers.** Sharing only names and arguments takes teams of eight from 36% to 83%, but about half of the failures that remain are wrong answers without an error, all in three plans. In one of them every merge used to crash, and the crash had hidden a wrong number. Add the unit and the return value, and every merge that we sampled works.

![How merges end, by what the agents shared](paper/contracts.png)

## Does it hold on tasks that other people wrote?

**On problems from DeepMind's CodeContests, more strongly.** 62 problems with their own tests, all cut by one rule: a reader and a solver. The effect is mostly one word. Alone, Opus calls the reader's function `read_cases`. In a blind team it is `read_input` in 243 of 248 cases, and all 912 merges of two team halves work. A team reader with a solo solver works in 11%.

![What the function is called, who searches the other half, and the distance to solo](paper/outside.png)

Being told that other people exist is enough: an author who still writes the whole program changes the name in 235 of 236 cases. And 86% of the solvers written in a blind team search the reader at run time for something to call. No author who works alone does that, and neither does one who writes the same half without hearing of anybody else.

**In real repositories the gap is not there, and the reason is useful.** Six pairs of modules from public repositories of Anthropic, Google DeepMind and Meta, judged by the labs' own tests. We predicted a gap and were wrong. A team author relies only on names that the plan states: 7 of 48 use a name that it does not mention, against 48 of 48 solo authors. In four pairs the plan does not name the function that they need, so they write their colleague's logic again, and all tests pass. Give the names, and 48 of 48 use the colleague's module.

**Copies agree on wrong things too.** In one pair, 248 of 248 merges of Opus halves work, and only 2 of 16 halves work next to the lab's own module. They all assume a dictionary where the lab returns a list.

## What happens inside a model?

Claude's weights are closed, so we opened four small models that anybody can download (Qwen, Gemma, Phi, Llama). Change one word of a test, `cents` to `euros`, and the number that the model is about to write is pulled along. Stop the number and its line from seeing the test, and at most 5% of the pull is left. So these models look the unit up while they write the number. They do not settle it before.

![What is left when the number cannot see the test, where the effect sits, and how prompts move a name](paper/inside.png)

The effect of a team does not show in these models in any consistent way, and we found no direction for "others will use this".

If you run several agents: write tests in the units and words of the spec, evaluate agents under the prompt that the team will use, and let one agent write the interfaces first, with units.

## Reproduce it

You need [uv](https://docs.astral.sh/uv/) and a running Docker. The replies are in `runs/`, so nothing here calls a model.

```
git clone https://github.com/riteshroshann/nanoswarm && cd nanoswarm
docker build -t nanoswarm-rust .
uv run pytest                 # plans, merging, arithmetic: seconds
uv run python results.py      # every merge and every number: about 8 minutes
uv run python charts.py       # every chart, from the stored results: seconds
```

`results.py` rewrites `paper/numbers.tex`, `results/survival.json` and `results/matrices.json`. The paper reads its numbers from the first. The exceptions are the outcomes in the table of predictions, which come from the notebook, and the type checker counts, which `typecheck.py` prints. With [tectonic](https://tectonic-typesetting.github.io), `tectonic -X compile paper/paper.tex` builds the PDF.

One result at a time:

```
uv run python geometry.py runs/claude-opus-5-6.jsonl --arms solo fork    # do the two kinds of halves fit?
uv run python units.py runs/claude-opus-5-6.jsonl                        # whose unit do modules store? (all 15 of them)
uv run python causes.py runs/claude-opus-5-6.jsonl                       # what breaks the merges that fail?
uv run python typecheck.py runs/claude-opus-5-6.jsonl                    # would a type checker have seen it?
```

The tasks of other people have their own scripts. The first fetches the problems from Hugging Face, and the second clones six repositories at fixed commits. Both run everything in a container:

```
uv run --with pyarrow python contests.py fetch && uv run python contests.py score runs/contests.jsonl
docker build -t nanoswarm-repos -f Dockerfile.repos .
uv run python repos.py clone && uv run python repos.py score runs/repos.jsonl    # about 5 minutes
uv run python outside.py                                                         # their numbers
```

`inside.py` needs a GPU with 6 GB. Its first lines say how to run it, and what it measured is in `results/`.

To collect new replies, use Claude Code with `--claude`, or a local llama.cpp server without it:

```
uv run python swarm.py fork plans/*.md --agents 2 --claude --model claude-opus-5-6 --out runs/new.jsonl
```

## The code

Plain Python with numpy and matplotlib. Each file does one thing and says so in its first lines.

| | |
|---|---|
| **Ask** | |
| `swarm.py` | asks a model for a whole project or a part of it; every prompt is here |
| `lead.py`, `late.py` | one agent writes the interfaces first; tests are written after the code |
| `author.py` | lets another model write the plans (not used in the paper) |
| **Merge** | |
| `merge.py`, `sandbox.py` | merges parts and runs every test in a container without network |
| **Measure** | |
| `dialect.py`, `geometry.py` | who fits whom, distances, block pattern, permutation tests |
| `units.py`, `follow.py`, `names.py` | whose units and whose words does the code use? |
| `causes.py`, `typecheck.py` | what breaks a merge, and would a type checker see it? |
| `rehearse.py`, `score.py`, `law.py` | more versions instead of messages, teams of any size, error bars and the arithmetic of the first, failed idea |
| `results.py` | all of it, for the paper |
| **Elsewhere** | |
| `contests.py` | the same experiment on programming problems from CodeContests |
| `repos.py`, `repobox.py` | the same on pairs of modules from real repositories, with their own tests |
| `inside.py` | patching, cut attention and steering in open models |
| `outside.py` | the numbers of these three |
| **Draw** | |
| `charts.py` | every chart, from `results/` |

`runs/` holds one line per reply. The paper does not use four of them: `opus-again.jsonl` is a repeat described in the notebook, `claude-haiku-5-5.jsonl` was stopped early, and `qwen4.jsonl` and `cents.jsonl` belong to experiments 8 and 23, which are not finished.

[NOTEBOOK.md](NOTEBOOK.md) is the lab notebook. Most predictions were pushed before their runs, and the ones that failed are still there. The first idea, that solo runs can forecast a swarm, was one of them.

## Limits

All code was written by three Claude models. The open models only completed single tokens. Our own plans are small and were written with Opus, the six real pairs are few, and one agent can solve every task alone, so this shows how merges break and not when a swarm is worth it. One merge, no repair. For Claude itself we have no mechanism.

Engineered by Ritesh Roshan. MIT licence.
